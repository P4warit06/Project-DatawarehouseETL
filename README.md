# Bean Box Coffee – Data Warehouse & ETL (INT294)

Data warehouse for a fictional 5-branch coffee chain in Bangkok.
MySQL 8 source DB → Apache Hop ETL → star schema → Power BI dashboard.

## Folder map

```
.
├── docs/                 Assignment PDF, business questions, star schema notes, roadmap
├── report/               Final Word report (drafts/ = older version)
├── sql/                  Run in order: 01 → 02 → 03, then 04 for Q1–Q12
├── hop/bean_box_coffee/  Apache Hop project: 7 pipelines + 1 workflow
├── powerbi/              .pbix report + PBIP project (powerbiProj.*)
├── scripts/              Python: fake data generator, Word report builder
└── submission/           Ready-to-hand-in copy of the 4 deliverables
```

| Folder | Key files |
|--------|-----------|
| `sql/` | `01_source_schema.sql` (OLTP `coffee_src`), `02_source_data.sql`, `03_dw_schema.sql` (star `coffee_dw`), `04_analytics_queries.sql` |
| `hop/bean_box_coffee/` | `pipelines/dim_*.hpl`, `pipelines/fact_sales.hpl`, `workflows/load_coffee_dw.hwf` |
| `scripts/` | `gen_data.py` (rebuilds `sql/02_source_data.sql`, seed 42), `build_report_docx.py` (rebuilds `report/*.docx`) |

## How to run
1. **MySQL 8**: run `sql/01` → `02` → `03`.
2. **Apache Hop 2.20** ([download](https://hop.apache.org/download/)): add `hop/bean_box_coffee` as a project,
   set variable `DB_PASSWORD` to your MySQL password, run `workflows/load_coffee_dw.hwf`
   (dims first, then fact). Each pipeline ends with an Insert/Update (upsert) step writing straight into `coffee_dw` (no `.sql` dump files), so re-runs are safe.
   Command line (a `local` run config is included):
   ```bash
   ./hop-run.sh --project=bean_box_coffee --file='${PROJECT_HOME}/workflows/load_coffee_dw.hwf' --runconfig=local
   ```
   Hop reads `DB_PASSWORD` as a variable, so with the CLI pass it as a system property: `export HOP_OPTIONS="-DDB_PASSWORD=<your password>"`.
3. Run `sql/04_analytics_queries.sql` on `coffee_dw`.
4. Open `powerbi/Bean_Box_Coffee_Report.pbix` (or `powerbi/powerbiProj.pbip`) and Refresh.

## Analytics results (Q1–Q12)

Results of `sql/04_analytics_queries.sql` run on `coffee_dw` after the full Hop load
(731 days, 5 stores, 20 products, 1,501 customers, 25 employees, 188,921 sale lines, 15.37M net sales).
Amounts are in baht. Full questions are in `docs/01_business_questions.md`.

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

No passwords are stored in this repo. The Hop client is not committed: install it yourself.
