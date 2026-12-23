"""
Generates the SIMULATED retail-bank dataset used in this project.

Output (run from the project root:  python data/generate_data.py):
    data/branches.csv, customers.csv, accounts.csv, loans.csv
    data/bank.db   (SQLite database with the same four tables)

Real bank data is confidential, so everything is simulated with a fixed seed. The bank is a
fictional retail and small-business bank with 40 branches in five regions. Snapshot date: 2025-12-31.
Patterns built in on purpose (the analysis should be able to find them):
  * a few branches pushed loan growth hard in 2024-25 and collected badly (risky growth)
  * loans disbursed between mid-2024 and early 2025 went bad more often (a rushed growth period)
  * micro and business loans are riskier than gold, home and vehicle loans
  * rural branches and farmers carry more delinquency and more dormant accounts
  * younger customers use digital banking more; non-digital customers go dormant more
  * many savings customers hold no other product (cross-sell opportunity)
Amounts are in Indian rupees (INR).
"""
import sqlite3, os
import numpy as np
import pandas as pd

rng = np.random.default_rng(33)
AS_OF = pd.Timestamp("2025-12-31")
N_CUSTOMERS = 12000

# ------------------------------------------------------------------ branches
city_info = [  # city, region, type
    ("Hyderabad", "South", "Urban"), ("Bengaluru", "South", "Urban"), ("Chennai", "South", "Urban"), ("Kochi", "South", "Urban"),
    ("Coimbatore", "South", "Semi-urban"), ("Vijayawada", "South", "Semi-urban"), ("Madurai", "South", "Rural"), ("Mysuru", "South", "Semi-urban"),
    ("Delhi", "North", "Urban"), ("Lucknow", "North", "Urban"), ("Jaipur", "North", "Urban"), ("Chandigarh", "North", "Urban"),
    ("Dehradun", "North", "Semi-urban"), ("Kanpur", "North", "Rural"), ("Agra", "North", "Semi-urban"),
    ("Kolkata", "East", "Urban"), ("Bhubaneswar", "East", "Urban"), ("Patna", "East", "Semi-urban"), ("Ranchi", "East", "Semi-urban"),
    ("Guwahati", "East", "Semi-urban"), ("Siliguri", "East", "Rural"),
    ("Mumbai", "West", "Urban"), ("Pune", "West", "Urban"), ("Ahmedabad", "West", "Urban"), ("Surat", "West", "Urban"),
    ("Nagpur", "West", "Semi-urban"), ("Nashik", "West", "Rural"),
    ("Bhopal", "Central", "Urban"), ("Indore", "Central", "Urban"), ("Raipur", "Central", "Semi-urban"), ("Jabalpur", "Central", "Rural"),
]
second = ["Hyderabad", "Bengaluru", "Chennai", "Delhi", "Mumbai", "Pune", "Kolkata", "Ahmedabad", "Jaipur"]
rows = [(f"{c} Main", c, r, t) for c, r, t in city_info]
rows += [(f"{c} Branch 2", c, r, t) for c, r, t in city_info if c in second]
branches = pd.DataFrame(rows, columns=["branch_name", "city", "region", "branch_type"])
branches.insert(0, "branch_id", [f"BR{i:02d}" for i in range(1, len(branches) + 1)])
branches["opened_year"] = rng.integers(2008, 2024, len(branches))

risky = ["Surat Main", "Patna Main", "Lucknow Main", "Pune Branch 2"]       # fast growth, weak collections
stars = ["Kochi Main", "Chennai Main", "Ahmedabad Main"]                      # fast growth, good collections
type_size = {"Urban": 1.3, "Semi-urban": 1.0, "Rural": 0.7}
branches["size"] = [type_size[t] * rng.lognormal(0, 0.35) for t in branches["branch_type"]]
branches["push"] = [1.0 if n in risky + stars else 0.0 for n in branches["branch_name"]]
branches["collection"] = [(-1.2 if n in risky else 1.0 if n in stars else rng.normal(0, 0.8)) for n in branches["branch_name"]]
bidx = {b: i for i, b in enumerate(branches["branch_id"])}

# ----------------------------------------------------------------- customers
occ_p = {"Urban": [.38, .24, .16, .12, .02, .08], "Semi-urban": [.25, .25, .24, .12, .08, .06], "Rural": [.08, .18, .26, .14, .30, .04]}
occs = ["Salaried", "Self-employed", "Micro-entrepreneur", "Homemaker", "Farmer", "Student"]
bid = rng.choice(branches["branch_id"], size=N_CUSTOMERS, p=branches["size"] / branches["size"].sum())
btype = branches.set_index("branch_id")["branch_type"]
occupation = np.array([rng.choice(occs, p=occ_p[btype[b]]) for b in bid])
age = np.array([int(np.clip(rng.normal(21, 2) if o == "Student" else rng.normal(45 if o == "Farmer" else 39, 11), 18, 70)) for o in occupation])
female_p = {"Homemaker": 0.95, "Micro-entrepreneur": 0.65}
gender = np.array(["Female" if rng.random() < female_p.get(o, 0.5) else "Male" for o in occupation])
span = (AS_OF - pd.Timestamp("2015-01-01")).days
joined = pd.Timestamp("2015-01-01") + pd.to_timedelta((rng.beta(1.3, 1.0, N_CUSTOMERS) * span).astype(int), unit="D")
dig_base = {"Urban": 0.72, "Semi-urban": 0.55, "Rural": 0.35}
digital = np.array([int(rng.random() < np.clip(dig_base[btype[b]] - (a - 35) * 0.012, 0.05, 0.95)) for b, a in zip(bid, age)])
inc_p = {"Salaried": [.2, .5, .3], "Self-employed": [.25, .45, .30], "Micro-entrepreneur": [.55, .38, .07],
         "Homemaker": [.6, .35, .05], "Farmer": [.65, .30, .05], "Student": [.9, .09, .01]}
income = np.array([rng.choice(["Low", "Medium", "High"], p=inc_p[o]) for o in occupation])
customers = pd.DataFrame({"customer_id": [f"CU{i:05d}" for i in range(1, N_CUSTOMERS + 1)], "branch_id": bid, "age": age,
                          "gender": gender, "occupation": occupation, "income_band": income,
                          "joined_date": joined, "digital_active": digital})

# ------------------------------------------------------------------ accounts
bal_med = {"Low": 6000, "Medium": 22000, "High": 80000}
acc_rows, aid = [], 1
for _, c in customers.iterrows():
    prods = [("Savings", c["joined_date"], rng.lognormal(np.log(bal_med[c["income_band"]]), 0.9))]
    high = c["income_band"] == "High"
    if rng.random() < 0.12 + 0.10 * high:
        prods.append(("Fixed Deposit", None, rng.lognormal(np.log(120000 if high else 60000), 0.7)))
    if rng.random() < (0.25 if c["occupation"] in ("Salaried", "Micro-entrepreneur") else 0.18):
        prods.append(("Recurring Deposit", None, rng.lognormal(np.log(25000), 0.8)))
    if rng.random() < (0.15 if c["occupation"] in ("Self-employed", "Micro-entrepreneur") else 0.01):
        prods.append(("Current", None, rng.lognormal(np.log(50000), 1.0)))
    t = btype[c["branch_id"]]
    for prod, opened, bal in prods:
        if opened is None:
            room = max((AS_OF - c["joined_date"]).days, 1)
            opened = c["joined_date"] + pd.Timedelta(days=int(rng.integers(0, room)))
        p_dorm = {"Savings": .14, "Current": .18, "Recurring Deposit": .04, "Fixed Deposit": .02}[prod]
        p_dorm *= (1.4 if c["digital_active"] == 0 else 1) * (1.3 if t == "Rural" else 1) * (1.2 if c["age"] > 55 else 1)
        if rng.random() < min(p_dorm, 0.6):
            last = AS_OF - pd.Timedelta(days=int(rng.integers(185, 900)))
        else:
            last = AS_OF - pd.Timedelta(days=int(rng.integers(0, 90)))
        last = max(last, opened)
        acc_rows.append({"account_id": f"AC{aid:06d}", "customer_id": c["customer_id"], "product": prod,
                         "open_date": opened, "balance": round(float(bal), 2), "last_txn_date": last,
                         "status": "Dormant" if (AS_OF - last).days > 180 else "Active"})
        aid += 1
accounts = pd.DataFrame(acc_rows)

# --------------------------------------------------------------------- loans
loan_prob = {"Salaried": .30, "Self-employed": .45, "Micro-entrepreneur": .55, "Farmer": .38, "Homemaker": .30, "Student": .04}
prod_mix = {"Salaried": {"Personal Loan": 45, "Home Loan": 20, "Vehicle Loan": 20, "Gold Loan": 15},
            "Self-employed": {"Business Loan": 45, "Personal Loan": 20, "Gold Loan": 15, "Vehicle Loan": 10, "Home Loan": 10},
            "Micro-entrepreneur": {"Micro Loan": 55, "Business Loan": 25, "Gold Loan": 20},
            "Farmer": {"Gold Loan": 45, "Micro Loan": 35, "Personal Loan": 20},
            "Homemaker": {"Micro Loan": 60, "Gold Loan": 30, "Personal Loan": 10},
            "Student": {"Personal Loan": 100}}
amt_rng = {"Micro Loan": (15000, 60000), "Personal Loan": (50000, 500000), "Business Loan": (100000, 1500000),
           "Gold Loan": (30000, 300000), "Home Loan": (800000, 4000000), "Vehicle Loan": (80000, 800000)}
rate_rng = {"Micro Loan": (22, 26), "Personal Loan": (14, 20), "Business Loan": (16, 21), "Gold Loan": (11, 14),
            "Home Loan": (9.5, 11.5), "Vehicle Loan": (11, 15)}
ten_rng = {"Micro Loan": (12, 24), "Personal Loan": (12, 60), "Business Loan": (24, 60), "Gold Loan": (12, 12),
           "Home Loan": (120, 240), "Vehicle Loan": (36, 60)}
prod_eff = {"Micro Loan": 0.5, "Business Loan": 0.4, "Personal Loan": 0.2, "Gold Loan": -0.9, "Home Loan": -1.2, "Vehicle Loan": -0.3}
occ_eff = {"Farmer": 0.4, "Micro-entrepreneur": 0.3, "Salaried": -0.4}
q_start = [pd.Timestamp(2022, 1, 1) + pd.DateOffset(months=3 * i) for i in range(16)]
base_w = np.array([1 + 0.07 * i for i in range(16)])
bpush = branches.set_index("branch_id")["push"]
bcoll = branches.set_index("branch_id")["collection"]

loan_rows, lid = [], 1
for _, c in customers.iterrows():
    n_loans = int(rng.random() < loan_prob[c["occupation"]])
    if n_loans and rng.random() < 0.15:
        n_loans = 2
    for _ in range(n_loans):
        mix = prod_mix[c["occupation"]]
        prod = rng.choice(list(mix), p=np.array(list(mix.values())) / sum(mix.values()))
        w = base_w.copy()
        w[10:] *= 1 + 1.0 * bpush[c["branch_id"]]          # growth push from 2024 Q3
        w[12:] *= 1 + 0.5 * bpush[c["branch_id"]]          # and again through 2025
        earliest = c["joined_date"] + pd.Timedelta(days=30)          # a loan cannot predate the customer
        ends = [q_start[i + 1] if i < 15 else AS_OF + pd.Timedelta(days=1) for i in range(16)]
        ok = np.array([e > earliest for e in ends])
        if not ok.any():
            continue
        w = w * ok
        qi = int(rng.choice(16, p=w / w.sum()))
        start = max(q_start[qi], earliest)
        end = ends[qi]
        disb = start + pd.Timedelta(days=int(rng.integers(0, max((end - start).days, 1))))
        lo, hi = amt_rng[prod]
        step = 500 if prod == "Micro Loan" else 1000
        amount = int(round((lo + (hi - lo) * rng.beta(1.5, 3)) / step) * step)
        tenure = int(rng.integers(ten_rng[prod][0], ten_rng[prod][1] + 1))
        rate = round(float(rng.uniform(*rate_rng[prod])), 1)
        loan_rows.append({"loan_id": f"LN{lid:06d}", "customer_id": c["customer_id"], "branch_id": c["branch_id"],
                          "product": prod, "disbursed_date": disb, "amount": amount, "tenure_months": tenure,
                          "interest_rate": rate, "occupation": c["occupation"]})
        lid += 1
loans = pd.DataFrame(loan_rows)

mob = ((AS_OF - loans["disbursed_date"]).dt.days / 30.0).to_numpy()
rural = np.array([btype[b] == "Rural" for b in loans["branch_id"]])
vint = ((loans["disbursed_date"] >= "2024-07-01") & (loans["disbursed_date"] <= "2025-03-31")).to_numpy()

def p_del(intercept):
    z = (intercept + loans["product"].map(prod_eff).to_numpy() + loans["occupation"].map(occ_eff).fillna(0).to_numpy()
         - 1.0 * loans["branch_id"].map(bcoll).to_numpy() + 0.7 * vint + 0.3 * rural)
    return 1 / (1 + np.exp(-z)) * np.clip(mob / 6, 0.15, 1.0)

lo_i, hi_i = -8.0, 4.0
for _ in range(60):                          # calibrate to ~11% of loans delinquent
    mid = (lo_i + hi_i) / 2
    if p_del(mid).mean() > 0.11:
        hi_i = mid
    else:
        lo_i = mid
p = p_del((lo_i + hi_i) / 2)
delinquent = rng.random(len(loans)) < p

elapsed = np.clip((AS_OF - loans["disbursed_date"]).dt.days / 30.0 / loans["tenure_months"], 0, 1).to_numpy()
matured = elapsed >= 1.0
dpd = np.zeros(len(loans), dtype=int)
bucket = rng.choice(4, size=len(loans), p=[.34, .26, .16, .24])
lows, highs = [1, 31, 61, 91], [30, 60, 90, 360]
for i in np.where(delinquent)[0]:
    dpd[i] = int(rng.integers(lows[bucket[i]], highs[bucket[i]] + 1))
status = np.where(~delinquent & matured, "Closed", "Active")
frac = np.where(loans["product"] == "Gold Loan", 1.0, 1 - elapsed)
outstanding = np.where(status == "Closed", 0.0,
                       np.where(delinquent, loans["amount"] * np.maximum(frac, 0.35), loans["amount"] * np.maximum(frac, 0.02)))
loans["outstanding"] = outstanding.round(0)
loans["dpd"] = dpd
loans["status"] = status
loans = loans.drop(columns=["occupation"])

# --------------------------------------------------------------------- save
branches_out = branches[["branch_id", "branch_name", "city", "region", "branch_type", "opened_year"]]
for df in (customers, accounts, loans):
    for col in df.columns:
        if str(df[col].dtype).startswith("datetime"):
            df[col] = df[col].dt.strftime("%Y-%m-%d")
tables = {"branches": branches_out, "customers": customers, "accounts": accounts, "loans": loans}
for name, frame in tables.items():
    frame.to_csv(f"data/{name}.csv", index=False)
if os.path.exists("data/bank.db"):
    os.remove("data/bank.db")
con = sqlite3.connect("data/bank.db")
for name, frame in tables.items():
    frame.to_sql(name, con, index=False)
con.executescript("""
CREATE INDEX idx_cust_branch ON customers(branch_id);
CREATE INDEX idx_acc_cust ON accounts(customer_id);
CREATE INDEX idx_loan_cust ON loans(customer_id);
CREATE INDEX idx_loan_branch ON loans(branch_id);
""")
con.close()
print({k: len(v) for k, v in tables.items()})
