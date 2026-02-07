import sqlite3, hashlib, json

def table_null_counts(conn, table):
    cur = conn.cursor()
    cols = [r[1] for r in cur.execute(f"PRAGMA table_info({table})").fetchall()]
    out = {}
    for c in cols:
        out[c] = cur.execute(f"SELECT SUM(CASE WHEN {c} IS NULL THEN 1 ELSE 0 END) FROM {table}").fetchone()[0]
    return out

def duplicate_count(conn, table, key_col):
    cur = conn.cursor()
    q = f"""
    SELECT SUM(cnt - 1) FROM (
      SELECT {key_col} as k, COUNT(*) cnt
      FROM {table}
      GROUP BY {key_col}
      HAVING COUNT(*) > 1
    )
    """
    v = cur.execute(q).fetchone()[0]
    return int(v or 0)

def fk_orphans(conn, child_table, child_fk, parent_table, parent_pk):
    cur = conn.cursor()
    q = f"""
    SELECT COUNT(*) FROM {child_table} c
    LEFT JOIN {parent_table} p ON c.{child_fk} = p.{parent_pk}
    WHERE c.{child_fk} IS NOT NULL AND p.{parent_pk} IS NULL
    """
    return cur.execute(q).fetchone()[0]

def checksum_table(conn, table, sample_limit=200):
    # cheap-ish hash of rows (sampled)
    cur = conn.cursor()
    rows = cur.execute(f"SELECT * FROM {table} LIMIT {sample_limit}").fetchall()
    h = hashlib.sha256()
    for r in rows:
        h.update(str(r).encode("utf-8"))
    return h.hexdigest()

def validate_enterprise(tgt_db: str, enable_checksum=True, sample_limit=200):
    conn = sqlite3.connect(tgt_db)
    cur = conn.cursor()

    tables = [t[0] for t in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]

    report = {"tables": {}, "fk_orphans": {}, "status": "PASS"}

    # Null + dup checks (generic, plus known keys if present)
    for t in tables:
        if t.startswith("sqlite_"): 
            continue
        report["tables"][t] = {
            "rows": cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0],
            "null_counts": table_null_counts(conn, t)
        }

    # Common dup checks
    if "customers" in report["tables"] and "customer_uuid" in report["tables"]["customers"]["null_counts"]:
        report["tables"]["customers"]["duplicates_customer_uuid"] = duplicate_count(conn, "customers", "customer_uuid")

    if "orders" in report["tables"] and "order_uuid" in report["tables"]["orders"]["null_counts"]:
        report["tables"]["orders"]["duplicates_order_uuid"] = duplicate_count(conn, "orders", "order_uuid")

    # FK checks if tables exist
    if {"orders","customers"}.issubset(set(report["tables"].keys())):
        report["fk_orphans"]["orders.customer_uuid -> customers.customer_uuid"] = fk_orphans(conn, "orders", "customer_uuid", "customers", "customer_uuid")
    if {"order_items","orders"}.issubset(set(report["tables"].keys())):
        report["fk_orphans"]["order_items.order_uuid -> orders.order_uuid"] = fk_orphans(conn, "order_items", "order_uuid", "orders", "order_uuid")
    if {"addresses","customers"}.issubset(set(report["tables"].keys())):
        report["fk_orphans"]["addresses.customer_uuid -> customers.customer_uuid"] = fk_orphans(conn, "addresses", "customer_uuid", "customers", "customer_uuid")

    # checksum snapshots
    if enable_checksum:
        report["checksums"] = {}
        for t in report["tables"].keys():
            report["checksums"][t] = checksum_table(conn, t, sample_limit=sample_limit)

    # status
    if any(v > 0 for v in report.get("fk_orphans", {}).values()):
        report["status"] = "FAIL"

    conn.close()
    return report
