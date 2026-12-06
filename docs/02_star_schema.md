# 4. การออกแบบคลังข้อมูล — Star Schema (database `coffee_dw`)

- **Fact:** `fact_sales` — 1 แถว = 1 รายการสินค้าในบิล (order line)
- **Dimensions (6):** `dim_date`, `dim_store`, `dim_product`, `dim_customer`, `dim_employee`, `dim_payment`
- **Degenerate dims ใน fact:** `order_id`, `order_hour`, `channel`
- ทุก dimension ใช้ surrogate key และเป็น SCD Type 1 (เขียนทับ)
- ลูกค้าที่ไม่ใช่สมาชิก (customer_id NULL ในต้นทาง) map ไปที่แถว `customer_key = 1` "Walk-in Customer"

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_SALES : date_key
    DIM_STORE ||--o{ FACT_SALES : store_key
    DIM_PRODUCT ||--o{ FACT_SALES : product_key
    DIM_CUSTOMER ||--o{ FACT_SALES : customer_key
    DIM_EMPLOYEE ||--o{ FACT_SALES : employee_key
    DIM_PAYMENT ||--o{ FACT_SALES : payment_key

    FACT_SALES { bigint sales_key PK
                 int date_key FK
                 int store_key FK
                 int product_key FK
                 int customer_key FK
                 int employee_key FK
                 int payment_key FK
                 int order_id "degenerate"
                 int order_item_id
                 tinyint order_hour
                 varchar channel
                 int quantity
                 decimal unit_price
                 decimal gross_amount
                 decimal discount_amount
                 decimal net_amount
                 decimal cost_amount
                 decimal profit_amount }
    DIM_DATE { int date_key PK
               date full_date
               tinyint day_of_month
               varchar day_name
               tinyint day_of_week
               char is_weekend
               tinyint week_of_year
               tinyint month_no
               varchar month_name
               tinyint quarter_no
               smallint year_no
               varchar season }
    DIM_STORE { int store_key PK
                int store_id
                varchar store_name
                varchar district
                varchar province
                date open_date }
    DIM_PRODUCT { int product_key PK
                  int product_id
                  varchar product_name
                  varchar temperature
                  varchar category_name
                  decimal unit_price
                  decimal unit_cost }
    DIM_CUSTOMER { int customer_key PK
                   int customer_id
                   varchar full_name
                   char gender
                   date birth_date
                   varchar age_group
                   varchar member_tier
                   date join_date }
    DIM_EMPLOYEE { int employee_key PK
                   int employee_id
                   varchar full_name
                   varchar position
                   varchar store_name
                   date hire_date }
    DIM_PAYMENT { int payment_key PK
                  int payment_method_id
                  varchar method_name
                  varchar method_type }
```

# 5. คำอธิบายข้อมูล (Data Dictionary)

### fact_sales
| Column | Type | คำอธิบาย | ที่มา (source) |
|---|---|---|---|
| sales_key | BIGINT PK | รหัสแถว (auto) | สร้างใหม่ |
| date_key | INT FK | วันที่ขาย yyyymmdd | `orders.order_datetime` |
| store_key | INT FK | สาขา | lookup `orders.store_id` → dim_store |
| product_key | INT FK | สินค้า | lookup `order_items.product_id` → dim_product |
| customer_key | INT FK | ลูกค้า (1 = walk-in) | lookup `orders.customer_id` → dim_customer |
| employee_key | INT FK | พนักงานที่ขาย | lookup `orders.employee_id` → dim_employee |
| payment_key | INT FK | วิธีชำระเงิน | lookup `orders.payment_method_id` → dim_payment |
| order_id | INT | เลขที่บิล | `orders.order_id` |
| order_item_id | INT UNIQUE | เลขรายการในบิล (กันโหลดซ้ำ) | `order_items.order_item_id` |
| order_hour | TINYINT | ชั่วโมงที่ขาย 0–23 | HOUR(`order_datetime`) |
| channel | VARCHAR | Walk-in / Delivery | `orders.channel` |
| quantity | INT | จำนวนชิ้น/แก้ว | `order_items.quantity` |
| unit_price | DECIMAL | ราคาต่อหน่วย ณ วันขาย | `order_items.unit_price` |
| gross_amount | DECIMAL | ยอดก่อนลด = quantity × unit_price | คำนวณ |
| discount_amount | DECIMAL | ส่วนลดสมาชิก | `order_items.discount_amount` |
| net_amount | DECIMAL | ยอดสุทธิ = gross − discount | คำนวณ |
| cost_amount | DECIMAL | ต้นทุน = quantity × unit_cost | คำนวณ (`products.unit_cost`) |
| profit_amount | DECIMAL | กำไร = net − cost | คำนวณ |

### dim_date (สร้างจาก 2024-01-01 ถึง 2025-12-31 = 731 แถว)
| Column | Type | คำอธิบาย |
|---|---|---|
| date_key | INT PK | yyyymmdd |
| full_date | DATE | วันที่ |
| day_of_month | TINYINT | วันที่ 1–31 |
| day_name | VARCHAR | ชื่อวัน Monday–Sunday |
| day_of_week | TINYINT | 1 = จันทร์ … 7 = อาทิตย์ |
| is_weekend | CHAR(1) | Y = เสาร์/อาทิตย์ |
| week_of_year | TINYINT | สัปดาห์ของปี |
| month_no / month_name | TINYINT / VARCHAR | เดือน |
| quarter_no | TINYINT | ไตรมาส 1–4 |
| year_no | SMALLINT | ปี ค.ศ. |
| season | VARCHAR | ฤดูไทย: Summer (มี.ค.–พ.ค.), Rainy (มิ.ย.–ต.ค.), Winter (พ.ย.–ก.พ.) |

### dim_store
| Column | Type | คำอธิบาย | ที่มา |
|---|---|---|---|
| store_key | INT PK | surrogate key | auto |
| store_id | INT | รหัสสาขาต้นทาง | `stores.store_id` |
| store_name, district, province | VARCHAR | ชื่อสาขา เขต จังหวัด | `stores` |
| open_date | DATE | วันเปิดสาขา | `stores.open_date` |

### dim_product
| Column | Type | คำอธิบาย | ที่มา |
|---|---|---|---|
| product_key | INT PK | surrogate key | auto |
| product_id | INT | รหัสสินค้าต้นทาง | `products.product_id` |
| product_name | VARCHAR | ชื่อสินค้า | `products` |
| temperature | VARCHAR | Hot / Iced / N/A | `products` |
| category_name | VARCHAR | หมวดสินค้า (Coffee, Tea, Non-Coffee, Bakery, Snack) | join `product_categories` |
| unit_price / unit_cost | DECIMAL | ราคาขาย / ต้นทุนปัจจุบัน | `products` |

### dim_customer
| Column | Type | คำอธิบาย | ที่มา |
|---|---|---|---|
| customer_key | INT PK | surrogate key (1 = walk-in) | auto |
| customer_id | INT | รหัสสมาชิก (0 = walk-in) | `customers.customer_id` |
| full_name | VARCHAR | ชื่อ-นามสกุล | first_name + last_name |
| gender | CHAR(1) | M / F / U | `customers.gender` |
| birth_date | DATE | วันเกิด | `customers` |
| age_group | VARCHAR | <25, 25-34, 35-44, 45+ (อายุ ณ 31 ธ.ค. 2025) | คำนวณ |
| member_tier | VARCHAR | Silver / Gold / Platinum / Non-member | `customers.member_tier` |
| join_date | DATE | วันสมัครสมาชิก | `customers` |

### dim_employee
| Column | Type | คำอธิบาย | ที่มา |
|---|---|---|---|
| employee_key | INT PK | surrogate key | auto |
| employee_id | INT | รหัสพนักงาน | `employees.employee_id` |
| full_name | VARCHAR | ชื่อ-นามสกุล | first_name + last_name |
| position | VARCHAR | Manager / Barista / Cashier | `employees` |
| store_name | VARCHAR | สาขาที่สังกัด | join `stores` |
| hire_date | DATE | วันเริ่มงาน | `employees` |

### dim_payment
| Column | Type | คำอธิบาย | ที่มา |
|---|---|---|---|
| payment_key | INT PK | surrogate key | auto |
| payment_method_id | INT | รหัสวิธีชำระ | `payment_methods` |
| method_name | VARCHAR | Cash, Credit Card, PromptPay QR, TrueMoney Wallet, LINE MAN | `payment_methods` |
| method_type | VARCHAR | Cash / Card / QR / E-Wallet / Delivery App | `payment_methods` |
