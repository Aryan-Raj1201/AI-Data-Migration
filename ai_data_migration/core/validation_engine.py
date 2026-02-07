import sqlite3
import json
from datetime import datetime

def validate(src_db, tgt_db, out_json_path=None):
    src = sqlite3.connect(src_db)
    tgt = sqlite3.connect(tgt_db)

    src_count = src.execute("SELECT COUNT(*) FROM customer_master").fetchone()[0]
    tgt_count = tgt.execute("SELECT COUNT(*) FROM customers").fetchone()[0]

    result = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "source_rows": src_count,
        "target_rows": tgt_count,
        "status": "PASS" if src_count == tgt_count else "FAIL"
    }

    if out_json_path:
        with open(out_json_path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)

    src.close()
    tgt.close()
    return result
