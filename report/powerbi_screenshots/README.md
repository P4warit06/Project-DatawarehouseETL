# Power BI screenshots for the Word report

Put one screenshot per Power BI page here, then rebuild the report:

| File | Page |
|---|---|
| `overview.png` | Overview |
| `q01.png` … `q12.png` | Q1 … Q12 |

`.jpg` / `.jpeg` also work. Any missing file falls back to the Python chart.

How to take them (Power BI Desktop, after **Refresh**):
- Open each page, hide the filter pane, and use **Win + Shift + S** to capture the report canvas, or
- **File → Export → Export to PDF**, then cut each page into a picture.

Rebuild:

```bash
python scripts/build_report_docx.py
cp report/Bean_Box_Coffee_DW_Report.docx submission/1_Word_Report/
```

Images wider than 1800 px are shrunk so the .docx stays small.
