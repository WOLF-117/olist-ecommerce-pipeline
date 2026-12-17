import sqlite3
import pandas as pd
import matplotlib.pyplot as plt

conn = sqlite3.connect('olist_ecommerce.db')

# 1. SQL Pipeline: Pre-aggregate items & payments to avoid revenue duplication
query = """
WITH order_totals AS (
    SELECT 
        order_id,
        COUNT(order_item_id) AS item_count,
        SUM(price) AS product_revenue,
        SUM(freight_value) AS shipping_revenue
    FROM order_items
    GROUP BY order_id
),
payment_totals AS (
    SELECT 
        order_id,
        SUM(payment_value) AS total_paid,
        MAX(payment_installments) AS max_installments
    FROM order_payments
    GROUP BY order_id
)
SELECT 
    o.order_id,
    c.customer_unique_id,
    c.customer_city,
    c.customer_state,
    o.order_status,
    o.order_purchase_timestamp,
    o.order_delivered_customer_date,
    o.order_estimated_delivery_date,
    COALESCE(ot.item_count, 0) AS item_count,
    COALESCE(ot.product_revenue, 0) AS product_revenue,
    COALESCE(ot.shipping_revenue, 0) AS shipping_revenue,
    COALESCE(pt.total_paid, 0) AS total_paid
FROM orders o
LEFT JOIN customers c ON o.customer_id = c.customer_id
LEFT JOIN order_totals ot ON o.order_id = ot.order_id
LEFT JOIN payment_totals pt ON o.order_id = pt.order_id;
"""

df = pd.read_sql_query(query, conn)

# 2. Category Revenue Query (Handling Portuguese -> English & missing translations)
cat_query = """
SELECT 
    COALESCE(t.product_category_name_english, p.product_category_name, 'Uncategorized') AS category,
    COUNT(oi.order_item_id) AS units_sold,
    ROUND(SUM(oi.price), 2) AS gross_revenue
FROM order_items oi
JOIN orders o ON oi.order_id = o.order_id
LEFT JOIN products p ON oi.product_id = p.product_id
LEFT JOIN product_category_name_translation t 
    ON p.product_category_name = t.product_category_name
WHERE o.order_status = 'delivered'
GROUP BY category
ORDER BY gross_revenue DESC;
"""
category_df = pd.read_sql_query(cat_query, conn)
conn.close()

# 3. Pandas Cleaning & SLA Audit
df['customer_city'] = df['customer_city'].str.strip().str.title()
df['purchase_date'] = pd.to_datetime(df['order_purchase_timestamp'])
df['delivered_date'] = pd.to_datetime(df['order_delivered_customer_date'])
df['estimated_date'] = pd.to_datetime(df['order_estimated_delivery_date'])

# Flag payment discrepancies (where total_paid differs from product + shipping by > $0.05)
df['expected_total'] = df['product_revenue'] + df['shipping_revenue']
df['payment_discrepancy'] = (df['total_paid'] - df['expected_total']).round(2)

# Filter to delivered orders for SLA delivery audit
delivered = df[df['order_status'] == 'delivered'].copy()
delivered['days_to_deliver'] = (delivered['delivered_date'] - delivered['purchase_date']).dt.days
delivered['late_delivery'] = delivered['delivered_date'] > delivered['estimated_date']

# 4. Build Executive Summary Tables
monthly_summary = (
    delivered.assign(month=delivered['purchase_date'].dt.to_period('M').astype(str))
    .groupby('month', as_index=False)
    .agg(
        delivered_orders=('order_id', 'count'),
        unique_customers=('customer_unique_id', 'nunique'),
        net_product_revenue=('product_revenue', 'sum'),
        late_deliveries=('late_delivery', 'sum')
    )
)
monthly_summary['late_rate_pct'] = ((monthly_summary['late_deliveries'] / monthly_summary['delivered_orders']) * 100).round(2)
monthly_summary['net_product_revenue'] = monthly_summary['net_product_revenue'].round(2)

# Audit table: Orders with payment mismatches or missing delivery dates
audit_issues = df[
    (df['payment_discrepancy'].abs() > 0.05) | 
    ((df['order_status'] == 'delivered') & (df['delivered_date'].isna()))
][['order_id', 'order_status', 'expected_total', 'total_paid', 'payment_discrepancy', 'delivered_date']]

# Clean category names for presentation
category_df['category'] = category_df['category'].str.replace('_', ' ').str.title()

# 5. Export Multi-Tab Client Excel Deliverable
output_excel = 'Olist_Executive_Audit_Report.xlsx'
with pd.ExcelWriter(output_excel, engine='openpyxl') as writer:
    monthly_summary.to_excel(writer, sheet_name='Monthly_KPIs', index=False)
    category_df.head(15).to_excel(writer, sheet_name='Top_15_Categories', index=False)
    audit_issues.to_excel(writer, sheet_name='Data_Audit_Flags', index=False)

print(f"Saved Excel report: {output_excel}")
print(f"Total delivered orders audited: {len(delivered):,}")
print(f"Audit anomalies flagged: {len(audit_issues):,}")

# 6. Generate Clean Portfolio Visual (Top 10 Categories Chart)
top10 = category_df.head(10).sort_values('gross_revenue', ascending=True)
plt.figure(figsize=(10, 5.5))
bars = plt.barh(top10['category'], top10['gross_revenue'] / 1000, color='#2b5c8f')
plt.title('Top 10 Revenue-Generating Product Categories (Delivered Orders)', fontsize=13, fontweight='bold', pad=12)
plt.xlabel('Gross Product Revenue ($ Thousands)', fontsize=10)
plt.grid(axis='x', linestyle='--', alpha=0.5)
plt.tight_layout()
plt.savefig('top_categories_chart.png', dpi=300)
print("Saved visual chart: top_categories_chart.png")
