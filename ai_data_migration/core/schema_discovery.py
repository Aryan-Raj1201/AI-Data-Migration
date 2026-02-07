import sqlite3

def discover_schema(db_path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [t[0] for t in cur.fetchall()]

    schema = {}

    for table in tables:
        cur.execute(f"PRAGMA table_info({table})")
        cols = cur.fetchall()

        schema[table] = []
        for col in cols:
            schema[table].append({
                "name": col[1],
                "type": col[2]
            })

    conn.close()
    return schema
