# 1. คำอธิบายธุรกิจ — Bean Box Coffee (fictional)

Bean Box Coffee เป็นร้านกาแฟเชน 5 สาขาในกรุงเทพฯ (สยาม, สีลม, อารีย์, ลาดพร้าว, บางนา)
ขายเครื่องดื่มกาแฟ ชา เครื่องดื่มไม่มีกาแฟ และเบเกอรี่ รับชำระเงินสด บัตร QR และ e-wallet
ขายทั้งหน้าร้าน (Walk-in) และเดลิเวอรี มีระบบสมาชิก 3 ระดับ (Silver / Gold / Platinum) ที่ได้ส่วนลด 5 / 10 / 15%
ระบบ POS เก็บข้อมูลการขายทุกบิลตั้งแต่ 1 ม.ค. 2024 – 31 ธ.ค. 2025 (สาขาบางนาเปิด 1 มิ.ย. 2024)

เป้าหมายของคลังข้อมูล: ให้ผู้บริหารดูยอดขาย กำไร สินค้า สาขา ลูกค้า และพนักงาน เพื่อวางกลยุทธ์
(ตั้งราคา, โปรโมชัน, จัดตารางพนักงาน, เปิด/ปิดสาขา, ออกเมนูใหม่)

# 2. คำถามทางธุรกิจ (10 ข้อ)

| # | คำถาม | Measure | Dimension |
|---|---|---|---|
| Q1 | ยอดขายและกำไรรายเดือนเป็นอย่างไร ปี 2025 โตจาก 2024 กี่ % | net_amount, profit | Date |
| Q2 | สาขาไหนทำยอดขายและกำไรสูงสุด / ต่ำสุด | net_amount, profit | Store |
| Q3 | สินค้า Top 10 ที่ขายดีที่สุด (จำนวนแก้ว และยอดเงิน) | quantity, net_amount | Product |
| Q4 | หมวดสินค้าไหนมีอัตรากำไร (margin %) สูงสุด | profit / net_amount | Product (category) |
| Q5 | ช่วงเวลาไหนของวัน และวันไหนของสัปดาห์ขายดีที่สุด (ใช้จัดกะพนักงาน) | order count, net_amount | Date (day of week), order_hour |
| Q6 | ลูกค้าสมาชิกแต่ละระดับ vs ลูกค้าทั่วไป ใช้จ่ายต่อบิลเฉลี่ยต่างกันเท่าไร | avg ticket | Customer (tier) |
| Q7 | ลูกค้าจ่ายเงินช่องทางไหนมากที่สุด และสัดส่วนเปลี่ยนไปอย่างไรตามเวลา | net_amount, order count | Payment, Date |
| Q8 | พนักงานคนไหนขายได้มากที่สุดในแต่ละสาขา | net_amount | Employee, Store |
| Q9 | วันธรรมดา vs วันหยุดสุดสัปดาห์ แต่ละสาขาขายต่างกันอย่างไร | net_amount | Store, Date (is_weekend) |
| Q10 | เครื่องดื่มเย็น vs ร้อน ขายต่างกันตามเดือน/ฤดูอย่างไร | quantity | Product (temperature), Date (month) |
| Q11 | กลุ่มอายุ/เพศของสมาชิก ชอบหมวดสินค้าไหน | quantity, net_amount | Customer (age group, gender), Product |
| Q12 | ยอดขายเดลิเวอรีเทียบหน้าร้าน แต่ละสาขาเป็นเท่าไร | net_amount | Store, channel |

# 3. ER Diagram (ระบบต้นทาง POS — database `coffee_src`)

```mermaid
erDiagram
    STORES ||--o{ EMPLOYEES : employs
    STORES ||--o{ ORDERS : takes
    EMPLOYEES ||--o{ ORDERS : serves
    CUSTOMERS |o--o{ ORDERS : places
    PAYMENT_METHODS ||--o{ ORDERS : "paid by"
    ORDERS ||--|{ ORDER_ITEMS : contains
    PRODUCTS ||--o{ ORDER_ITEMS : "sold in"
    PRODUCT_CATEGORIES ||--o{ PRODUCTS : groups

    STORES { int store_id PK
             varchar store_name
             varchar district
             varchar province
             date open_date }
    EMPLOYEES { int employee_id PK
                int store_id FK
                varchar first_name
                varchar last_name
                varchar position
                date hire_date }
    CUSTOMERS { int customer_id PK
                varchar first_name
                varchar last_name
                char gender
                date birth_date
                varchar member_tier
                date join_date }
    PRODUCT_CATEGORIES { int category_id PK
                         varchar category_name }
    PRODUCTS { int product_id PK
               int category_id FK
               varchar product_name
               varchar temperature
               decimal unit_price
               decimal unit_cost }
    PAYMENT_METHODS { int payment_method_id PK
                      varchar method_name
                      varchar method_type }
    ORDERS { int order_id PK
             datetime order_datetime
             int store_id FK
             int employee_id FK
             int customer_id FK "NULL = walk-in"
             int payment_method_id FK
             varchar channel }
    ORDER_ITEMS { int order_item_id PK
                  int order_id FK
                  int product_id FK
                  int quantity
                  decimal unit_price
                  decimal discount_amount }
```

Render to PNG for Word: paste block into https://mermaid.live → Export PNG.
