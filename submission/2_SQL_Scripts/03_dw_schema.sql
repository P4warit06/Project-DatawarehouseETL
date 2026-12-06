-- Bean Box Coffee: data warehouse (star schema). MySQL 8+.
-- Grain of fact_sales: one row per order line (order_items row).
-- Dims are SCD Type 1 (overwrite). Surrogate keys made by DW; Hop maps source ids -> keys.
DROP DATABASE IF EXISTS coffee_dw;
CREATE DATABASE coffee_dw CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE coffee_dw;

CREATE TABLE dim_date (
  date_key     INT PRIMARY KEY,          -- yyyymmdd, e.g. 20250131
  full_date    DATE NOT NULL UNIQUE,
  day_of_month TINYINT NOT NULL,
  day_name     VARCHAR(10) NOT NULL,     -- Monday..Sunday
  day_of_week  TINYINT NOT NULL,         -- 1=Mon .. 7=Sun
  is_weekend   CHAR(1) NOT NULL,         -- Y / N
  week_of_year TINYINT NOT NULL,
  month_no     TINYINT NOT NULL,
  month_name   VARCHAR(10) NOT NULL,
  quarter_no   TINYINT NOT NULL,
  year_no      SMALLINT NOT NULL,
  season       VARCHAR(10) NOT NULL      -- Thai season: Summer (Mar-May) / Rainy (Jun-Oct) / Winter (Nov-Feb)
);

CREATE TABLE dim_store (
  store_key   INT AUTO_INCREMENT PRIMARY KEY,
  store_id    INT NOT NULL UNIQUE,
  store_name  VARCHAR(50) NOT NULL,
  district    VARCHAR(50) NOT NULL,
  province    VARCHAR(50) NOT NULL,
  open_date   DATE NOT NULL
);

CREATE TABLE dim_product (
  product_key   INT AUTO_INCREMENT PRIMARY KEY,
  product_id    INT NOT NULL UNIQUE,
  product_name  VARCHAR(50) NOT NULL,
  temperature   VARCHAR(10) NOT NULL,
  category_name VARCHAR(30) NOT NULL,
  unit_price    DECIMAL(8,2) NOT NULL,
  unit_cost     DECIMAL(8,2) NOT NULL
);

CREATE TABLE dim_customer (
  customer_key INT AUTO_INCREMENT PRIMARY KEY,
  customer_id  INT NOT NULL UNIQUE,      -- 0 = walk-in (no member)
  full_name    VARCHAR(101) NOT NULL,
  gender       CHAR(1) NOT NULL,         -- M / F / U
  birth_date   DATE NULL,
  age_group    VARCHAR(10) NOT NULL,     -- <25, 25-34, 35-44, 45+, Unknown
  member_tier  VARCHAR(10) NOT NULL,     -- Silver / Gold / Platinum / Non-member
  join_date    DATE NULL
);

CREATE TABLE dim_employee (
  employee_key INT AUTO_INCREMENT PRIMARY KEY,
  employee_id  INT NOT NULL UNIQUE,
  full_name    VARCHAR(101) NOT NULL,
  position     VARCHAR(20) NOT NULL,
  store_name   VARCHAR(50) NOT NULL,
  hire_date    DATE NOT NULL
);

CREATE TABLE dim_payment (
  payment_key       INT AUTO_INCREMENT PRIMARY KEY,
  payment_method_id INT NOT NULL UNIQUE,
  method_name       VARCHAR(30) NOT NULL,
  method_type       VARCHAR(20) NOT NULL
);

-- walk-in row so every fact has a customer_key (no NULL FK)
INSERT INTO dim_customer (customer_key, customer_id, full_name, gender, birth_date, age_group, member_tier, join_date)
VALUES (1, 0, 'Walk-in Customer', 'U', NULL, 'Unknown', 'Non-member', NULL);

CREATE TABLE fact_sales (
  sales_key       BIGINT AUTO_INCREMENT PRIMARY KEY,
  date_key        INT NOT NULL,
  store_key       INT NOT NULL,
  product_key     INT NOT NULL,
  customer_key    INT NOT NULL,
  employee_key    INT NOT NULL,
  payment_key     INT NOT NULL,
  order_id        INT NOT NULL,          -- degenerate dim (bill no.)
  order_item_id   INT NOT NULL UNIQUE,   -- source line id, stops double load
  order_hour      TINYINT NOT NULL,      -- 0-23
  channel         VARCHAR(10) NOT NULL,  -- Walk-in / Delivery
  quantity        INT NOT NULL,
  unit_price      DECIMAL(8,2) NOT NULL,
  gross_amount    DECIMAL(10,2) NOT NULL, -- quantity * unit_price
  discount_amount DECIMAL(10,2) NOT NULL,
  net_amount      DECIMAL(10,2) NOT NULL, -- gross - discount
  cost_amount     DECIMAL(10,2) NOT NULL, -- quantity * unit_cost
  profit_amount   DECIMAL(10,2) NOT NULL, -- net - cost
  FOREIGN KEY (date_key)     REFERENCES dim_date(date_key),
  FOREIGN KEY (store_key)    REFERENCES dim_store(store_key),
  FOREIGN KEY (product_key)  REFERENCES dim_product(product_key),
  FOREIGN KEY (customer_key) REFERENCES dim_customer(customer_key),
  FOREIGN KEY (employee_key) REFERENCES dim_employee(employee_key),
  FOREIGN KEY (payment_key)  REFERENCES dim_payment(payment_key)
);
