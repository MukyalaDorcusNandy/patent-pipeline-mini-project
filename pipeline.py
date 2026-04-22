
import pandas as pd
import sqlite3
import json
import os

print("="*60)
print("PATENT DATA PIPELINE - STARTING")
print("="*60)

# Create folders
os.makedirs('clean_data', exist_ok=True)
os.makedirs('reports', exist_ok=True)

#1. LOAD DATA ----------
print("\n Step 1: Loading data...")

print("   Loading patents...")
patent = pd.read_csv('data/g_patent.tsv', sep='\t', nrows=100000, low_memory=False)

print("   Loading abstracts...")
abstract = pd.read_csv('data/g_patent_abstract.tsv', sep='\t', nrows=100000, low_memory=False)
abstract = abstract[['patent_id', 'patent_abstract']]

print("   Loading inventors...")
inventor = pd.read_csv('data/g_inventor_disambiguated.tsv', sep='\t', nrows=100000, low_memory=False)

print("   Loading assignees...")
assignee = pd.read_csv('data/g_assignee_disambiguated.tsv', sep='\t', nrows=100000, low_memory=False)

print("   Loading locations...")
location = pd.read_csv('data/g_location_disambiguated.tsv', sep='\t', low_memory=False)
location = location[['location_id', 'disambig_country']]

print(" Data loaded!")

#2. CLEAN PATENTS -----
print("\n Step 2: Cleaning patents...")
patents = patent[['patent_id', 'patent_title', 'patent_date']].copy()
patents.rename(columns={'patent_title': 'title'}, inplace=True)
patents['year'] = pd.to_datetime(patents['patent_date'], errors='coerce').dt.year
patents = patents.merge(abstract, on='patent_id', how='left')
patents.rename(columns={'patent_abstract': 'abstract'}, inplace=True)
patents = patents[patents['patent_id'].notna()]
patents.drop_duplicates(subset=['patent_id'], inplace=True)
patents = patents.drop(columns=['patent_date'], errors='ignore')
print(f"    {len(patents):,} patents")

#3. CLEAN INVENTORS -----
print("\n Step 3: Cleaning inventors...")
inventors = inventor[['inventor_id', 'disambig_inventor_name_first', 'disambig_inventor_name_last', 'location_id']].copy()
inventors.rename(columns={
    'disambig_inventor_name_first': 'first',
    'disambig_inventor_name_last': 'last'
}, inplace=True)
inventors['name'] = inventors['first'].fillna('') + ' ' + inventors['last'].fillna('')
inventors['name'] = inventors['name'].str.strip()
inventors = inventors[inventors['inventor_id'].notna()]
inventors.drop_duplicates(subset=['inventor_id'], inplace=True)

loc = location.rename(columns={'disambig_country': 'country'})
inventors = inventors.merge(loc, on='location_id', how='left')
inventors['country'] = inventors['country'].fillna('Unknown')
inventors = inventors[['inventor_id', 'name', 'country']]
print(f"    {len(inventors):,} inventors")

#  4. CLEAN COMPANIES - USING CORRECT COLUMN NAME ----------
print("\n Step 4: Cleaning companies...")

# Check if the correct column exists
if 'disambig_assignee_organization' in assignee.columns:
    companies_raw = assignee[['assignee_id', 'disambig_assignee_organization']].copy()
    companies_raw.rename(columns={'disambig_assignee_organization': 'name'}, inplace=True)
    print("    Found 'disambig_assignee_organization' column")
elif 'raw_assignee_organization' in assignee.columns:
    companies_raw = assignee[['assignee_id', 'raw_assignee_organization']].copy()
    companies_raw.rename(columns={'raw_assignee_organization': 'name'}, inplace=True)
    print("    Found 'raw_assignee_organization' column")
else:
    print("    Using assignee_id as company name")
    companies_raw = assignee[['assignee_id']].copy()
    companies_raw['name'] = 'Company_' + companies_raw['assignee_id'].astype(str)

# Rename to company_id for database
companies = companies_raw.rename(columns={'assignee_id': 'company_id'})
companies = companies[companies['company_id'].notna()]
companies = companies[companies['name'].notna()]
companies['name'] = companies['name'].astype(str).str[:200]
companies.drop_duplicates(subset=['company_id'], inplace=True)
print(f"    {len(companies):,} companies")

#5. RELATIONSHIPS ----------
print("\n Step 5: Creating relationships...")
inv_rel = inventor[['patent_id', 'inventor_id']].copy()
inv_rel['company_id'] = None

ass_rel = assignee[['patent_id', 'assignee_id']].copy()
ass_rel = ass_rel.rename(columns={'assignee_id': 'company_id'})
ass_rel['inventor_id'] = None

relationships = pd.concat([inv_rel, ass_rel], ignore_index=True)
relationships = relationships[relationships['patent_id'].notna()]
relationships.drop_duplicates(inplace=True)
relationships = relationships[['patent_id', 'inventor_id', 'company_id']]
print(f"    {len(relationships):,} relationships")

# 6. SAVE CSV ----------
print("\n Step 6: Saving CSV files...")
patents.to_csv('clean_data/clean_patents.csv', index=False)
inventors.to_csv('clean_data/clean_inventors.csv', index=False)
companies.to_csv('clean_data/clean_companies.csv', index=False)
relationships.to_csv('clean_data/clean_relationships.csv', index=False)
print("    CSV files saved")

# 7. CREATE DATABASE ----------
print("\n Step 7: Creating database...")
conn = sqlite3.connect('patent_db.sqlite')

conn.execute('DROP TABLE IF EXISTS patents')
conn.execute('CREATE TABLE patents (patent_id TEXT PRIMARY KEY, title TEXT, abstract TEXT, year INTEGER)')

conn.execute('DROP TABLE IF EXISTS inventors')
conn.execute('CREATE TABLE inventors (inventor_id TEXT PRIMARY KEY, name TEXT, country TEXT)')

conn.execute('DROP TABLE IF EXISTS companies')
conn.execute('CREATE TABLE companies (company_id TEXT PRIMARY KEY, name TEXT)')

conn.execute('DROP TABLE IF EXISTS relationships')
conn.execute('CREATE TABLE relationships (patent_id TEXT, inventor_id TEXT, company_id TEXT)')

print("    Tables created")

patents.to_sql('patents', conn, if_exists='append', index=False)
inventors.to_sql('inventors', conn, if_exists='append', index=False)
companies.to_sql('companies', conn, if_exists='append', index=False)
relationships.to_sql('relationships', conn, if_exists='append', index=False)
print("    Data inserted")

#8. SQL QUERIES ----------
print("\n Step 8: Running SQL queries...")

queries = {
    "Q1_Top_Inventors": """
        SELECT i.name, COUNT(DISTINCT r.patent_id) as patent_count
        FROM inventors i
        JOIN relationships r ON i.inventor_id = r.inventor_id
        WHERE r.inventor_id IS NOT NULL
        GROUP BY i.inventor_id
        ORDER BY patent_count DESC
        LIMIT 10
    """,
    "Q2_Top_Companies": """
        SELECT c.name, COUNT(DISTINCT r.patent_id) as patent_count
        FROM companies c
        JOIN relationships r ON c.company_id = r.company_id
        WHERE r.company_id IS NOT NULL
        GROUP BY c.company_id
        ORDER BY patent_count DESC
        LIMIT 10
    """,
    "Q3_Top_Countries": """
        SELECT i.country, COUNT(DISTINCT r.patent_id) as patent_count
        FROM inventors i
        JOIN relationships r ON i.inventor_id = r.inventor_id
        WHERE i.country != 'Unknown'
        GROUP BY i.country
        ORDER BY patent_count DESC
        LIMIT 10
    """,
    "Q4_Trends_Over_Time": """
        SELECT year, COUNT(*) as patent_count
        FROM patents
        WHERE year IS NOT NULL
        GROUP BY year
        ORDER BY year
    """,
    "Q5_JOIN_Query": """
        SELECT p.patent_id, p.title, i.name as inventor_name, c.name as company_name
        FROM patents p
        LEFT JOIN relationships rp ON p.patent_id = rp.patent_id
        LEFT JOIN inventors i ON rp.inventor_id = i.inventor_id
        LEFT JOIN companies c ON rp.company_id = c.company_id
        LIMIT 100
    """,
    "Q6_CTE_Query": """
        WITH TopInventors AS (
            SELECT inventor_id, COUNT(patent_id) as cnt
            FROM relationships
            WHERE inventor_id IS NOT NULL
            GROUP BY inventor_id
            ORDER BY cnt DESC
            LIMIT 5
        )
        SELECT i.name, ti.cnt
        FROM TopInventors ti
        JOIN inventors i ON ti.inventor_id = i.inventor_id
    """,
    "Q7_Ranking_Query": """
        SELECT i.name, COUNT(r.patent_id) as patent_count,
               RANK() OVER (ORDER BY COUNT(r.patent_id) DESC) as rank
        FROM inventors i
        JOIN relationships r ON i.inventor_id = r.inventor_id
        WHERE r.inventor_id IS NOT NULL
        GROUP BY i.inventor_id
        ORDER BY rank
        LIMIT 10
    """
}

for name, sql in queries.items():
    try:
        df = pd.read_sql_query(sql, conn)
        df.to_csv(f'reports/{name}.csv', index=False)
        print(f"    {name}.csv")
    except Exception as e:
        print(f"    {name}: {str(e)[:50]}")

#9. CONSOLE REPORT ----------
print("\n" + "="*60)
print("PATENT REPORT")
print("="*60)
print(f" Total Patents: {len(patents):,}")

top_inv = pd.read_sql_query(queries["Q1_Top_Inventors"], conn)
print("\n TOP INVENTORS:")
for i, row in top_inv.head(5).iterrows():
    print(f"   {i+1}. {row['name'][:40]} - {row['patent_count']} patents")

top_co = pd.read_sql_query(queries["Q2_Top_Companies"], conn)
print("\n TOP COMPANIES:")
for i, row in top_co.head(5).iterrows():
    print(f"   {i+1}. {row['name'][:40]} - {row['patent_count']} patents")

top_ct = pd.read_sql_query(queries["Q3_Top_Countries"], conn)
print("\n TOP COUNTRIES:")
for i, row in top_ct.head(5).iterrows():
    print(f"   {i+1}. {row['country']} - {row['patent_count']} patents")

#10. EXPORT REPORTS ----------
print("\n Step 9: Exporting reports...")
top_inventors = pd.read_sql_query(queries["Q1_Top_Inventors"], conn)
top_companies = pd.read_sql_query(queries["Q2_Top_Companies"], conn)
country_trends = pd.read_sql_query(queries["Q3_Top_Countries"], conn)

top_inventors.to_csv('reports/top_inventors.csv', index=False)
top_companies.to_csv('reports/top_companies.csv', index=False)
country_trends.to_csv('reports/country_trends.csv', index=False)

json_report = {
    "total_patents": len(patents),
    "top_inventors": top_inventors.head(5).to_dict(orient='records'),
    "top_companies": top_companies.head(5).to_dict(orient='records'),
    "top_countries": country_trends.head(5).to_dict(orient='records')
}
with open('reports/report.json', 'w') as f:
    json.dump(json_report, f, indent=2)

conn.close()

print("\n" + "="*60)
print(" PIPELINE COMPLETE ")
print("="*60)
print("\n Output:")
print("   clean_data/ - 4 CSV files")
print("   reports/ - Query results + JSON")
print("   patent_db.sqlite")
print("\n Done")