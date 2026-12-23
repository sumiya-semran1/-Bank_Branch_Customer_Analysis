# Bank Customer, Branch and Loan Portfolio Analysis

A SQL-first analysis of a retail bank with 40 branches: portfolio health, branch performance, loan quality by product and period, cross-sell and dormant accounts. Includes an Excel dashboard.

**Author:** Sumiya Semran S P  
**Tools:** SQL (SQLite), Python (pandas, matplotlib, seaborn, scipy), Excel (dashboard with charts and formulas)

## Business situation
A retail and small-business bank has grown its lending quickly. Management wants to know whether the growth came at the cost of loan quality, which branches and products need attention, and where the next opportunities are. The project answers 11 questions, each with its own SQL query, using standard banking measures such as PAR30, PAR90 (NPA), dormancy and vintage analysis.

## Data
`data/` holds four tables (branches, customers, accounts, loans) as CSV files and as one SQLite database, `bank.db`. **The data is simulated** with `data/generate_data.py` (fixed seed): 12,000 customers, 40 branches in five regions, 17,094 deposit accounts and about 5,071 loans, snapshot date 31 Dec 2025, amounts in INR. Real bank data is confidential, so patterns such as weaker collections in some branches and a rushed lending period were built in on purpose. The project shows the analysis method, not facts about a real bank.

## What is in the project
| Part | What it is |
|---|---|
| `sql/` | 11 SQL queries: joins, CTEs, window functions (`RANK`, running shares), CASE logic and UNION ALL |
| `bank_analysis.ipynb` | Runs the queries, draws the charts, runs two significance tests, ends with findings and recommendations |
| `dashboard/bank_dashboard.xlsx` | Dashboard with KPI cards and 6 charts, a branch scorecard and data sheets, all calculated with formulas |
| `powerbi/` | Everything needed for the Power BI version of the dashboard: ready-to-load tables, DAX measures, a colour theme, a page layout and a step-by-step build guide |
| `images/` | Charts saved from the notebook |

## Key findings
- **Portfolio:** deposits ₹81.0 crore, loan book ₹134.4 crore, PAR30 4.8%, PAR90 1.4%. Lending grew 86% in 2025.
- **Risk is concentrated.** The ten riskiest branches hold 14% of the loan book but 35% of PAR30. 11 branches grew faster than the portfolio while carrying above-average PAR30 (worst: Nashik Main, Patna Main, Jabalpur Main, Dehradun Main).
- **A lending push went bad.** Loans disbursed from 2024 Q3 to 2025 Q1 were bad 10.9% of the time against 7.1% earlier (z-test p < 0.001). Newer loans look better only because they are too young to judge.
- **Rural and farmers:** rural branches have a PAR30 of 12.3% against 4.0% in urban branches, and farmers are the weakest borrower segment.
- **Products:** Micro and Business loans carry the most risk. Micro loans still have the best risk-adjusted yield, but cost to serve is not in the data.
- **Cross-sell:** 47% of customers hold only a savings or current account, and 1,271 of them keep balances of ₹50,000 or more.
- **Dormancy:** ₹8.9 crore sits in dormant accounts, and customers who do not use digital banking go dormant more often (19.6% vs 13.2%).

![Growth vs quality](images/03_growth_vs_quality.png)
![Vintage bad-loan rate](images/05_vintage_bad_rate.png)
![Loan products](images/04_loan_products.png)
![Cross-sell](images/08_cross_sell.png)

## Recommendations
1. Review underwriting and collections in the risky-growth branches before setting new growth targets.
2. Audit the loans disbursed between 2024 Q3 and 2025 Q1, and watch the 2025 Q2 onwards vintages as they mature.
3. Match repayment dates for farmers and small traders to their cash flows, and add field collections in rural branches.
4. Measure the cost to serve of Micro loans before expanding them.
5. Offer fixed or recurring deposits to savings-only customers with healthy balances.
6. Run a reactivation campaign for dormant accounts, and help older customers onboard to mobile banking.

## Limitations
- Simulated data, so the patterns are built in and real figures would be messier.
- One snapshot in time, so PAR cannot be tracked month by month.
- No cost of funds, operating costs or collateral. The 60% loss given default behind the risk-adjusted yield is an assumption.
- Branch growth rates are volatile because some 2024 bases are small.

## How to run
Download this repository (green **Code** button, then **Download ZIP**), unzip it, and in a terminal inside the folder:
```bash
pip install -r requirements.txt
jupyter notebook bank_analysis.ipynb
```
To rebuild the data and database: `python data/generate_data.py`  
The SQL files can also be run in any SQLite tool (for example DB Browser for SQLite) against `data/bank.db`.  
The Excel dashboard opens in Excel or LibreOffice with no setup.

## Project structure
```
├── README.md
├── bank_analysis.ipynb
├── requirements.txt
├── data/        branches.csv, customers.csv, accounts.csv, loans.csv, bank.db, generate_data.py
├── sql/         11 analysis queries
├── dashboard/   bank_dashboard.xlsx
├── powerbi/     data/, measures.dax, theme.json, layout_wireframe.png, BUILD_GUIDE.md
└── images/
```

## Next steps
- Track PAR monthly by branch and vintage with an early-warning trigger.
- Build a model to predict which loans turn bad within 90 days.
- Add cost to serve per product for a true profitability view.
