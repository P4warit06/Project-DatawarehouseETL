"""Make fake POS data for Bean Box Coffee -> sql/02_source_data.sql (MySQL INSERTs).
Seeded, so same output every run. Patterns are built in so the 10+ questions have real answers.
"""
import random
from datetime import date, datetime, timedelta
from pathlib import Path

random.seed(42)
OUT = Path(__file__).resolve().parent.parent / "sql" / "02_source_data.sql"
START, END = date(2024, 1, 1), date(2025, 12, 31)

# store_id, name, district, open_date, base orders/day, weekday factor, weekend factor, delivery share
STORES = [
    (1, "Siam",     "Pathum Wan", date(2022, 3, 1), 38, 1.0, 1.15, 0.15),
    (2, "Silom",    "Bang Rak",   date(2022, 8, 1), 34, 1.15, 0.55, 0.10),  # office area: weekend drop
    (3, "Ari",      "Phaya Thai", date(2023, 1, 15), 26, 0.9, 1.45, 0.20),  # cafe hopping: weekend boom
    (4, "Ladprao",  "Chatuchak",  date(2023, 6, 1), 24, 1.0, 1.0, 0.30),
    (5, "Bang Na",  "Bang Na",    date(2024, 6, 1), 18, 1.0, 0.9, 0.35),
]
CATS = [(1, "Coffee"), (2, "Tea"), (3, "Non-Coffee"), (4, "Bakery"), (5, "Snack")]
# id, cat, name, temp, price, cost, popularity weight
PRODUCTS = [
    (1, 1, "Espresso", "Hot", 55, 14, 3), (2, 1, "Americano", "Hot", 60, 15, 6),
    (3, 1, "Americano", "Iced", 65, 17, 12), (4, 1, "Latte", "Hot", 70, 22, 6),
    (5, 1, "Latte", "Iced", 75, 24, 14), (6, 1, "Cappuccino", "Hot", 70, 22, 5),
    (7, 1, "Mocha", "Iced", 80, 27, 6), (8, 1, "Caramel Macchiato", "Iced", 85, 29, 7),
    (9, 2, "Thai Tea", "Iced", 60, 16, 9), (10, 2, "Matcha Latte", "Iced", 85, 32, 6),
    (11, 2, "Lemon Tea", "Iced", 55, 12, 4), (12, 2, "Green Tea", "Hot", 50, 10, 2),
    (13, 3, "Cocoa", "Iced", 65, 20, 5), (14, 3, "Pink Milk", "Iced", 55, 15, 3),
    (15, 3, "Cocoa", "Hot", 60, 18, 2), (16, 4, "Croissant", "N/A", 65, 28, 5),
    (17, 4, "Banana Cake", "N/A", 55, 20, 4), (18, 4, "Brownie", "N/A", 60, 22, 4),
    (19, 5, "Ham Cheese Sandwich", "N/A", 89, 45, 3), (20, 5, "Cookie", "N/A", 35, 10, 3),
]
PAYMENTS = [(1, "Cash", "Cash"), (2, "Credit Card", "Card"), (3, "PromptPay QR", "QR"),
            (4, "TrueMoney Wallet", "E-Wallet"), (5, "LINE MAN", "Delivery App")]
TIERS = {"Silver": 0.05, "Gold": 0.10, "Platinum": 0.15}
FIRST = ["Somchai", "Somsri", "Anan", "Nok", "Krit", "Ploy", "Tanawat", "Pim", "Arthit", "Mali",
         "Chai", "Fah", "Nattapong", "Kanya", "Boon", "Jira", "Wichai", "May", "Ton", "Aom"]
LAST = ["Srisuk", "Wongsa", "Chaiyo", "Thongdee", "Kaewmanee", "Saelim", "Boonma", "Rattana",
        "Suksawat", "Phromma", "Jaidee", "Meesuk"]
HOUR_W = {7: 6, 8: 12, 9: 10, 10: 7, 11: 6, 12: 10, 13: 9, 14: 6, 15: 8, 16: 6, 17: 5, 18: 4, 19: 3, 20: 2}


def name():
    return random.choice(FIRST), random.choice(LAST)


def rand_date(a, b):
    return a + timedelta(days=random.randint(0, (b - a).days))


def q(v):
    if v is None:
        return "NULL"
    if isinstance(v, (int, float)):
        return str(v)
    return "'" + str(v).replace("'", "''") + "'"


def inserts(table, cols, rows, batch=1000):
    out = []
    for i in range(0, len(rows), batch):
        vals = ",\n".join("(" + ",".join(q(v) for v in r) + ")" for r in rows[i:i + batch])
        out.append(f"INSERT INTO {table} ({','.join(cols)}) VALUES\n{vals};")
    return "\n".join(out)


# --- master data
stores = [(s[0], s[1], s[2], "Bangkok", s[3].isoformat()) for s in STORES]
employees, emp_by_store, eid = [], {}, 1
for s in STORES:
    for pos in ["Manager", "Barista", "Barista", "Barista", "Cashier"]:
        f, l = name()
        employees.append((eid, s[0], f, l, pos, max(s[3], rand_date(date(2022, 1, 1), date(2024, 1, 1))).isoformat()))
        # some staff sell more -> Q8 has a winner
        emp_by_store.setdefault(s[0], []).append((eid, {"Manager": 1, "Cashier": 4}.get(pos, random.choice([2, 3, 5]))))
        eid += 1

customers = []
for cid in range(1, 1501):
    f, l = name()
    tier = random.choices(list(TIERS), [70, 22, 8])[0]
    bd = rand_date(date(1965, 1, 1), date(2006, 12, 31))
    customers.append((cid, f, l, random.choice("MF"), bd.isoformat(), tier, rand_date(date(2023, 1, 1), date(2025, 6, 30)).isoformat()))
cust_age = {c[0]: 2025 - int(c[4][:4]) for c in customers}
cust_tier = {c[0]: c[5] for c in customers}
cust_join = {c[0]: date.fromisoformat(c[6]) for c in customers}
cust_ids = [c[0] for c in customers]

# --- transactions
orders, items, oid, iid = [], [], 1, 1
d = START
while d <= END:
    month, wd = d.month, d.weekday()
    growth = 1 + 0.12 * ((d - START).days / 365)          # ~12% YoY growth
    season = {4: 1.1, 12: 1.15, 7: 0.9, 8: 0.9}.get(month, 1.0)
    iced_boost = 2.0 if month in (3, 4, 5) else (0.7 if month in (12, 1) else 1.0)
    for sid, _, _, opened, base, wk, we, deliv in STORES:
        if d < opened:
            continue
        n = int(random.gauss(base * (we if wd >= 5 else wk) * growth * season, 3))
        for _ in range(max(n, 0)):
            hour = random.choices(list(HOUR_W), list(HOUR_W.values()))[0]
            ts = datetime(d.year, d.month, d.day, hour, random.randint(0, 59), random.randint(0, 59))
            channel = "Delivery" if random.random() < deliv else "Walk-in"
            cust = random.choice(cust_ids) if random.random() < 0.55 else None
            if cust and cust_join[cust] > d:
                cust = None
            if channel == "Delivery":
                pay = 5
            else:  # QR grows over time, cash shrinks
                t = (d - START).days / 730
                pay = random.choices([1, 2, 3, 4], [35 - 20 * t, 15, 30 + 20 * t, 20])[0]
            emps = emp_by_store[sid]
            emp = random.choices([e for e, _ in emps], [w for _, w in emps])[0]
            orders.append((oid, ts.isoformat(sep=" "), sid, emp, cust, pay, channel))
            tier = cust_tier.get(cust)
            n_items = random.choices([1, 2, 3, 4], [55, 30, 10, 5])[0] + (1 if tier == "Platinum" else 0)
            for _ in range(n_items):
                young = cust and cust_age[cust] < 30
                w = []
                for p in PRODUCTS:
                    pw = p[6] * (iced_boost if p[3] == "Iced" else 1)
                    if young and p[1] in (2, 3):
                        pw *= 1.8   # young members like tea / non-coffee
                    if hour < 10 and p[1] == 4:
                        pw *= 1.6   # bakery at breakfast
                    w.append(pw)
                p = random.choices(PRODUCTS, w)[0]
                qty = random.choices([1, 2, 3], [80, 15, 5])[0]
                disc = round(p[4] * qty * TIERS[tier], 2) if tier else 0
                items.append((iid, oid, p[0], qty, p[4], disc))
                iid += 1
            oid += 1
    d += timedelta(days=1)

# self-check: FKs and sane totals
emp_ids = {e[0] for e in employees}
assert all(o[3] in emp_ids and o[5] in {p[0] for p in PAYMENTS} for o in orders)
assert {i[1] for i in items} == {o[0] for o in orders}
assert all(i[5] < i[3] * i[4] for i in items)

parts = [
    "-- generated by scripts/gen_data.py (seed 42). Run after 01_source_schema.sql",
    "USE coffee_src;",
    "SET autocommit=0;",
    inserts("stores", ["store_id", "store_name", "district", "province", "open_date"], stores),
    inserts("employees", ["employee_id", "store_id", "first_name", "last_name", "position", "hire_date"], employees),
    inserts("customers", ["customer_id", "first_name", "last_name", "gender", "birth_date", "member_tier", "join_date"], customers),
    inserts("product_categories", ["category_id", "category_name"], CATS),
    inserts("products", ["product_id", "category_id", "product_name", "temperature", "unit_price", "unit_cost"], [p[:6] for p in PRODUCTS]),
    inserts("payment_methods", ["payment_method_id", "method_name", "method_type"], PAYMENTS),
    inserts("orders", ["order_id", "order_datetime", "store_id", "employee_id", "customer_id", "payment_method_id", "channel"], orders),
    inserts("order_items", ["order_item_id", "order_id", "product_id", "quantity", "unit_price", "discount_amount"], items),
    "COMMIT;",
]
OUT.write_text("\n".join(parts) + "\n", encoding="utf-8")
print(f"orders={len(orders)} items={len(items)} customers={len(customers)} -> {OUT}")
