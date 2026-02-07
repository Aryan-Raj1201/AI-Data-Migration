import os
import sqlite3
import uuid
import random
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_DIR = os.path.join(BASE_DIR, "db")
os.makedirs(DB_DIR, exist_ok=True)

SRC_PATH = os.path.join(DB_DIR, "source.db")
TGT_PATH = os.path.join(DB_DIR, "target.db")

def rand_date_str():
    d = datetime(1985, 1, 1) + timedelta(days=random.randint(0, 12000))
    fmt = random.choice(["%d/%m/%Y", "%Y-%m-%d", "%d-%b-%Y"])
    return d.strftime(fmt)

def messy_phone():
    core = "9" + "".join(str(random.randint(0,9)) for _ in range(9))
    return random.choice([f"+91-{core}", f"({core[:3]}) {core[3:6]}-{core[6:]}", f"91{core}", core])

def messy_money(x):
    s = f"{x:,.2f}"
    return random.choice([f"₹{s}", f"${s}", s, f"INR {s}"])

def setup_source(conn):
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS order_lines")
    cur.execute("DROP TABLE IF EXISTS orders_hdr")
    cur.execute("DROP TABLE IF EXISTS cust_master")

    cur.execute("""
    CREATE TABLE cust_master(
        cust_id INTEGER PRIMARY KEY,
        full_name TEXT,
        email_addr TEXT,
        dob_txt TEXT,
        phone_raw TEXT,
        addr_line TEXT,
        city TEXT,
        state TEXT,
        zip_txt TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE orders_hdr(
        order_id INTEGER PRIMARY KEY,
        cust_id INTEGER,
        order_ts TEXT,
        total_amt_txt TEXT,
        status_txt TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE order_lines(
        line_id INTEGER PRIMARY KEY,
        order_id INTEGER,
        sku_code TEXT,
        qty_txt TEXT,
        unit_price_txt TEXT
    )
    """)

    conn.commit()

def setup_target(conn):
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS order_items")
    cur.execute("DROP TABLE IF EXISTS orders")
    cur.execute("DROP TABLE IF EXISTS addresses")
    cur.execute("DROP TABLE IF EXISTS customers")

    cur.execute("""
    CREATE TABLE customers(
        customer_uuid TEXT PRIMARY KEY,
        first_name TEXT,
        last_name TEXT,
        email TEXT,
        date_of_birth TEXT,
        phone_e164 TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE addresses(
        address_id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_uuid TEXT,
        line1 TEXT,
        city TEXT,
        state TEXT,
        postal_code TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE orders(
        order_uuid TEXT PRIMARY KEY,
        customer_uuid TEXT,
        order_datetime TEXT,
        total_amount REAL,
        status TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE order_items(
        item_id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_uuid TEXT,
        sku TEXT,
        quantity INTEGER,
        unit_price REAL
    )
    """)
    conn.commit()

def seed_source(conn, n_customers=50, n_orders=120):
    cur = conn.cursor()

    firsts = ["Amit","Neha","Ravi","Priya","Sanya","Arjun","Isha","Kabir","Meera","Rahul"]
    lasts  = ["Sharma","Verma","Gupta","Singh","Khan","Patel","Das","Jain","Yadav","Roy"]
    cities = ["Bhopal","Indore","Delhi","Mumbai","Pune","Jaipur"]
    states = ["MP","MH","DL","RJ"]

    # Customers
    for cid in range(1, n_customers + 1):
        fn = random.choice(firsts)
        ln = random.choice(lasts)
        name = f"{fn} {ln}"
        # Intentional bad/duplicate emails sometimes
        email = random.choice([
            f"{fn.lower()}.{ln.lower()}@gmail.com",
            f"{fn.lower()}{cid}@example.com",
            None,
            f"{fn.lower()}..{ln.lower()}@gmail.com"  # messy
        ])
        dob = rand_date_str()
        phone = messy_phone()
        addr = random.choice(["12 MG Road", "221B Baker St", "45 Sector 7", None])
        city = random.choice(cities)
        state = random.choice(states)
        zipc = random.choice(["462001", "452010", "110001", "400001", ""])
        cur.execute("""
            INSERT INTO cust_master VALUES(?,?,?,?,?,?,?,?,?)
        """, (cid, name, email, dob, phone, addr, city, state, zipc))

    # Orders (some orphan cust_id)
    statuses = ["placed","shipped","delivered","cancelled","returned"]
    base = datetime(2023,1,1)

    for oid in range(1, n_orders + 1):
        cust_id = random.choice([random.randint(1, n_customers), random.randint(1, n_customers), 9999])  # orphan sometimes
        dt = base + timedelta(days=random.randint(0, 500), hours=random.randint(0,23))
        order_ts = random.choice([dt.strftime("%Y-%m-%d %H:%M:%S"), dt.strftime("%d/%m/%Y %H:%M")])
        total = round(random.uniform(200, 20000), 2)
        total_txt = messy_money(total)
        status = random.choice(statuses)
        cur.execute("""
            INSERT INTO orders_hdr VALUES(?,?,?,?,?)
        """, (oid, cust_id, order_ts, total_txt, status))

        # Lines (qty/price as text)
        for _ in range(random.randint(1, 4)):
            sku = random.choice(["SKU-101","SKU-202","SKU-303","SKU-404"])
            qty = random.choice([str(random.randint(1,5)), f"{random.randint(1,5)}.0", "two"])  # "two" bad
            price = messy_money(round(random.uniform(50, 5000), 2))
            cur.execute("""
                INSERT INTO order_lines(order_id, sku_code, qty_txt, unit_price_txt)
                VALUES(?,?,?,?)
            """, (oid, sku, qty, price))

    conn.commit()

def main():
    src = sqlite3.connect(SRC_PATH)
    tgt = sqlite3.connect(TGT_PATH)

    setup_source(src)
    setup_target(tgt)

    seed_source(src, n_customers=50, n_orders=120)

    src.close()
    tgt.close()
    print("Enterprise synthetic databases created (source.db, target.db).")

if __name__ == "__main__":
    main()
