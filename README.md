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

No passwords are stored in this repo. The Hop client is not committed: install it yourself.
