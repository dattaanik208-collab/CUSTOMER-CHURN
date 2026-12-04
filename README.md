# Customer Churn & Sales Trend Analysis

An end-to-end Python project for exploring e-commerce orders, customer value, inactivity, and revenue trends.

> **Data note:** `data/raw/ecommerce_orders.csv` is a generated sample dataset for learning and demonstration. It is not real company or customer data. Replace it with your own data before making business decisions.

## What the project does

- Cleans and validates order records and creates revenue and calendar features.
- Builds monthly, quarterly, category, region, sales-channel, and customer-value summary tables.
- Calculates month-over-month and year-over-year revenue changes.
- Calculates customer recency, frequency, and monetary value, then assigns value tiers.
- Flags customers as Active, At Risk, or Inactive based on time since their last order.
- Writes a text summary with practical recommendations and two charts.

## Quick start

Open PowerShell in this folder and run:

```powershell
python -m pip install -r requirements.txt
python src/analyze.py
```

The analysis outputs are written to `reports/`. The supplied sample CSV is already included. To recreate it deterministically, run `python src/generate_sample_data.py`.

## Use your own data

Replace `data/raw/ecommerce_orders.csv` with a CSV containing these columns (column names are case-sensitive):

| Column | Meaning | Example |
|---|---|---|
| `OrderID` | Unique order or line-item ID | `ORD-10001` |
| `OrderDate` | Order date | `2025-02-14` |
| `CustomerID` | Stable customer identifier | `CUST-001` |
| `Product` | Product name | `Wireless Mouse` |
| `Category` | Product category | `Accessories` |
| `Quantity` | Units in the row | `2` |
| `UnitPrice` | Price per unit, in one consistent currency | `24.99` |
| `Region` | Customer or sales region | `West` |
| `Channel` | Sales channel | `Online` |

Then run `python src/analyze.py` again. Rows missing required values, invalid dates, non-positive quantities, or negative prices are excluded and counted in the report. Revenue is `Quantity × UnitPrice`; discounts, shipping, tax, and returns are not modeled unless already reflected in `UnitPrice`.

## How to read the customer labels

Customer value tiers are based on total observed revenue, split into three similarly sized groups (Low, Mid, High). Activity labels use the final order date in the dataset as the reference date: Active is 0–90 days since last order, At Risk is 91–180 days, and Inactive is over 180 days. These are simple analysis rules, not predictions of future churn. The observation window and purchase cycle matter, so adjust the thresholds for your business.

## Files

- `data/raw/ecommerce_orders.csv` — generated example data.
- `src/generate_sample_data.py` — reproducibly creates the example data.
- `src/analyze.py` — analysis pipeline.
- `reports/` — generated CSV tables, PNG charts, and recommendation summary.
- `requirements.txt` — Python dependencies.

## Outputs

`reports/` contains cleaned and featured order data, customer metrics, pivot-style summary tables, monthly trend calculations, charts, and `recommendations.txt`. The tables are CSV files and can be opened in Excel or imported into a spreadsheet tool.
