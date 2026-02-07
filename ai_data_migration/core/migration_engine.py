import sqlite3
import pandas as pd

def migrate_data(mappings, src_db, tgt_db, failed_csv_path=None):
    """
    Demonstration migration for customer_master -> customers.
    Logs failed rows with reasons into CSV (if failed_csv_path provided).
    """

    src = sqlite3.connect(src_db)
    tgt = sqlite3.connect(tgt_db)

    src_df = pd.read_sql("SELECT * FROM customer_master", src)

    failed = []

    # Transformations with error capture
    def safe_split_name(full):
        try:
            parts = str(full).strip().split()
            if len(parts) < 2:
                raise ValueError("full_name does not contain both first and last name")
            return parts[0], parts[-1]
        except Exception as e:
            return None, None, str(e)

    first_names, last_names = [], []
    for idx, val in enumerate(src_df["full_name"]):
        fn, ln, *err = safe_split_name(val)
        if err:
            failed.append({"row_index": idx, "column": "full_name", "value": val, "reason": err[0]})
        first_names.append(fn)
        last_names.append(ln)

    src_df["first_name"] = first_names
    src_df["last_name"] = last_names

    # DOB parse
    def safe_date(x):
        try:
            return pd.to_datetime(x, dayfirst=True, errors="raise").date()
        except Exception as e:
            return None, str(e)

    dob_vals = []
    for idx, x in enumerate(src_df["cust_dob"]):
        v = safe_date(x)
        if isinstance(v, tuple):
            dob_vals.append(None)
            failed.append({"row_index": idx, "column": "cust_dob", "value": x, "reason": v[1]})
        else:
            dob_vals.append(v)
    src_df["date_of_birth"] = dob_vals

    # Phone normalize
    src_df["mobile_number"] = src_df["phone_no"].astype(str).str.replace(r"\D", "", regex=True)

    # Prepare final DF
    final_df = pd.DataFrame({
        "customer_id": src_df["cust_id"],
        "first_name": src_df["first_name"],
        "last_name": src_df["last_name"],
        "email": src_df["cust_email"],
        "date_of_birth": src_df["date_of_birth"],
        "mobile_number": src_df["mobile_number"]
    })

    # Row-level validation before insert
    good_rows = []
    for idx, row in final_df.iterrows():
        if pd.isna(row["customer_id"]):
            failed.append({"row_index": idx, "column": "customer_id", "value": None, "reason": "Missing PK"})
            continue
        if pd.isna(row["email"]) or "@" not in str(row["email"]):
            failed.append({"row_index": idx, "column": "email", "value": row["email"], "reason": "Invalid email"})
            continue
        if pd.isna(row["first_name"]) or pd.isna(row["last_name"]):
            failed.append({"row_index": idx, "column": "full_name", "value": None, "reason": "Name split failed"})
            continue
        good_rows.append(row)

    good_df = pd.DataFrame(good_rows)

    # Insert using transaction
    try:
        with tgt:
            good_df.to_sql("customers", tgt, if_exists="append", index=False)
    except Exception as e:
        # If insert fails, log all as failed with DB error
        for idx, row in good_df.iterrows():
            failed.append({"row_index": int(idx), "column": "DB_INSERT", "value": "", "reason": str(e)})
        good_df = good_df.iloc[0:0]

    # Write failed logs
    if failed_csv_path:
        pd.DataFrame(failed).to_csv(failed_csv_path, index=False)

    src.close()
    tgt.close()

    return len(good_df), len(failed)
def clear_target_table(tgt_db, table_name="customers"):
    import sqlite3
    conn = sqlite3.connect(tgt_db)
    with conn:
        conn.execute(f"DELETE FROM {table_name}")
    conn.close()
