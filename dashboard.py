import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px

st.set_page_config(page_title="Patent Dashboard", layout="wide")

# ========== CUSTOM STYLING - FIXED ==========
st.markdown("""
    <style>
    /* Main container padding */
    .main > div {
        padding: 0rem 1rem;
    }
    
    /* Metric card styling */
    div[data-testid="stMetricValue"] {
        background-color: #1f77b4;
        color: white !important;
        padding: 15px;
        border-radius: 10px;
        font-size: 2.2rem !important;
        font-weight: bold;
        text-align: center;
    }
    
    div[data-testid="stMetricLabel"] {
        background-color: #e8eaed;
        padding: 8px;
        border-radius: 8px;
        font-weight: 600;
        text-align: center;
        font-size: 1rem !important;
    }
    
    /* Fix subheader styling */
    .stSubheader {
        font-size: 1.3rem !important;
        font-weight: bold;
        margin-top: 20px;
        margin-bottom: 15px;
        text-align: center;
    }
    
    /* Chart container spacing */
    .stPlotlyChart {
        margin-top: 10px;
        margin-bottom: 20px;
    }
    
    /* Hide Plotly toolbar for cleaner look */
    .modebar {
        display: none !important;
    }
    
    /* Better spacing for columns */
    .row-widget.stColumn {
        padding: 0 10px;
    }
    </style>
""", unsafe_allow_html=True)
# ========================================

st.title("📊 Global Patent Intelligence Dashboard")
st.markdown("---")

# Load data from your existing database
@st.cache_data
def load_data():
    conn = sqlite3.connect('patent_db.sqlite')
    
    # Top inventors
    inventors = pd.read_sql_query("""
        SELECT i.name, COUNT(r.patent_id) as patents
        FROM inventors i
        JOIN relationships r ON i.inventor_id = r.inventor_id
        WHERE r.inventor_id IS NOT NULL
        GROUP BY i.inventor_id
        ORDER BY patents DESC
        LIMIT 10
    """, conn)
    
    # Top companies
    companies = pd.read_sql_query("""
        SELECT c.name, COUNT(r.patent_id) as patents
        FROM companies c
        JOIN relationships r ON c.company_id = r.company_id
        WHERE r.company_id IS NOT NULL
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

# ========== ROW 1: KEY METRICS ==========
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("📑 Total Patents", f"{trends['patents'].sum():,}")
with col2:
    st.metric("👥 Unique Inventors", f"{len(inventors):,}")
with col3:
    st.metric("🏢 Unique Companies", f"{len(companies):,}")
with col4:
    st.metric("📅 Years Covered", f"{len(trends)}")

st.markdown("---")

# ========== ROW 2: INVENTORS & COMPANIES ==========
col1, col2 = st.columns(2)

with col1:
    st.subheader("🏆 Top 10 Inventors")
    
    # Truncate long names
    inventors['short_name'] = inventors['name'].apply(lambda x: x[:25] + '...' if len(str(x)) > 25 else x)
    
    fig1 = px.bar(inventors.head(10), 
                  x='patents', 
                  y='short_name', 
                  orientation='h',
                  color='patents', 
                  color_continuous_scale='Blues',
                  text='patents')
    
    fig1.update_layout(
        yaxis={'categoryorder': 'total ascending', 'title': '', 'tickfont': {'size': 12}},
        xaxis={'title': 'Number of Patents', 'tickfont': {'size': 11}},
        height=500,
        margin=dict(l=10, r=10, t=30, b=10),
        coloraxis_showscale=False,
        uniformtext_minsize=10,
        uniformtext_mode='hide'
    )
    fig1.update_traces(textposition='outside', textfont_size=11)
    st.plotly_chart(fig1, use_container_width=True)

with col2:
    st.subheader("🏭 Top 10 Companies")
    
    # Truncate long company names
    companies['short_name'] = companies['name'].apply(lambda x: x[:20] + '...' if len(str(x)) > 20 else x)
    
    fig2 = px.bar(companies.head(10), 
                  x='patents', 
                  y='short_name', 
                  orientation='h',
                  color='patents', 
                  color_continuous_scale='Blues',  # Same color as left chart
                  text='patents')
    
    fig2.update_layout(
        yaxis={'categoryorder': 'total ascending', 'title': '', 'tickfont': {'size': 12}},
        xaxis={'title': 'Number of Patents', 'tickfont': {'size': 11}},
        height=500,
        margin=dict(l=10, r=10, t=30, b=10),
        coloraxis_showscale=False,
        uniformtext_minsize=10,
        uniformtext_mode='hide'
    )
    fig2.update_traces(textposition='outside', textfont_size=11)
    st.plotly_chart(fig2, use_container_width=True)

st.markdown("---")

# ========== ROW 3: PATENT TRENDS ==========
st.subheader("📈 Patent Trends Over Time")

# Check if we have enough data for a trend line
if len(trends) >= 2:
    fig3 = px.line(trends, 
                   x='year', 
                   y='patents', 
                   markers=True,
                   title="Patents Granted by Year",
                   labels={'year': 'Year', 'patents': 'Number of Patents'})
    
    fig3.update_layout(
        height=450,
        margin=dict(l=10, r=10, t=50, b=20),
        xaxis=dict(
            tickmode='linear',
            tickformat='d',  # Integer format for years
            dtick=1,  # Show every year
            tickangle=0
        ),
        yaxis=dict(
            tickformat=',d',  # Format numbers with commas
            title_font_size=12
        ),
        hovermode='x unified'
    )
    fig3.update_traces(
        line=dict(width=3, color='#1f77b4'),
        marker=dict(size=8, color='#1f77b4')
    )
    st.plotly_chart(fig3, use_container_width=True)
    
else:
    # If only one data point, show a metric card instead
    st.warning("⚠️ Limited data available for trend analysis")
    
    # Create simple metric display for single year
    if len(trends) == 1:
        single_year = trends.iloc[0]
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.info(f"📊 **{int(single_year['year'])}** Patent Count: **{int(single_year['patents']):,}**")
            st.caption("Add more years of data to see trends over time")

st.markdown("---")

# ========== ROW 4: COUNTRY DISTRIBUTION ==========
st.subheader("🌍 Top Countries by Patents")

fig4 = px.bar(countries, 
              x='country', 
              y='patents', 
              color='patents',
              color_continuous_scale='Blues',  # Consistent color scheme
              title="Patent Distribution by Country",
              labels={'country': 'Country', 'patents': 'Number of Patents'},
              text='patents')

fig4.update_layout(
    height=450,
    margin=dict(l=10, r=10, t=50, b=20),
    xaxis={'tickangle': -45, 'tickfont': {'size': 11}},
    yaxis={'tickformat': ',d', 'title_font_size': 12},
    coloraxis_showscale=False
)
fig4.update_traces(textposition='outside', textfont_size=11)
st.plotly_chart(fig4, use_container_width=True)

st.markdown("---")

# Footer
st.caption(f"📌 Data Source: USPTO PatentsView | Last Updated: {pd.Timestamp.now().strftime('%Y-%m-%d')} | Dashboard v2.0")