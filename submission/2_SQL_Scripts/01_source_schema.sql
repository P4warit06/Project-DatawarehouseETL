-- Bean Box Coffee: source POS database (OLTP). MySQL 8+.
DROP DATABASE IF EXISTS coffee_src;
CREATE DATABASE coffee_src CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE coffee_src;

CREATE TABLE stores (
  store_id     INT PRIMARY KEY,
  store_name   VARCHAR(50) NOT NULL,
  district     VARCHAR(50) NOT NULL,
  province     VARCHAR(50) NOT NULL,
  open_date    DATE NOT NULL
);

CREATE TABLE employees (
  employee_id  INT PRIMARY KEY,
  store_id     INT NOT NULL,
  first_name   VARCHAR(50) NOT NULL,
  last_name    VARCHAR(50) NOT NULL,
  position     VARCHAR(20) NOT NULL,
  hire_date    DATE NOT NULL,
  FOREIGN KEY (store_id) REFERENCES stores(store_id)
);

CREATE TABLE customers (
  customer_id  INT PRIMARY KEY,
  first_name   VARCHAR(50) NOT NULL,
  last_name    VARCHAR(50) NOT NULL,
  gender       CHAR(1) NOT NULL,
  birth_date   DATE NOT NULL,
  member_tier  VARCHAR(10) NOT NULL,
  join_date    DATE NOT NULL
);

CREATE TABLE product_categories (
  category_id   INT PRIMARY KEY,
  category_name VARCHAR(30) NOT NULL
);

CREATE TABLE products (
  product_id   INT PRIMARY KEY,
  category_id  INT NOT NULL,
  product_name VARCHAR(50) NOT NULL,
  temperature  VARCHAR(10) NOT NULL,   -- Hot / Iced / N/A
  unit_price   DECIMAL(8,2) NOT NULL,
  unit_cost    DECIMAL(8,2) NOT NULL,
  FOREIGN KEY (category_id) REFERENCES product_categories(category_id)
);

CREATE TABLE payment_methods (
  payment_method_id INT PRIMARY KEY,
  method_name       VARCHAR(30) NOT NULL,
  method_type       VARCHAR(20) NOT NULL
);

CREATE TABLE orders (
  order_id          INT PRIMARY KEY,
  order_datetime    DATETIME NOT NULL,
  store_id          INT NOT NULL,
  employee_id       INT NOT NULL,
  customer_id       INT NULL,          -- NULL = walk-in non-member
  payment_method_id INT NOT NULL,
  channel           VARCHAR(10) NOT NULL, -- Walk-in / Delivery
  FOREIGN KEY (store_id) REFERENCES stores(store_id),
  FOREIGN KEY (employee_id) REFERENCES employees(employee_id),
  FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
  FOREIGN KEY (payment_method_id) REFERENCES payment_methods(payment_method_id)
);

CREATE TABLE order_items (
  order_item_id   INT PRIMARY KEY,
  order_id        INT NOT NULL,
  product_id      INT NOT NULL,
  quantity        INT NOT NULL,
  unit_price      DECIMAL(8,2) NOT NULL,
  discount_amount DECIMAL(8,2) NOT NULL DEFAULT 0,
  FOREIGN KEY (order_id) REFERENCES orders(order_id),
  FOREIGN KEY (product_id) REFERENCES products(product_id)
);
