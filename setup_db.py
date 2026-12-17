import os
import sqlite3
import pandas as pd

raw_folder = 'raw_data'
db_name = 'olist_ecommerce.db'

conn = sqlite3.connect(db_name)

for file in os.listdir(raw_folder):
    if file.endswith('.csv'):
        # Clean table name (e.g., 'olist_orders_dataset.csv' -> 'orders')
        table_name = file.replace('olist_', '').replace('_dataset.csv', '').replace('.csv', '')
        file_path = os.path.join(raw_folder, file)
        
        df = pd.read_csv(file_path)
        df.to_sql(table_name, conn, if_exists='replace', index=False)
        print(f"Loaded '{table_name}': {len(df):,} rows")

conn.close()
print("\nDatabase 'olist_ecommerce.db' is ready!")
