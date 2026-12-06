-- Bean Box Coffee: Analytical Queries (Q1 - Q12) against coffee_dw (MySQL 8+)
USE coffee_dw;

-- ============================================================================
-- Q1: ยอดขายและกำไรรายเดือนเป็นอย่างไร ปี 2025 โตจาก 2024 กี่ %
-- ============================================================================
WITH monthly_summary AS (
  SELECT
    d.year_no,
    d.month_no,
    d.month_name,
    SUM(f.net_amount)    AS total_net_amount,
    SUM(f.profit_amount) AS total_profit_amount
  FROM fact_sales f
  JOIN dim_date d ON f.date_key = d.date_key
  GROUP BY d.year_no, d.month_no, d.month_name
)
SELECT
  year_no,
  month_no,
  month_name,
  total_net_amount,
  total_profit_amount,
  LAG(total_net_amount) OVER (PARTITION BY month_no ORDER BY year_no) AS prev_year_net_amount,
  ROUND(
    (total_net_amount - LAG(total_net_amount) OVER (PARTITION BY month_no ORDER BY year_no))
    / NULLIF(LAG(total_net_amount) OVER (PARTITION BY month_no ORDER BY year_no), 0) * 100,
    2
  ) AS yoy_sales_growth_pct
FROM monthly_summary
ORDER BY year_no, month_no;

-- Q1 (Annual YoY Summary: 2025 vs 2024)
WITH annual_summary AS (
  SELECT
    d.year_no,
    SUM(f.net_amount)    AS total_net_amount,
    SUM(f.profit_amount) AS total_profit_amount
  FROM fact_sales f
  JOIN dim_date d ON f.date_key = d.date_key
  GROUP BY d.year_no
)
SELECT
  year_no,
  total_net_amount,
  total_profit_amount,
  ROUND(
    (total_net_amount - LAG(total_net_amount) OVER (ORDER BY year_no))
    / NULLIF(LAG(total_net_amount) OVER (ORDER BY year_no), 0) * 100,
    2
  ) AS yoy_sales_growth_pct,
  ROUND(
    (total_profit_amount - LAG(total_profit_amount) OVER (ORDER BY year_no))
    / NULLIF(LAG(total_profit_amount) OVER (ORDER BY year_no), 0) * 100,
    2
  ) AS yoy_profit_growth_pct
FROM annual_summary
ORDER BY year_no;

-- ============================================================================
-- Q2: สาขาไหนทำยอดขายและกำไรสูงสุด / ต่ำสุด
-- ============================================================================
SELECT
  s.store_id,
  s.store_name,
  s.district,
  COUNT(DISTINCT f.order_id) AS total_orders,
  SUM(f.quantity)            AS total_items_sold,
  SUM(f.net_amount)          AS total_net_amount,
  SUM(f.profit_amount)       AS total_profit_amount,
  ROUND(SUM(f.profit_amount) / NULLIF(SUM(f.net_amount), 0) * 100, 2) AS profit_margin_pct
FROM fact_sales f
JOIN dim_store s ON f.store_key = s.store_key
GROUP BY s.store_id, s.store_name, s.district
ORDER BY total_net_amount DESC;

-- ============================================================================
-- Q3: สินค้า Top 10 ที่ขายดีที่สุด (จำนวนแก้ว และยอดเงิน)
-- ============================================================================
SELECT
  p.product_id,
  p.product_name,
  p.category_name,
  p.temperature,
  SUM(f.quantity)      AS total_quantity,
  SUM(f.net_amount)    AS total_net_amount,
  SUM(f.profit_amount) AS total_profit_amount
FROM fact_sales f
JOIN dim_product p ON f.product_key = p.product_key
GROUP BY p.product_id, p.product_name, p.category_name, p.temperature
ORDER BY total_quantity DESC, total_net_amount DESC
LIMIT 10;

-- ============================================================================
-- Q4: หมวดสินค้าไหนมีอัตรากำไร (margin %) สูงสุด
-- ============================================================================
SELECT
  p.category_name,
  SUM(f.quantity)      AS total_quantity,
  SUM(f.net_amount)    AS total_net_amount,
  SUM(f.cost_amount)   AS total_cost_amount,
  SUM(f.profit_amount) AS total_profit_amount,
  ROUND(SUM(f.profit_amount) / NULLIF(SUM(f.net_amount), 0) * 100, 2) AS profit_margin_pct
FROM fact_sales f
JOIN dim_product p ON f.product_key = p.product_key
GROUP BY p.category_name
ORDER BY profit_margin_pct DESC;

-- ============================================================================
-- Q5: ช่วงเวลาไหนของวัน และวันไหนของสัปดาห์ขายดีที่สุด (ใช้จัดกะพนักงาน)
-- ============================================================================
SELECT
  d.day_of_week,
  d.day_name,
  f.order_hour,
  COUNT(DISTINCT f.order_id) AS order_count,
  SUM(f.net_amount)          AS total_net_amount
FROM fact_sales f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.day_of_week, d.day_name, f.order_hour
ORDER BY total_net_amount DESC, order_count DESC;

-- ============================================================================
-- Q6: ลูกค้าสมาชิกแต่ละระดับ vs ลูกค้าทั่วไป ใช้จ่ายต่อบิลเฉลี่ยต่างกันเท่าไร
-- ============================================================================
SELECT
  c.member_tier,
  COUNT(DISTINCT f.order_id) AS order_count,
  SUM(f.net_amount)          AS total_net_amount,
  ROUND(SUM(f.net_amount) / NULLIF(COUNT(DISTINCT f.order_id), 0), 2) AS avg_ticket_amount
FROM fact_sales f
JOIN dim_customer c ON f.customer_key = c.customer_key
GROUP BY c.member_tier
ORDER BY avg_ticket_amount DESC;

-- ============================================================================
-- Q7: ลูกค้าจ่ายเงินช่องทางไหนมากที่สุด และสัดส่วนเปลี่ยนไปอย่างไรตามเวลา
-- ============================================================================
SELECT
  d.year_no,
  d.quarter_no,
  pm.method_name,
  pm.method_type,
  COUNT(DISTINCT f.order_id) AS order_count,
  SUM(f.net_amount)          AS total_net_amount,
  ROUND(
    SUM(f.net_amount) * 100.0
    / NULLIF(SUM(SUM(f.net_amount)) OVER (PARTITION BY d.year_no, d.quarter_no), 0),
    2
  ) AS sales_share_pct
FROM fact_sales f
JOIN dim_payment pm ON f.payment_key = pm.payment_key
JOIN dim_date d     ON f.date_key = d.date_key
GROUP BY d.year_no, d.quarter_no, pm.method_name, pm.method_type
ORDER BY d.year_no, d.quarter_no, total_net_amount DESC;

-- ============================================================================
-- Q8: พนักงานคนไหนขายได้มากที่สุดในแต่ละสาขา
-- ============================================================================
WITH employee_sales AS (
  SELECT
    s.store_name,
    e.employee_id,
    e.full_name,
    e.position,
    COUNT(DISTINCT f.order_id) AS order_count,
    SUM(f.net_amount)          AS total_net_amount,
    RANK() OVER (PARTITION BY s.store_name ORDER BY SUM(f.net_amount) DESC) AS sales_rank
  FROM fact_sales f
  JOIN dim_employee e ON f.employee_key = e.employee_key
  JOIN dim_store s    ON f.store_key = s.store_key
  GROUP BY s.store_name, e.employee_id, e.full_name, e.position
)
SELECT
  store_name,
  employee_id,
  full_name,
  position,
  order_count,
  total_net_amount
FROM employee_sales
WHERE sales_rank = 1
ORDER BY total_net_amount DESC;

-- ============================================================================
-- Q9: วันธรรมดา vs วันหยุดสุดสัปดาห์ แต่ละสาขาขายต่างกันอย่างไร
-- ============================================================================
SELECT
  s.store_name,
  CASE WHEN d.is_weekend = 'Y' THEN 'Weekend' ELSE 'Weekday' END AS day_type,
  COUNT(DISTINCT d.date_key) AS active_days,
  COUNT(DISTINCT f.order_id) AS order_count,
  SUM(f.net_amount)          AS total_net_amount,
  ROUND(SUM(f.net_amount) / NULLIF(COUNT(DISTINCT d.date_key), 0), 2) AS avg_daily_sales
FROM fact_sales f
JOIN dim_store s ON f.store_key = s.store_key
JOIN dim_date d  ON f.date_key = d.date_key
GROUP BY s.store_name, day_type
ORDER BY s.store_name, day_type;

-- ============================================================================
-- Q10: เครื่องดื่มเย็น vs ร้อน ขายต่างกันตามเดือน/ฤดูอย่างไร
-- ============================================================================
SELECT
  d.year_no,
  d.month_no,
  d.month_name,
  d.season,
  p.temperature,
  SUM(f.quantity)   AS total_quantity,
  SUM(f.net_amount) AS total_net_amount
FROM fact_sales f
JOIN dim_date d    ON f.date_key = d.date_key
JOIN dim_product p ON f.product_key = p.product_key
WHERE p.temperature IN ('Hot', 'Iced')
GROUP BY d.year_no, d.month_no, d.month_name, d.season, p.temperature
ORDER BY d.year_no, d.month_no, p.temperature;

-- ============================================================================
-- Q11: กลุ่มอายุ/เพศของสมาชิก ชอบหมวดสินค้าไหน
-- ============================================================================
WITH member_pref AS (
  SELECT
    c.age_group,
    c.gender,
    p.category_name,
    SUM(f.quantity)   AS total_quantity,
    SUM(f.net_amount) AS total_net_amount,
    RANK() OVER (PARTITION BY c.age_group, c.gender ORDER BY SUM(f.quantity) DESC) AS pref_rank
  FROM fact_sales f
  JOIN dim_customer c ON f.customer_key = c.customer_key
  JOIN dim_product p  ON f.product_key = p.product_key
  WHERE c.member_tier <> 'Non-member'
  GROUP BY c.age_group, c.gender, p.category_name
)
SELECT
  age_group,
  gender,
  category_name,
  total_quantity,
  total_net_amount,
  pref_rank
FROM member_pref
ORDER BY age_group, gender, pref_rank;

-- ============================================================================
-- Q12: ยอดขายเดลิเวอรีเทียบหน้าร้าน แต่ละสาขาเป็นเท่าไร
-- ============================================================================
SELECT
  s.store_name,
  f.channel,
  COUNT(DISTINCT f.order_id) AS order_count,
  SUM(f.net_amount)          AS total_net_amount,
  ROUND(
    SUM(f.net_amount) * 100.0
    / NULLIF(SUM(SUM(f.net_amount)) OVER (PARTITION BY s.store_name), 0),
    2
  ) AS channel_share_pct
FROM fact_sales f
JOIN dim_store s ON f.store_key = s.store_key
GROUP BY s.store_name, f.channel
ORDER BY s.store_name, total_net_amount DESC;
