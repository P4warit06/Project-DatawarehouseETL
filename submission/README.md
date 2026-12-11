# INT294 Submission – Bean Box Coffee Data Warehouse

Due: 16 Dec 2569 (2026), 23:59. Files below match the 4 items the assignment asks for.

| # | Folder | What |
|---|--------|------|
| 1 | `1_Word_Report/` | Word report (English, with Thai under each part): business, 12 questions, ER diagram, star schema, SQL + results, Power BI analysis |
| 2 | `2_SQL_Scripts/` | `01_source_schema.sql` (OLTP `coffee_src`), `02_source_data.sql` (data), `03_dw_schema.sql` (star `coffee_dw`), `04_analytics_queries.sql` (Q1–Q12) |
| 3 | `3_Hop_Project/bean_box_coffee/` | Apache Hop 2.20 project: 7 pipelines (6 dims + fact) and workflow `workflows/load_coffee_dw.hwf` |
| 4 | `4_PowerBI/` | Power BI report (Overview + Q1–Q12 pages, connected to MySQL `coffee_dw`): `Bean_Box_Coffee_Report.pbix`, plus the same report as a PBIP project (folder `PBIP/`, zipped in `Bean_Box_Coffee_PowerBI_PBIP.zip`) |

## How to run
1. MySQL 8: run `01` → `02` → `03` in order. Run `02_source_data.sql` (11 MB, one `COMMIT` at the end) from the
   command line (`mysql -u root -p < 02_source_data.sql`) or Workbench **File → Run SQL Script**, not in the editor tab.
2. Hop: add `3_Hop_Project/bean_box_coffee` as a project. Set variable `DB_PASSWORD`
   (your MySQL password; DB password is not stored in the files). Run `load_coffee_dw.hwf`.
3. Run `04_analytics_queries.sql` against `coffee_dw`.
4. Open `4_PowerBI/Bean_Box_Coffee_Report.pbix` in Power BI Desktop (Windows) and click **Refresh**
   (MySQL `localhost`, `coffee_dw`) to load the data. The PBIP folder / zip is the same report in text form.

## Analytics results (Q1–Q12)

Results of `2_SQL_Scripts/04_analytics_queries.sql` run on `coffee_dw` after the full Hop load
(731 days, 5 stores, 20 products, 1,501 customers, 25 employees, 188,921 sale lines, 15.37M net sales).
Amounts are in baht. The full questions are in the Word report (`1_Word_Report/`), section 2.

| Q | Question | Result |
|---|----------|--------|
| 1 | Monthly sales/profit, 2025 vs 2024 | Net sales 7.09M → 8.28M (**+16.69%**); profit 4.78M → 5.54M (**+15.95%**). Monthly growth was about 27% in Jan–May 2025 and slowed to about 10% by Dec. |
| 2 | Best / worst store | **Siam** highest (4.43M net, 2.97M profit); **Bang Na** lowest (1.55M). Margin about 67% at every store. |
| 3 | Top 10 products | Iced Latte (29,992 cups, 2.18M), Iced Americano (25,553), Iced Thai Tea (20,793), Iced Caramel Macchiato (15,027), Iced Matcha Latte (13,834). |
| 4 | Category margin | Highest **Tea 69.5%** and Non-Coffee 69.3%; lowest **Snack 54.4%**. Coffee earns the most (8.50M net, 68.5%). |
| 5 | Busiest hours and days | Peak at **08:00** every day (Monday highest, 300K), second peak 12:00–13:00; sales fall off after 18:00. |
| 6 | Member tier vs non-member | Avg ticket: **Platinum 187.00**, Non-member 138.47, Silver 131.85, Gold 124.17. |
| 7 | Payment methods over time | PromptPay QR share grew from 26.0% (Q1 2024) to **40.1%** (Q4 2025); Cash fell from 27.2% to 13.0%. |
| 8 | Top employee per store | Siam: Pim Chaiyo (1.48M); Silom: Tanawat Saelim (1.23M); Ladprao: Nattapong Kaewmanee (0.89M); Ari: Anan Suksawat (0.86M); Bang Na: Boon Boonma (0.52M). |
| 9 | Weekday vs weekend (avg daily sales) | Ari 3,539 → 5,749 and Siam 5,823 → 6,653 are higher at weekends; Silom drops 5,969 → 2,750; Ladprao and Bang Na are about flat. Bang Na has fewer active days (579 vs 731). |
| 10 | Iced vs hot by month/season | Iced outsells hot in every month. Hot drinks peak in Winter (Dec 2025: 3,456 hot vs 6,616 iced); iced peaks in Summer (Apr 2025: 8,551). |
| 11 | Age/gender category preference | **Coffee** is rank 1 for every age and gender group, Tea is rank 2 in all 8 age/gender groups. |
| 12 | Delivery vs walk-in per store | Walk-in is 65–90% of sales. Delivery share is highest at **Bang Na (35.1%)** and lowest at Silom (10.4%). |
