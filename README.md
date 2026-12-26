# Marketing Campaign Analysis

A Python tool that turns an Excel or CSV file of marketing campaigns into tables and charts, to show where the budget earns money and where it loses it.

![Dashboard](dashboard.png)

## What it does

- Loads any Excel or CSV file you choose
- Cleans messy input: text such as `$1,200`, alternative column titles, and rows squeezed into one column
- Compares return on ad spend (ROAS) by channel, objective and region
- Shows a sales funnel from impressions to conversions
- Lists the campaigns that lost money
- Saves a four-chart dashboard as `dashboard.png`

## Findings from the sample dataset (120 campaigns)

- Email returned about $28.66 per $1 spent; the other channels returned $1.44 to $2.13.
- 19 campaigns earned less than they cost, using about 16% of total spend.
- Retargeting had the highest ROAS (12.27) and Brand Awareness the lowest (2.04).

**Suggested next steps:** review the losing campaigns, and test a small increase in the Email budget before committing more.

**Limits:** ROAS counts ad spend only, not product or other costs. Some campaigns were still active, and a high ROAS may not hold with a bigger budget.

## How to run

```
pip install -r requirements.txt
python main.py
```

Choose your data file in the window that opens, then pick an option from the menu.

## Data format

Column titles go in the first row of the first sheet.

| Column | Needed |
|---|---|
| Campaign_Name | Yes |
| Spend_USD (or Cost) | Yes |
| Revenue_USD (or Revenue) | Yes |
| Channel, Objective, Region, Status | Optional |
| Impressions, Clicks, Leads, Conversions | Optional |

## Built with

Python, pandas, Matplotlib and Rich.
