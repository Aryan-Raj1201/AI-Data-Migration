import os
import sqlite3
import random
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_DIR = os.path.join(BASE_DIR, "db")
os.makedirs(DB_DIR, exist_ok=True)

SRC_DB = os.path.join(DB_DIR, "source.db")
TGT_DB = os.path.join(DB_DIR, "target.db")

random.seed(42)

def rand_date(fmt="dd/mm/yyyy"):
    d = datetime(1985, 1, 1) + timedelta(days=random.randint(0, 12000))
    if fmt == "dd/mm/yyyy":
        return d.strftime("%d/%m/%Y")
    if fmt == "yyyy-mm-dd":
        return d.strftime("%Y-%m-%d")
    return d.strftime("%d-%b-%Y")

def rand_order_dt(fmt="iso"):
    d = datetime(2022, 1, 1) + timedelta(days=random.randint(0, 900), hours=random.randint(0, 23))
    if fmt == "iso":
        return d.strftime("%Y-%m-%d %H:%M:%S")
    if fmt == "slash":
        return d.strftime("%d/%m/%Y %H:%M")
    return d.isoformat()

def rand_money(fmt="USD"):
    v = round(random.uniform(10, 4000), 2)
    if fmt == "INR":
        return f"₹ {v:,.2f}"
    if fmt == "USD":
        return f"$ {v:,.2f}"
    return str(v)

def rand_phone():
    # mix of messy formats
    core = "".join([str(random.randint(0, 9)) for _ in range(10)])
    style = random.choice(["plain", "spaces", "dash", "country"])
    if style == "plain":
        return core
    if style == "spaces":
        return f"{core[:5]} {core[5:]}"
    if style == "dash":
        return f"{core[:3]}-{core[3:6]}-{core[6:]}"
    return f"+91{core}"

def build_source(conn):
    cur = conn.cursor()
    cur.executescript("""
    DROP TABLE IF EXISTS customer_profile;
    DROP TABLE IF EXISTS sales_orders;
    DROP TABLE IF EXISTS sales_order_items;

    CREATE TABLE customer_profile (
        customer_id INTEGER PRIMARY KEY,
        name_full TEXT,
        email TEXT,
        dob TEXT,
        phone TEXT,
        addr1 TEXT,
        city TEXT,
        state TEXT,
        postal TEXT,
        loyalty_tier TEXT,
        created_at TEXT
    );

    CREATE TABLE sales_orders (
        sales_order_id INTEGER PRIMARY KEY,
        customer_id INTEGER,
        order_time TEXT,
        amount_text TEXT,
        currency TEXT,
        order_status TEXT,
        channel TEXT,
        FOREIGN KEY(customer_id) REFERENCES customer_profile(customer_id)
    );

    CREATE TABLE sales_order_items (
        line_id INTEGER PRIMARY KEY,
        sales_order_id INTEGER,
        sku TEXT,
        qty TEXT,
        unit_price TEXT,
        discount_pct TEXT,
        FOREIGN KEY(sales_order_id) REFERENCES sales_orders(sales_order_id)
    );
    """)

    tiers = ["BRONZE", "SILVER", "GOLD", "PLATINUM"]
    channels = ["WEB", "MOBILE", "STORE"]
    statuses = ["placed", "paid", "shipped", "cancelled"]

    # customers
    for cid in range(1001, 1051):  # 50 customers
        # introduce some bad rows
        bad_email = random.random() < 0.10
        bad_dob = random.random() < 0.10

        full = random.choice(["Aarav", "Isha", "Rohan", "Meera", "Kabir", "Sana"]) + " " + random.choice(["Sharma", "Khan", "Patel", "Verma"])
        email = f"user{cid}@example.com" if not bad_email else f"user{cid}#example.com"
        dob = rand_date(fmt=random.choice(["dd/mm/yyyy", "yyyy-mm-dd"])) if not bad_dob else "31/31/2000"
        phone = rand_phone()
        addr1 = random.choice(["12 MG Road", "88 Lake View", "7 Park Street", "221B Baker Street"])
        city = random.choice(["Indore", "Bhopal", "Pune", "Delhi"])
        state = random.choice(["MP", "MH", "DL"])
        postal = str(random.randint(100000, 999999))
        tier = random.choice(tiers)
        created_at = rand_order_dt(fmt="iso")

        cur.execute("""
            INSERT INTO customer_profile
            (customer_id, name_full, email, dob, phone, addr1, city, state, postal, loyalty_tier, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (cid, full, email, dob, phone, addr1, city, state, postal, tier, created_at))

    # orders + items
    order_id = 5001
    line_id = 90001
    for _ in range(120):
        cust_id = random.randint(1001, 1055)  # some will be orphaned intentionally
        ot = rand_order_dt(fmt=random.choice(["iso", "slash"]))
        currency = random.choice(["INR", "USD"])
        amt = rand_money(fmt=currency)
        status = random.choice(statuses)
        channel = random.choice(channels)

        cur.execute("""
            INSERT INTO sales_orders
            (sales_order_id, customer_id, order_time, amount_text, currency, order_status, channel)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (order_id, cust_id, ot, amt, currency, status, channel))

        # items per order
        for _ in range(random.randint(1, 4)):
            sku = random.choice(["SKU-AX1", "SKU-BB2", "SKU-CC3", "SKU-DD4"])
            qty = str(random.randint(1, 5)) if random.random() > 0.05 else "two"  # bad qty sometimes
            unit = rand_money(fmt=random.choice(["USD", "INR"]))
            disc = str(random.choice([0, 5, 10, 15])) if random.random() > 0.05 else "N/A"

            cur.execute("""
                INSERT INTO sales_order_items
                (line_id, sales_order_id, sku, qty, unit_price, discount_pct)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (line_id, order_id, sku, qty, unit, disc))

            line_id += 1

        order_id += 1

    conn.commit()


def build_target(conn):
    cur = conn.cursor()
    cur.executescript("""
    DROP TABLE IF EXISTS customers;
    DROP TABLE IF EXISTS addresses;
    DROP TABLE IF EXISTS orders;
    DROP TABLE IF EXISTS order_items;

    CREATE TABLE customers (
        customer_uuid TEXT PRIMARY KEY,
        first_name TEXT,
        last_name TEXT,
        email TEXT,
        date_of_birth TEXT,
        phone_e164 TEXT,
        loyalty_level TEXT,
        created_at TEXT
    );

    CREATE TABLE addresses (
        address_uuid TEXT PRIMARY KEY,
        customer_uuid TEXT,
        line1 TEXT,
        city TEXT,
        state TEXT,
        postal_code TEXT,
        FOREIGN KEY(customer_uuid) REFERENCES customers(customer_uuid)
    );

    CREATE TABLE orders (
        order_uuid TEXT PRIMARY KEY,
        customer_uuid TEXT,
        order_datetime TEXT,
        total_amount REAL,
        currency TEXT,
        status TEXT,
        channel TEXT,
        FOREIGN KEY(customer_uuid) REFERENCES customers(customer_uuid)
    );

    CREATE TABLE order_items (
        item_uuid TEXT PRIMARY KEY,
        order_uuid TEXT,
        sku TEXT,
        quantity INTEGER,
        unit_price REAL,
        discount_pct INTEGER,
        FOREIGN KEY(order_uuid) REFERENCES orders(order_uuid)
    );
    """)
    conn.commit()


def main():
    # recreate dbs
    if os.path.exists(SRC_DB):
        os.remove(SRC_DB)
    if os.path.exists(TGT_DB):
        os.remove(TGT_DB)

    src = sqlite3.connect(SRC_DB)
    tgt = sqlite3.connect(TGT_DB)

    build_source(src)
    build_target(tgt)

    src.close()
    tgt.close()
    print("Enterprise synthetic v2 created (source.db, target.db).")


if __name__ == "__main__":
    main()
