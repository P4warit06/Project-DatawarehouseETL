# INT294 Submission – Bean Box Coffee Data Warehouse

Due: 16 Dec 2569 (2026), 23:59. Files below match the 4 items the assignment asks for.

| # | Folder | What |
|---|--------|------|
| 1 | `1_Word_Report/` | Word report: business, 12 questions, ER diagram, star schema, SQL + results, Power BI analysis |
| 2 | `2_SQL_Scripts/` | `01_source_schema.sql` (OLTP `coffee_src`), `02_source_data.sql` (data), `03_dw_schema.sql` (star `coffee_dw`), `04_analytics_queries.sql` (Q1–Q12) |
| 3 | `3_Hop_Project/bean_box_coffee/` | Apache Hop 2.20 project: 7 pipelines (6 dims + fact) and workflow `workflows/load_coffee_dw.hwf` |
| 4 | `4_PowerBI/` | Power BI report as a PBIP folder (`PBIP/powerbiProj.pbip`): Overview + Q1–Q12 pages, connected to MySQL `coffee_dw`; save it as `Bean_Box_Coffee_Report.pbix` before hand-in |

## How to run
1. MySQL 8: run `01` → `02` → `03` in order.
2. Hop: add `3_Hop_Project/bean_box_coffee` as a project. Set variable `DB_PASSWORD`
   (your MySQL password; DB password is not stored in the files). Run `load_coffee_dw.hwf`.
3. Run `04_analytics_queries.sql` against `coffee_dw`.
4. Open `4_PowerBI/PBIP/powerbiProj.pbip` in Power BI Desktop, Refresh (MySQL `localhost`, `coffee_dw`),
   then File → Save as → `4_PowerBI/Bean_Box_Coffee_Report.pbix` (replaces the old one).
