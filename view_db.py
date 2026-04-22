import sqlite3
import pandas as pd

conn = sqlite3.connect('patent_db.sqlite')

# List all tables
tables = pd.read_sql_query("SELECT name FROM sqlite_master WHERE type='table';", conn)
print(" TABLES:")
print(tables)
print("\n" + "="*50)

# View each table
for table in ['patents', 'inventors', 'companies', 'relationships']:
    print(f"\n {table.upper()}:")
    df = pd.read_sql_query(f"SELECT * FROM {table} LIMIT 5;", conn)
    print(df)

conn.close()