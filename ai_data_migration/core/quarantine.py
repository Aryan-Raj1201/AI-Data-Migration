import sqlite3
import json
from datetime import datetime

def ensure_quarantine_table(conn: sqlite3.Connection, table_name: str):
    conn.execute(f"""
    CREATE TABLE IF NOT EXISTS {table_name}(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        run_id TEXT,
        source_table TEXT,
        reason TEXT,
        row_json TEXT,
        created_at TEXT
    )
    """)

def quarantine_row(conn, table_name: str, run_id: str, source_table: str, reason: str, row_dict: dict):
    conn.execute(
        f"INSERT INTO {table_name}(run_id, source_table, reason, row_json, created_at) VALUES(?,?,?,?,?)",
        (run_id, source_table, reason, json.dumps(row_dict, ensure_ascii=False), datetime.utcnow().isoformat()+"Z")
    )
