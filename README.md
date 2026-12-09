# 🥬 Wonky Wonderland - ระบบจัดการร้านขายผักสดออนไลน์

เว็บแอปพลิเคชันระบบจัดการร้านค้าและสั่งซื้อผักสดออนไลน์ พัฒนาด้วย **Python (Flask)** และฐานข้อมูล **SQLite3** รองรับทั้งระบบสมาชิกลูกค้า การตัดสต็อกอัตโนมัติ การออกใบเสร็จรับเงิน (พิมพ์/PDF) และระบบจัดการหลังบ้านสำหรับเจ้าของร้าน

---

## 📖 1. Data Dictionary (พจนานุกรมข้อมูล)

ฐานข้อมูลหลักชื่อ `wonky.db` ประกอบด้วย 4 ตาราง ดังนี้:

### 1.1 ตาราง `users` (ข้อมูลสมาชิกลูกค้า)

| ชื่อฟิลด์ (Field Name) | ชนิดข้อมูล (Data Type) | คีย์ (Key) | Null | คำอธิบาย (Description) |
| :--- | :--- | :---: | :---: | :--- |
| `id` | INTEGER | PK | No | รหัสประจำตัวสมาชิก (Auto Increment) |
| `name` | TEXT | - | No | ชื่อ-นามสกุลของลูกค้า |
| `phone` | TEXT | UQ | No | เบอร์โทรศัพท์ (ใช้เป็น ID เข้าสู่ระบบ) |
| `address` | TEXT | - | No | ที่อยู่จัดส่งเริ่มต้นของลูกค้า |
| `password` | TEXT | - | No | รหัสผ่านสำหรับเข้าสู่ระบบ |

### 1.2 ตาราง `farms` (ข้อมูลสวนเกษตรกรและสต็อกสินค้า)

| ชื่อฟิลด์ (Field Name) | ชนิดข้อมูล (Data Type) | คีย์ (Key) | Null | คำอธิบาย (Description) |
| :--- | :--- | :---: | :---: | :--- |
| `id` | INTEGER | PK | No | รหัสประจำตัวรายการผัก/สวน (Auto Increment) |
| `vegetable` | TEXT | - | No | ชื่อชนิดผักสด |
| `farm_name` | TEXT | - | No | ชื่อสวนเกษตรกรผู้ผลิต |
| `price` | REAL | - | No | ราคาขายต่อกิโลกรัม (บาท) |
| `stock` | REAL | - | No | ปริมาณสต็อกสินค้าคงเหลือ (กิโลกรัม) |
| `sold_amount` | REAL | - | No | ยอดขายสะสมรวมของรายการนี้ (บาท) |

### 1.3 ตาราง `orders` (ประวัติการสั่งซื้อและใบเสร็จ)

| ชื่อฟิลด์ (Field Name) | ชนิดข้อมูล (Data Type) | คีย์ (Key) | Null | คำอธิบาย (Description) |
| :--- | :--- | :---: | :---: | :--- |
| `id` | INTEGER | PK | No | เลขที่ใบสั่งซื้อ / เลขที่ใบเสร็จ |
| `user_id` | INTEGER | FK | Yes | รหัสลูกค้าที่สั่งซื้อ (อ้างอิง `users.id`) |
| `customer_name` | TEXT | - | Yes | ชื่อลูกค้า ณ เวลาที่สั่งซื้อ |
| `phone` | TEXT | - | Yes | เบอร์โทรศัพท์ติดต่อ |
| `address` | TEXT | - | Yes | ที่อยู่จัดส่งของคำสั่งซื้อรอบนั้น |
| `farm_id` | INTEGER | FK | No | รหัสสวนที่ถูกสั่งซื้อ (อ้างอิง `farms.id`) |
| `vegetable` | TEXT | - | No | ชื่อผักที่สั่งซื้อ |
| `farm_name` | TEXT | - | No | ชื่อสวนที่สั่งซื้อ |
| `quantity` | REAL | - | No | จำนวนกิโลกรัมที่สั่งซื้อ |
| `price` | REAL | - | No | ราคาต่อกิโลกรัม ณ วันที่สั่งซื้อ |
| `total_price` | REAL | - | No | ราคารวมสุทธิของบิล (บาท) |
| `status` | TEXT | - | No | สถานะบิล (`completed` = สำเร็จ, `cancelled` = ยกเลิก) |
| `created_at` | TEXT | - | No | วันและเวลาที่ทำรายการ (`YYYY-MM-DD HH:MM:SS`) |

### 1.4 ตาราง `last_order` (สรุปรายการสั่งซื้อล่าสุด)

| ชื่อฟิลด์ (Field Name) | ชนิดข้อมูล (Data Type) | คีย์ (Key) | Null | คำอธิบาย (Description) |
| :--- | :--- | :---: | :---: | :--- |
| `id` | INTEGER | PK | No | รหัสอ้างอิงแถวข้อมูล (กำหนดค่าคงที่ = 1) |
| `summary` | TEXT | - | Yes | ข้อความสรุปรายการสั่งซื้อล่าสุดที่สำเร็จ |

---

## 🔗 2. ER-Diagram (แผนภาพความสัมพันธ์ของข้อมูล)

```mermaid
erDiagram
    USERS ||--o{ ORDERS : "places (1:N)"
    FARMS ||--o{ ORDERS : "included_in (1:N)"

    USERS {
        int id PK
        string name
        string phone UK
        string address
        string password
    }

    FARMS {
        int id PK
        string vegetable
        string farm_name
        float price
        float stock
        float sold_amount
    }

    ORDERS {
        int id PK
        int user_id FK
        string customer_name
        string phone
        string address
        int farm_id FK
        string vegetable
        string farm_name
        float quantity
        float price
        float total_price
        string status
        string created_at
    }

    LAST_ORDER {
        int id PK
        string summary
    }
```

---

## 🔄 3. Data Flow Diagram (DFD Level 0)

```mermaid
flowchart LR
    Customer((ลูกค้า / สมาชิก))
    Admin((เจ้าของร้าน / Admin))
    System((ระบบจัดการร้านผักสด<br>Wonky Wonderland))

    Customer -- "1. ข้อมูลสมัครสมาชิก / เข้าสู่ระบบ" --> System
    Customer -- "2. รายการสั่งซื้อผัก + ที่อยู่จัดส่ง" --> System
    System -- "3. ใบเสร็จรับเงิน (PDF) + ประวัติการซื้อ" --> Customer

    Admin -- "4. รหัสผ่านเจ้าของร้าน (Admin Login)" --> System
    Admin -- "5. ข้อมูลเพิ่ม/แก้ไข/ลบสวน และเติมสต็อก" --> System
    Admin -- "6. คำสั่งยกเลิกบิล / คืนสต็อก" --> System
    System -- "7. รายงานยอดขาย / คลังสต็อก / ไฟล์ CSV & JSON" --> Admin
```

---

## 📊 4. Flowchart (ผังงานการทำงานหลัก)

### 4.1 ผังงานฝั่งลูกค้า (Customer Ordering Flow)
```mermaid
flowchart TD
    Start([เริ่มต้นใช้งานระบบ]) --> ViewHome[แสดงหน้าแรก: รายการผักและสต็อกคงเหลือ]
    ViewHome --> CheckLogin{เข้าสู่ระบบ<br>แล้วหรือไม่?}
    
    CheckLogin -- ยังไม่ล็อกอิน --> LoginOrReg[ไปหน้า Login หรือ สมัครสมาชิก]
    LoginOrReg --> AuthCheck{ตรวจสอบข้อมูล<br>ถูกต้อง?}
    AuthCheck -- ไม่ถูกต้อง --> LoginOrReg
    AuthCheck -- ถูกต้อง --> Dashboard[เข้าสู่หน้าบัญชีของฉัน / แก้ไขที่อยู่]
    Dashboard --> ViewHome

    CheckLogin -- ล็อกอินแล้ว --> SelectVeg[เลือกชนิดผัก, จำนวน กก. และยืนยันที่อยู่]
    SelectVeg --> ValidateStock{จำนวนสั่งซื้อ <= สต็อก<br>และ > 0?}
    ValidateStock -- ไม่ผ่านเงื่อนไข --> ShowError[แจ้งเตือนสต็อกไม่พอ / กรอกผิด]
    ShowError --> ViewHome

    ValidateStock -- ผ่านเงื่อนไข --> DeductStock[ตัดสต็อกสินค้า + บันทึกบิลลงตาราง Orders]
    DeductStock --> GenReceipt[แสดงหน้าใบเสร็จรับเงินอัตโนมัติ]
    GenReceipt --> PrintPDF{ต้องการพิมพ์<br>หรือบันทึก PDF?}
    PrintPDF -- ใช่ --> PrintAction[สั่งพิมพ์ / Save as PDF]
    PrintPDF -- ไม่ใช่ --> End([กลับหน้าหลัก / จบการทำงาน])
    PrintAction --> End
```

### 4.2 ผังงานฝั่งเจ้าของร้าน (Admin Management Flow)
```mermaid
flowchart TD
    AdminStart([เข้าสู่โหมดเจ้าของร้าน]) --> AdminLogin[กรอกรหัสผ่านเจ้าของร้าน]
    AdminLogin --> PassCheck{รหัสผ่านถูกต้อง?}
    PassCheck -- ผิด --> AdminLogin
    PassCheck -- ถูก --> AdminDash[แสดงหน้า Admin Dashboard และยอดขายรวม]
    
    AdminDash --> ChooseAction{เลือกเมนูจัดการ}
    ChooseAction -- จัดการสวน/สต็อก --> ManageFarm[เพิ่มสวนใหม่ / เติมสต็อก / แก้ไขราคา / ลบสวน]
    ManageFarm --> SaveDB[(อัปเดตฐานข้อมูล wonky.db)]
    
    ChooseAction -- จัดการบิล --> CancelBill[กดยกเลิกบิล -> คืนสต็อก + หักยอดขาย]
    CancelBill --> SaveDB
    
    ChooseAction -- ดูคลังข้อมูลรวม --> StockPage[เปิดหน้า /stock ดูสต็อก สมาชิก ประวัติบิล]
    StockPage --> ExportData[ดาวน์โหลดรายงาน CSV หรือ stock.json]
    
    SaveDB --> AdminDash
    ExportData --> AdminEnd([ออกจากระบบเจ้าของร้าน])
```

---

## 📘 5. คู่มือการใช้งานโปรแกรม (User Manual)

### 5.1 การติดตั้งและรันโปรแกรม
1. ติดตั้งไลบรารี Flask: `pip install flask`
2. รันเซิร์ฟเวอร์: `python app.py`
3. เปิดเบราว์เซอร์ไปที่: `http://127.0.0.1:5000`

### 5.2 สำหรับลูกค้า (Customer)
* **สมัครสมาชิก:** กดปุ่ม `สมัครสมาชิก` กรอกชื่อ เบอร์โทรศัพท์ ที่อยู่จัดส่ง และรหัสผ่าน
* **เข้าสู่ระบบ:** กด `เข้าสู่ระบบลูกค้า` เพื่อเข้าสู่หน้า **บัญชีของฉัน** (สามารถแก้ไขชื่อ ที่อยู่ และเปลี่ยนรหัสผ่านได้)
* **สั่งซื้อสินค้า:** เลือกสวนผัก กรอกจำนวนกิโลกรัม ตรวจสอบที่อยู่ และกดยืนยัน ระบบจะตัดสต็อกและออกใบเสร็จให้ทันที

### 5.3 สำหรับเจ้าของร้าน (Admin)
* **เข้าสู่ระบบหลังบ้าน:** กดปุ่ม `⚙ จัดการหลังบ้าน` กรอกรหัสผ่านเริ่มต้น **`1234`**
* **จัดการสต็อก:** เพิ่มสวนใหม่ เติมสต็อก แก้ไขราคา หรือลบสวนที่ไม่ต้องการ
* **จัดการบิลและคลังข้อมูล:** ยกเลิกบิลเพื่อคืนสต็อกอัตโนมัติ และเปิดหน้า `/stock` เพื่อดูข้อมูลรวมทั้งหมดหรือส่งออกไฟล์ `CSV` และ `stock.json`
