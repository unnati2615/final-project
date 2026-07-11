# E-Commerce Order Analytics System

## How to run

1. Generate the raw data
```
python3 generate_data.py
```
This creates orders.csv, order_items.csv, products.csv and customers.csv with some intentional bad data mixed in (missing customer ids, wrong date formats, negative quantities, messy product names, invalid emails).

2. Clean the data
```
pip install pandas
python3 clean_data.py
```
This reads the raw csvs, fixes date formats, normalizes product names, checks for invalid emails and referential integrity issues, and writes out the clean csvs (orders_clean.csv, products_clean.csv, etc) plus a cleaning_report.txt with everything it found.

3. Load into SQLite and run analysis
The cleaned csvs get loaded into ecommerce.db. All the SQL queries for revenue, top customers, cohort analysis, running totals etc are in analysis.sql, just open it in any sqlite client or run:
```
sqlite3 ecommerce.db < analysis.sql
```

4. Run the report tool
```
python3 report_tool.py
```
It asks for a report type (daily/weekly/monthly) and a start date, then prints a summary with total orders, revenue, unique customers, top 3 products and % change vs the previous period.

5. Run the edge case tests
```
python3 test_edge_cases.py
```

## Files
- generate_data.py - creates the 4 raw csv files
- clean_data.py - cleaning functions + report
- analysis.sql - all 16 SQL queries (basic, intermediate, advanced)
- report_tool.py - CLI summary report tool, uses only sqlite3
- test_edge_cases.py - edge case tests
- ecommerce.db - sqlite database with cleaned data already loaded
- cleaning_report.txt - output of the cleaning step
