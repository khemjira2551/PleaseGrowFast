import csv
import io
import json  
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, Response, jsonify, session

app = Flask(__name__)
app.secret_key = 'please_grow_fast_secret_key'
DB_FILE = 'wonky.db'
ADMIN_PASS = '1234'

def get_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS farms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vegetable TEXT NOT NULL,
            farm_name TEXT NOT NULL,
            price REAL NOT NULL,
            stock REAL NOT NULL,
            sold_amount REAL NOT NULL DEFAULT 0
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT UNIQUE NOT NULL,
            address TEXT NOT NULL,
            password TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            customer_name TEXT,
            phone TEXT,
            address TEXT,
            farm_id INTEGER NOT NULL,
            vegetable TEXT NOT NULL,
            farm_name TEXT NOT NULL,
            quantity REAL NOT NULL,
            price REAL NOT NULL,
            total_price REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'completed',
            created_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS last_order (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            summary TEXT
        )
    """)
    conn.execute("INSERT OR IGNORE INTO last_order (id, summary) VALUES (1, NULL)")

    if conn.execute("SELECT COUNT(*) FROM farms").fetchone()[0] == 0:
        seed_farms(conn)

    conn.commit()
    conn.close()

def seed_farms(conn):
    farms = [
        ("เบบี้แครอทเร่งโตข้ามคืน", "สวนลุงตื่นสาย (แต่ขายไว)", 25.0, 45.0, 0.0),
        ("ผักบุ้งจีนพุ่งพรวดจนตามไม่ทัน", "ฟาร์มเหงาจนตัวบิด (น่าน)", 30.0, 40.0, 0.0),
        ("กล้วยตากทรงแบนแต๊ดแต๋", "สวนผักงง ๆ (ราชบุรี)", 45.0, 30.0, 0.0),
        ("หัวไชเท้าทรงกางเกงยีนส์ขาเดฟ", "สวนผักใจง่าย (เลย)", 20.0, 60.0, 0.0),
        ("แตงกวาโค้งสายรุ้งยืดตัวไว", "ไร่ผักติดแกลม (สิงห์บุรี)", 15.0, 80.0, 0.0),
    ]
    conn.executemany(
        "INSERT INTO farms (vegetable, farm_name, price, stock, sold_amount) VALUES (?, ?, ?, ?, ?)",
        farms
    )

def format_num(val):
    if float(val).is_integer():
        return str(int(val))
    return f"{float(val):g}"

def sync_last_order(conn):
    latest = conn.execute(
        "SELECT * FROM orders WHERE status = 'completed' ORDER BY id DESC LIMIT 1"
    ).fetchone()
    if latest:
        text = (
            f"ซื้อ {latest['vegetable']} ({latest['farm_name']}) "
            f"จำนวน {format_num(latest['quantity'])} กก. = {format_num(latest['total_price'])} บาท"
        )
        conn.execute("UPDATE last_order SET summary = ? WHERE id = 1", (text,))
    else:
        conn.execute("UPDATE last_order SET summary = NULL WHERE id = 1")

@app.route('/', methods=['GET', 'POST'])
def index():
    conn = get_db()
    user = session.get('user')

    if request.method == 'POST':
        if not user:
            flash("กรุณาเข้าสู่ระบบลูกค้าก่อนทำการสั่งซื้อ", "warning")
            conn.close()
            return redirect(url_for('customer_login'))

        try:
            farm_id = int(request.form.get('farm_id'))
            qty = float(request.form.get('quantity'))
            delivery_address = request.form.get('address', '').strip() or user['address']
            farm = conn.execute("SELECT * FROM farms WHERE id = ?", (farm_id,)).fetchone()

            if qty <= 0:
                flash("กรุณาระบุจำนวนกิโลกรัมที่มากกว่า 0", "warning")
            elif not farm:
                flash("ไม่พบข้อมูลสวนเกษตรกรที่เลือก", "danger")
            elif farm['stock'] <= 0:
                flash(f"สินค้าหมด! '{farm['vegetable']}' จาก {farm['farm_name']} ไม่มีสต๊อกคงเหลือ", "danger")
            elif qty > farm['stock']:
                flash(
                    f"สั่งซื้อเกินสต๊อก! '{farm['farm_name']}' มีสต๊อกคงเหลือเพียง {format_num(farm['stock'])} กก.",
                    "warning"
                )
            else:
                new_stock = round(float(farm['stock']) - qty, 2)
                price = float(farm['price'])
                earned = round(qty * price, 2)
                new_sold = round(float(farm['sold_amount']) + earned, 2)
                now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                conn.execute(
                    "UPDATE farms SET stock = ?, sold_amount = ? WHERE id = ?",
                    (new_stock, new_sold, farm_id)
                )
                cursor = conn.execute(
                    """
                    INSERT INTO orders (user_id, customer_name, phone, address, farm_id, vegetable, farm_name, quantity, price, total_price, status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'completed', ?)
                    """,
                    (user['id'], user['name'], user['phone'], delivery_address, farm_id, farm['vegetable'], farm['farm_name'], qty, price, earned, now_str)
                )
                new_order_id = cursor.lastrowid
                sync_last_order(conn)
                conn.commit()
                conn.close()
                flash(f"สั่งซื้อสำเร็จ! ยอดชำระ {format_num(earned)} บาท", "success")
                return redirect(url_for('receipt', order_id=new_order_id))

        except (ValueError, TypeError):
            flash("กรุณากรอกข้อมูลตัวเลขให้ถูกต้อง", "warning")

        conn.close()
        return redirect(url_for('index'))

    farms = conn.execute("SELECT * FROM farms ORDER BY id ASC").fetchall()
    total_sales = round(sum(float(f['sold_amount']) for f in farms), 2)
    last_row = conn.execute("SELECT summary FROM last_order WHERE id = 1").fetchone()
    last_order_text = last_row['summary'] if last_row else None

    user_orders = []
    if user:
        user_orders = conn.execute(
            "SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC", (user['id'],)
        ).fetchall()

    conn.close()
    return render_template(
        'index.html',
        farms=farms,
        total_sales=total_sales,
        last_order=last_order_text,
        user=user,
        user_orders=user_orders,
        format_num=format_num
    )

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()
        address = request.form.get('address', '').strip()
        password = request.form.get('password', '').strip()

        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO users (name, phone, address, password) VALUES (?, ?, ?, ?)",
                (name, phone, address, password)
            )
            conn.commit()
            flash("สมัครสมาชิกสำเร็จ! กรุณาเข้าสู่ระบบ", "success")
            conn.close()
            return redirect(url_for('customer_login'))
        except sqlite3.IntegrityError:
            flash("เบอร์โทรศัพท์นี้ถูกใช้งานแล้ว กรุณาใช้เบอร์อื่น", "danger")
            conn.close()
    return render_template('register.html')

@app.route('/customer_login', methods=['GET', 'POST'])
def customer_login():
    if request.method == 'POST':
        phone = request.form.get('phone', '').strip()
        password = request.form.get('password', '').strip()
        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE phone = ? AND password = ?", (phone, password)
        ).fetchone()
        conn.close()

        if user:
            session['user'] = dict(user)
            flash(f"ยินดีต้อนรับคุณ {user['name']}", "success")
            return redirect(url_for('index'))
        else:
            flash("เบอร์โทรศัพท์หรือรหัสผ่านไม่ถูกต้อง", "danger")
    return render_template('customer_login.html')

@app.route('/logout')
def logout():
    session.pop('user', None)
    flash("ออกจากระบบเรียบร้อยแล้ว", "info")
    return redirect(url_for('index'))

@app.route('/receipt/<int:order_id>')
def receipt(order_id):
    conn = get_db()
    order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    conn.close()
    if not order:
        flash("ไม่พบข้อมูลใบเสร็จ", "danger")
        return redirect(url_for('index'))
    return render_template('receipt.html', order=order, format_num=format_num)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        if request.form.get('password') == ADMIN_PASS:
            session['is_admin'] = True
            flash("เข้าสู่โหมดเจ้าของร้านสำเร็จ", "success")
            return redirect(url_for('admin'))
        else:
            flash("รหัสผ่านเจ้าของร้านไม่ถูกต้อง", "danger")
    return render_template('login.html')

@app.route('/admin_logout')
def admin_logout():
    session.pop('is_admin', None)
    return redirect(url_for('index'))

@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if not session.get('is_admin'):
        return redirect(url_for('login'))

    conn = get_db()
    if request.method == 'POST':
        mode = request.form.get('mode')
        try:
            if mode == 'add_farm':
                veg = request.form.get('vegetable', '').strip()
                fname = request.form.get('farm_name', '').strip()
                price = float(request.form.get('price', 0))
                stock = float(request.form.get('stock', 0))
                if veg and fname and price > 0 and stock >= 0:
                    conn.execute(
                        "INSERT INTO farms (vegetable, farm_name, price, stock, sold_amount) VALUES (?, ?, ?, ?, 0.0)",
                        (veg, fname, round(price, 2), round(stock, 2))
                    ) 
                    conn.commit() 
                    flash(f"เพิ่มสวนใหม่ '{fname}' เรียบร้อยแล้ว", "success")
                else:
                    flash("กรุณากรอกข้อมูลสวนใหม่ให้ครบและถูกต้อง", "warning")

            elif mode == 'delete_farm':
                farm_id = int(request.form.get('farm_id'))
                conn.execute("DELETE FROM farms WHERE id = ?", (farm_id,))
                conn.commit()
                flash("ลบข้อมูลสวนเรียบร้อยแล้ว", "info")

            else:
                farm_id = int(request.form.get('farm_id'))
                farm = conn.execute("SELECT * FROM farms WHERE id = ?", (farm_id,)).fetchone()
                if not farm:
                    flash("ไม่พบข้อมูลสวนที่เลือก", "danger")
                elif mode == 'add_stock':
                    add_qty = float(request.form.get('add_qty', 0))
                    if add_qty <= 0:
                        flash("จำนวนสต๊อกที่เติมต้องมากกว่า 0", "warning")
                    else:
                        new_stock = round(float(farm['stock']) + add_qty, 2)
                        conn.execute("UPDATE farms SET stock = ? WHERE id = ?", (new_stock, farm_id))
                        conn.commit()
                        flash(f"เติมสต๊อก '{farm['farm_name']}' เพิ่ม {format_num(add_qty)} กก.", "success")
                elif mode == 'update_farm':
                    new_stock = float(request.form.get('new_stock'))
                    new_price = float(request.form.get('new_price'))
                    new_veg = request.form.get('vegetable', farm['vegetable']).strip()
                    new_fname = request.form.get('farm_name', farm['farm_name']).strip()
                    if new_stock < 0 or new_price <= 0:
                        flash("สต๊อกต้องไม่ติดลบ และราคาต้องมากกว่า 0", "warning")
                    else:
                        conn.execute(
                            "UPDATE farms SET vegetable = ?, farm_name = ?, stock = ?, price = ? WHERE id = ?",
                            (new_veg, new_fname, round(new_stock, 2), round(new_price, 2), farm_id)
                        )
                        conn.commit()
                        flash(f"อัปเดตข้อมูล '{new_fname}' เรียบร้อยแล้ว", "info")

        except (ValueError, TypeError):
            flash("กรุณากรอกตัวเลขให้ถูกต้อง", "warning")

        conn.close()
        return redirect(url_for('admin'))
    farms = conn.execute("SELECT * FROM farms ORDER BY id ASC").fetchall()
    orders = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    total_sales = round(sum(float(f['sold_amount']) for f in farms), 2)
    completed_count = sum(1 for o in orders if o['status'] == 'completed')
    conn.close()
    return render_template(
        'admin.html',
        farms=farms,
        orders=orders,
        total_sales=total_sales,
        completed_count=completed_count,
        format_num=format_num
    )

@app.route('/admin/cancel/<int:order_id>', methods=['POST'])
def cancel_order(order_id):
    if not session.get('is_admin'):
        return redirect(url_for('login'))
    conn = get_db()
    order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if not order:
        flash("ไม่พบรายการคำสั่งซื้อนี้", "danger")
        conn.close()
        return redirect(url_for('admin'))
    if order['status'] == 'cancelled':
        flash(f"บิล #{order_id} ถูกยกเลิกไปแล้ว", "warning")
        conn.close()
        return redirect(url_for('admin'))
    farm = conn.execute("SELECT * FROM farms WHERE id = ?", (order['farm_id'],)).fetchone()
    if farm:
        restored_stock = round(float(farm['stock']) + float(order['quantity']), 2)
        adjusted_sold = round(max(0.0, float(farm['sold_amount']) - float(order['total_price'])), 2)
        conn.execute(
            "UPDATE farms SET stock = ?, sold_amount = ? WHERE id = ?",
            (restored_stock, adjusted_sold, farm['id'])
        )
    conn.execute("UPDATE orders SET status = 'cancelled' WHERE id = ?", (order_id,))
    sync_last_order(conn)
    conn.commit()
    conn.close()
    flash(f"ยกเลิกบิล #{order_id} และคืนสต๊อก {format_num(order['quantity'])} กก. เรียบร้อยแล้ว", "info")
    return redirect(url_for('admin'))
@app.route('/admin/export.csv')
def export_csv():
    if not session.get('is_admin'):
        return redirect(url_for('login'))
    conn = get_db()
    orders = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    conn.close()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Order ID', 'DateTime', 'Customer', 'Phone', 'Address', 'Vegetable', 'Farm Name', 'Quantity (kg)', 'Price/kg', 'Total Price', 'Status'])
    for o in orders:
        writer.writerow([
            o['id'], o['created_at'], o['customer_name'], o['phone'], o['address'],
            o['vegetable'], o['farm_name'], o['quantity'], o['price'], o['total_price'], o['status']
        ])
    csv_bytes = output.getvalue().encode('utf-8-sig')
    return Response(
        csv_bytes,
        mimetype='text/csv; charset=utf-8',
        headers={'Content-Disposition': 'attachment; filename=please_grow_fast_orders.csv'}
    )

@app.route('/reset', methods=['POST'])
def reset_stock():
    conn = get_db()
    conn.execute("DELETE FROM orders")
    conn.execute("DELETE FROM farms")
    seed_farms(conn)
    conn.execute("UPDATE last_order SET summary = NULL WHERE id = 1")
    conn.commit()
    conn.close()
    flash("รีเซ็ตสต๊อกเริ่มต้นและล้างประวัติคำสั่งซื้อเรียบร้อยแล้ว", "info")
    return redirect(url_for('index'))

@app.route('/api/farms')
def api_farms():
    conn = get_db()
    farms = [dict(row) for row in conn.execute("SELECT * FROM farms ORDER BY id ASC").fetchall()]
    conn.close()
    return jsonify({"farms": farms})

@app.route('/api/orders')
def api_orders():
    conn = get_db()
    orders = [dict(row) for row in conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()]
    conn.close()
    return jsonify({"orders": orders})
@app.route('/stock')
def stock_page():
    if not session.get('is_admin'):
        flash("กรุณายืนยันตัวตนเจ้าของร้านก่อนเข้าดูคลังข้อมูล", "warning")
        return redirect(url_for('login'))

    conn = get_db()
    farms = conn.execute("SELECT * FROM farms ORDER BY id ASC").fetchall()
    users = conn.execute("SELECT * FROM users ORDER BY id DESC").fetchall()
    orders = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    conn.close()

    total_stock_kg = round(sum(float(f['stock']) for f in farms), 2)
    total_sales = round(sum(float(f['sold_amount']) for f in farms), 2)

    return render_template(
        'stock.html',
        farms=farms,
        users=users,
        orders=orders,
        total_stock_kg=total_stock_kg,
        total_sales=total_sales,
        format_num=format_num
    )

@app.route('/stock/export.json')
def export_stock_json():
    if not session.get('is_admin'):
        return redirect(url_for('login'))

    conn = get_db()
    data = {
        "exported_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "products": [dict(r) for r in conn.execute("SELECT * FROM farms ORDER BY id ASC").fetchall()],
        "users": [dict(r) for r in conn.execute("SELECT id, name, phone, address FROM users ORDER BY id ASC").fetchall()],
        "orders": [dict(r) for r in conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()]
    }
    conn.close()

    json_str = json.dumps(data, ensure_ascii=False, indent=2)
    return Response(
        json_str,
        mimetype='application/json; charset=utf-8',
        headers={'Content-Disposition': 'attachment; filename=stock.json'}
    )

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
