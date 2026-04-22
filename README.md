# Patent Data Pipeline Mini Project

ETL pipeline for USPTO patent data with SQL analysis and Streamlit dashboard.
A complete end-to-end data pipeline that collects, cleans, stores, and analyzes real-world patent data from the USPTO PatentsView database. Built with Python, pandas, SQLite, and Streamlit.

## Features

This project builds a simple data system that:
-  Collects patent data from USPTO bulk data files
-  Cleans and processes messy data using pandas
-  Stores structured data in a SQLite database
-  Runs analytical SQL queries (CTEs, Window Functions, Joins)
-  Generates CSV, JSON, and console reports
-  Provides an interactive Streamlit dashboard for visualization

## Run Instructions
1. Install requirements: `pip install -r requirements.txt`
2. Run pipeline: `python pipeline.py`
3. Launch dashboard: `streamlit run dashboard.py`