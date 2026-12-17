# Multi-Table E-Commerce Data Pipeline & SQL Audit (Olist)

An automated Python (Pandas) and SQLite data reconciliation pipeline that ingests 9 relational e-commerce tables (1.5M+ total rows), prevents many-to-many join revenue duplication, translates foreign product categories, and outputs an executive Excel audit report.

# Business Problems Solved
* **Prevented Revenue Inflation:** Used SQL Common Table Expressions (`WITH`) to pre-aggregate `order_items` (112,650 rows) and `order_payments` (103,886 rows) separately before joining to `orders` (99,441 rows).
* **Standardized Multilingual Data:** Mapped Portuguese product categories to English and handled missing/null category translations cleanly.
* **SLA & Payment Auditing:** Flagged payment discrepancies (`>$0.05` variance between item totals and payments) and calculated delivery SLA breach rates across 96,000+ delivered orders.

## Deliverables Generated
* `Olist_Executive_Audit_Report.xlsx` — Multi-tab workbook containing `Monthly_KPIs`, `Top_15_Categories`, and `Data_Audit_Flags`.
* `top_categories_chart.png` — Executive revenue breakdown by product category.

![Top 10 Product Categories](top_categories_chart.png)

## How to Run Locally
1. Download the [Olist Brazilian E-Commerce Dataset]([https://kaggle.com](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce/)) and extract the CSVs into `raw_data/`.
2. Build the local SQLite database:
```bash
python setup_db.py
```
3. Run the SQL & Pandas reconciliation pipeline:
```bash
python generate_client_report.py
```
