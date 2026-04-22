import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px

st.set_page_config(page_title="Patent Dashboard", layout="wide")

st.title(" Patent Data Dashboard")
st.markdown("---")

# Load data from your existing database
@st.cache_data
def load_data():
    conn = sqlite3.connect('patent_db.sqlite')
    
    
    inventors = pd.read_sql_query("""
        SELECT i.name, COUNT(r.patent_id) as patents
        FROM inventors i
        JOIN relationships r ON i.inventor_id = r.inventor_id
        GROUP BY i.inventor_id
        ORDER BY patents DESC
        LIMIT 10
    """, conn)
    
    
    companies = pd.read_sql_query("""
        SELECT c.name, COUNT(r.patent_id) as patents
        FROM companies c
        JOIN relationships r ON c.company_id = r.company_id
        GROUP BY c.company_id
        ORDER BY patents DESC
        LIMIT 10
    """, conn)
    
    # Trends over time
    trends = pd.read_sql_query("""
        SELECT year, COUNT(*) as patents
        FROM patents
        WHERE year IS NOT NULL
        GROUP BY year
        ORDER BY year
    """, conn)
    
    # Country distribution
    countries = pd.read_sql_query("""
        SELECT country, COUNT(DISTINCT patent_id) as patents
        FROM inventors i
        JOIN relationships r ON i.inventor_id = r.inventor_id
        WHERE country != 'Unknown'
        GROUP BY country
        ORDER BY patents DESC
        LIMIT 10
    """, conn)
    
    conn.close()
    return inventors, companies, trends, countries

inventors, companies, trends, countries = load_data()

# Row 1: Key Metrics
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Patents", f"{trends['patents'].sum():,}")
col2.metric("Unique Inventors", f"{len(inventors):,}")
col3.metric("Unique Companies", f"{len(companies):,}")
col4.metric("Years Covered", f"{len(trends)}")

st.markdown("---")


col1, col2 = st.columns(2)

with col1:
    st.subheader(" Top 10 Inventors")
    fig1 = px.bar(inventors.head(10), x='patents', y='name', orientation='h',
                  color='patents', color_continuous_scale='blues')
    fig1.update_layout(yaxis={'categoryorder': 'total ascending'}, height=400)
    st.plotly_chart(fig1, use_container_width=True)

with col2:
    st.subheader(" Top 10 Companies")
    fig2 = px.bar(companies.head(10), x='patents', y='name', orientation='h',
                  color='patents', color_continuous_scale='greens')
    fig2.update_layout(yaxis={'categoryorder': 'total ascending'}, height=400)
    st.plotly_chart(fig2, use_container_width=True)


st.subheader(" Patent Trends Over Time")
fig3 = px.line(trends, x='year', y='patents', markers=True,
               title="Patents Granted by Year")
st.plotly_chart(fig3, use_container_width=True)


st.subheader(" Top Countries by Patents")
fig4 = px.bar(countries, x='country', y='patents', color='patents',
              color_continuous_scale='reds')
st.plotly_chart(fig4, use_container_width=True)

st.markdown("---")
st.caption(f"Data Source: USPTO PatentsView | Last Updated: {pd.Timestamp.now().strftime('%Y-%m-%d')}")