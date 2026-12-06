# INT294 Data Warehouse Assignment — Checklist + 5-Day Roadmap

## Context
Folder has one file: `INT294_Assignment_2026.pdf`. Task: build a small data warehouse for one business, end to end.
Due: **16 Dec 2569 (2026) 23:59**. PDF says "Friday", but 16 Dec 2026 is a Wednesday — confirm with teacher. Plan finishes in 5 days, so buffer is big.

## What to build (from PDF)
1. Pick one business.
2. Write ≥10 business-strategy questions.
3. ER Diagram (source OLTP) + Star Schema (1 Fact, ≥5 Dims incl. Date) + data dictionary.
4. ETL in Apache Hop: pipelines + workflow that load dims and fact.
5. SQL queries answering each question + result tables.
6. Power BI charts + written analysis.

## Files to submit
- [ ] Word report (business, questions, ER, star schema, query results, charts + analysis)
- [ ] DB script (`.sql` — create source + DW tables, sample data)
- [ ] Hop project folder (zip)
- [ ] Power BI file (`.pbix`)

## Master checklist
- [ ] Choose business + get source data (Kaggle CSV or generate fake data)
- [ ] 10+ questions, each maps to fact measures + dims
- [ ] ER diagram (source tables)
- [ ] Star schema: `fact_sales` + `dim_date`, `dim_customer`, `dim_product`, `dim_store/branch`, `dim_employee` or `dim_payment`
- [ ] Data dictionary (table, column, type, meaning)
- [ ] `01_source.sql` (OLTP tables + data), `02_dw.sql` (star tables)
- [ ] Hop: 1 pipeline per dim, 1 for fact (lookup surrogate keys), 1 workflow runs all in order
- [ ] Date dim generated (Hop or SQL)
- [ ] 10 SQL queries + screenshot/result of each
- [ ] Power BI: connect DW, model star, ≥1 chart per question, slicers
- [ ] Analysis text per chart (what it says, what to do)
- [ ] Word report assembled, all screenshots in
- [ ] Zip + submit

## 5-Day roadmap
| Day | Goal | Done when |
|---|---|---|
| 1 | Pick business, get data, write 10 questions, draw ER | Data in hand; questions + ER image saved |
| 2 | Star schema + data dictionary; write `01_source.sql`, `02_dw.sql`; load source DB | Both scripts run clean on DB (MySQL/PostgreSQL) |
| 3 | Hop project: dim pipelines, fact pipeline, master workflow | Workflow runs green; row counts in DW match source |
| 4 | 10 SQL queries + results; Power BI report | Every question has query + chart |
| 5 | Analysis text, Word report, screenshots, zip, final check | All 4 files ready to submit |

Default stack (change if class used other): **PostgreSQL or MySQL + Apache Hop + Power BI Desktop (Windows)**. Power BI needs Windows — on Mac use a VM / lab PC.

Good easy business picks (Kaggle data exists): retail superstore sales, coffee shop sales, online shop (Olist), hotel booking.

## Verification
- Run scripts on empty DB → no errors.
- Run Hop workflow → all green; `SELECT COUNT(*)` per DW table > 0; fact count = source order-line count.
- Each SQL query returns rows; numbers match Power BI visuals.
- Report has every section listed on PDF page 3.
