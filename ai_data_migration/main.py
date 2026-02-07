import os, json, sqlite3
import pandas as pd
import re
from datetime import datetime, timezone
from visualize.mapping_viz import save_table_mapping, save_column_mapping
from explain.executive_summary import generate_executive_summary
from core.dataset_config import get_dataset_profile




from config import (
    CONFIDENCE_THRESHOLD, TOP_K_PER_SOURCE_COL,
    OUTPUTS_ROOT, DRY_RUN, DETERMINISTIC_UUIDS, UUID_NAMESPACE,
    USE_LOCAL_LLM, LOCAL_LLM_PROVIDER, LOCAL_LLM_MODEL,
    ENABLE_CHECKSUM_VALIDATION, CHECKSUM_SAMPLE_LIMIT,
    QUARANTINE_TABLE
)

from core.run_context import create_run_dir, write_run_metadata
from core.schema_discovery import discover_schema
from core.mapping_engine import suggest_mappings
from core.id_registry import IdRegistry
from core.quarantine import ensure_quarantine_table, quarantine_row
from core.enterprise_validation import validate_enterprise
from core.transform_registry import TRANSFORMS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DB = os.path.join(BASE_DIR, "db", "source.db")
TGT_DB = os.path.join(BASE_DIR, "db", "target.db")

# --- sample provider for mapping signals ---
def sample_provider_factory(db_path: str, limit=10):
    """
    FAST: loads each table once (LIMIT rows) and reuses values.
    """
    conn = sqlite3.connect(db_path)

    # Discover all table names once
    cur = conn.cursor()
    tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]

    # Cache: table -> DataFrame
    table_cache = {}
    for t in tables:
        try:
            df = pd.read_sql(f"SELECT * FROM {t} LIMIT {limit}", conn)
            table_cache[t] = df
        except Exception:
            table_cache[t] = None

    def sample_provider(table, col):
        df = table_cache.get(table)
        if df is None or col not in df.columns:
            return []
        vals = df[col].dropna().tolist()
        return vals[:limit]

    return conn, sample_provider

def write_json(path, payload):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

def main():
    out_dir = create_run_dir(BASE_DIR, OUTPUTS_ROOT)
    run_id = os.path.basename(out_dir)

    # Run metadata
    meta = {
        "run_id": run_id,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "config": {
            "threshold": CONFIDENCE_THRESHOLD,
            "top_k": TOP_K_PER_SOURCE_COL,
            "dry_run": DRY_RUN,
            "deterministic_uuids": DETERMINISTIC_UUIDS,
            "uuid_namespace": UUID_NAMESPACE,
            "use_llm": USE_LOCAL_LLM,
            "llm_model": LOCAL_LLM_MODEL if USE_LOCAL_LLM else None
        }
    }
    write_run_metadata(out_dir, meta)

    print(f"\n=== ENTERPRISE MIGRATION RUN: {run_id} ===")
    print(f"Source DB: {SRC_DB}")
    print(f"Target DB: {TGT_DB}")
    print(f"Output  : {out_dir}")
    print(f"Mode    : {'DRY RUN' if DRY_RUN else 'WRITE'}")
        # --- Dataset profile (config-driven) ---
    profile = get_dataset_profile()
    src_cfg = profile["source"]
    tgt_cfg = profile["target"]

    print(
        f"Dataset profile: "
        f"{src_cfg['customers_table']} / {src_cfg['orders_table']} / {src_cfg['items_table']}"
    )


    # Discover schemas
    src_schema = discover_schema(SRC_DB)
    tgt_schema = discover_schema(TGT_DB)

    # Mapping with richer signals
    src_conn, src_sample = sample_provider_factory(SRC_DB,limit=10)
    tgt_conn, tgt_sample = sample_provider_factory(TGT_DB,limit=10)

    def combined_sample_provider(table, col):
        # find which db has the table
        if table in src_schema:
            return src_sample(table, col)
        return tgt_sample(table, col)

    mappings, candidates, unmapped = suggest_mappings(
        src_schema, tgt_schema,
        sample_provider=combined_sample_provider,
        threshold=CONFIDENCE_THRESHOLD,
        top_k=TOP_K_PER_SOURCE_COL
    )

    # LLM explainability
    llm = None
    llm_choice, llm_reject = {}, {}
    if USE_LOCAL_LLM and LOCAL_LLM_PROVIDER == "ollama":
        from core.llm_reasoner import explain_choice, explain_rejection
        llm = (explain_choice, explain_rejection)

        for m in mappings[:3]:  # cap, or you'll be waiting forever
            key = f'{m["source_table"]}.{m["source_column"]} -> {m["target_table"]}.{m["target_column"]}'
            llm_choice[key] = explain_choice(
                LOCAL_LLM_MODEL,
                m["source_column"],
                m["target_column"],
                m.get("signals", {}),
                m.get("risk_flags", [])
        )

        for u in unmapped[:3]:
            llm_reject[u["source_column"]] = explain_rejection(
                LOCAL_LLM_MODEL, u["source_column"], u["best_guess"], u["best_score"], CONFIDENCE_THRESHOLD, u.get("risk_flags", [])
            )

    # Save mapping report
    mapping_report = {
        "run_id": run_id,
        "threshold": CONFIDENCE_THRESHOLD,
        "mappings": mappings,
        "unmapped": unmapped,
        "candidates": candidates,
        "llm_explanations": {
            "chosen": llm_choice,
            "rejected": llm_reject
        },
        "transformation_registry": [t.__dict__ for t in TRANSFORMS]
    }
    mapping_path = os.path.join(out_dir, "mapping_report.json")
    write_json(mapping_path, mapping_report)
    # --- Generate visualization images for dashboard ---
    table_map_path = os.path.join(out_dir, "table_map.png")
    col_map_path = os.path.join(out_dir, "mapping_graph.png")

    save_table_mapping(mappings, table_map_path)
    save_column_mapping(mappings, unmapped, col_map_path, max_edges=80)

    print(f"Table map image saved : {table_map_path}")
    print(f"Column map image saved: {col_map_path}")


    print("\n--- MAPPING SUMMARY ---")
    print(f"Mapped: {len(mappings)} | Unmapped: {len(unmapped)} | TopK saved: {TOP_K_PER_SOURCE_COL}")
    print(f"Mapping report: {mapping_path}")

    # ---- Enterprise migration with ID registry + quarantine ----
    idreg = IdRegistry(DETERMINISTIC_UUIDS, UUID_NAMESPACE)
    tgt = sqlite3.connect(TGT_DB)
    with tgt:
        ensure_quarantine_table(tgt, QUARANTINE_TABLE)

    # NOTE: This expects your enterprise dataset tables exist:
    # cust_master, orders_hdr, order_lines in source
    # customers, addresses, orders, order_items in target
    src = sqlite3.connect(SRC_DB)

    # Load source
    src_customers = src_cfg["customers_table"]
    src_orders = src_cfg["orders_table"]
    src_items = src_cfg["items_table"]

    cust = src.execute(f"SELECT * FROM {src_customers}").fetchall()
    cust_cols = [d[0] for d in src.execute(f"SELECT * FROM {src_customers} LIMIT 1").description]

    orders = src.execute(f"SELECT * FROM {src_orders}").fetchall()
    orders_cols = [d[0] for d in src.execute(f"SELECT * FROM {src_orders} LIMIT 1").description]

    lines = src.execute(f"SELECT * FROM {src_items}").fetchall()
    lines_cols = [d[0] for d in src.execute(f"SELECT * FROM {src_items} LIMIT 1").description]

    # Clear targets if not dry run
    if not DRY_RUN:
        with tgt:
            t_customers = tgt_cfg["customers_table"]
            t_addresses = tgt_cfg["addresses_table"]
            t_orders = tgt_cfg["orders_table"]
            t_items = tgt_cfg["items_table"]

            with tgt:
                tgt.execute(f"DELETE FROM {t_items}")
                tgt.execute(f"DELETE FROM {t_orders}")
                tgt.execute(f"DELETE FROM {t_addresses}")
                tgt.execute(f"DELETE FROM {t_customers}")



    def digits_only(x): return "".join(ch for ch in str(x) if ch.isdigit())
    def phone_e164(x):
        d = digits_only(x)
        if not d: return None
        if d.startswith("91") and len(d) >= 12: return "+" + d
        if len(d) == 10: return "+91" + d
        return "+" + d

    def parse_date(x):
        try:
            return pd.to_datetime(x, dayfirst=True, errors="raise").date().isoformat(), None
        except Exception as e:
            return None, str(e)

    def parse_dt(x):
        try:
            return pd.to_datetime(x, dayfirst=True, errors="raise").to_pydatetime().isoformat(sep=" "), None
        except Exception as e:
            return None, str(e)

    def parse_money(x):
        try:
            s = str(x).replace("INR","").replace("₹","").replace("$","").replace(",","").strip()
            return float(s), None
        except Exception as e:
            return None, str(e)

    def split_name(x):
        try:
            p = str(x).strip().split()
            if len(p) < 2: return None, None, "name missing last"
            return p[0], p[-1], None
        except Exception as e:
            return None, None, str(e)

    def parse_int(x):
        try:
            s = str(x).strip().lower()
            if s.isdigit(): return int(s), None
            if re.fullmatch(r"\d+(\.0+)?", s): return int(float(s)), None
            return None, f"not int: {x}"
        except Exception as e:
            return None, str(e)

    failed_csv = os.path.join(out_dir, "failed_records.csv")
    failed_rows = []

    inserted_customers = set()
    customers_written = 0

    # profile-driven column names (add these keys in dataset profile)
    c_pk   = src_cfg["customer_pk"]
    c_name = src_cfg.get("customer_name_col", "full_name")
    c_dob  = src_cfg.get("customer_dob_col", "dob_txt")
    c_email= src_cfg.get("customer_email_col", "email_addr")
    c_phone= src_cfg.get("customer_phone_col", "phone_raw")
    c_addr = src_cfg.get("customer_addr_col", "addr_line")
    c_city = src_cfg.get("customer_city_col", "city")
    c_state= src_cfg.get("customer_state_col", "state")
    c_zip  = src_cfg.get("customer_zip_col", "zip_txt")

    for r in cust:
        row = dict(zip(cust_cols, r))

        # customer id from profile
        try:
            cid = int(row[c_pk])
        except Exception:
            failed_rows.append({"table": src_customers, "key": None, "reason": f"invalid customer_pk: {row.get(c_pk)}"})
            if not DRY_RUN:
                with tgt:
                    quarantine_row(tgt, QUARANTINE_TABLE, run_id, src_customers, "invalid customer_pk", row)
            continue

        cuuid = idreg.customer_uuid(cid)

        fn, ln, ne = split_name(row.get(c_name))
        dob, de = parse_date(row.get(c_dob))
        email = row.get(c_email)

        if ne or de or (email is None) or ("@" not in str(email)):
            reason = "; ".join([x for x in [ne, de, "invalid email" if (email is None or "@" not in str(email)) else None] if x])
            failed_rows.append({"table": src_customers, "key": cid, "reason": reason})
            if not DRY_RUN:
                with tgt:
                    quarantine_row(tgt, QUARANTINE_TABLE, run_id, src_customers, reason, row)
            continue

        # insert
        if not DRY_RUN:
            with tgt:
                tgt.execute(
                    f"INSERT INTO {tgt_cfg['customers_table']}(customer_uuid, first_name, last_name, email, date_of_birth, phone_e164) "
                    f"VALUES(?,?,?,?,?,?)",
                    (cuuid, fn, ln, email, dob, phone_e164(row.get(c_phone)))
                )

                addr = row.get(c_addr)
                if addr:
                    tgt.execute(
                        f"INSERT INTO {tgt_cfg['addresses_table']}(customer_uuid, line1, city, state, postal_code) "
                        f"VALUES(?,?,?,?,?)",
                        (cuuid, addr, row.get(c_city), row.get(c_state), row.get(c_zip))
                    )

        inserted_customers.add(cid)
        customers_written += 1

    o_pk = src_cfg["order_pk"]
    o_fk_customer = src_cfg["order_fk_to_customer"]
    i_fk_order = src_cfg["item_fk_to_order"]

    o_ts = src_cfg.get("order_ts_col", "order_ts")
    o_total = src_cfg.get("order_total_col", "total_amt_txt")
    o_status = src_cfg.get("order_status_col", "status_txt")

    i_sku = src_cfg.get("item_sku_col", "sku_code")
    i_qty = src_cfg.get("item_qty_col", "qty_txt")
    i_price = src_cfg.get("item_price_col", "unit_price_txt")


    # Index lines by order_id
    lines_by_order = {}
    for r in lines:
        lr = dict(zip(lines_cols, r))
        oid = int(lr[i_fk_order])
        lines_by_order.setdefault(oid, []).append(lr)

    orders_written = 0
    items_written = 0
    for r in orders:
        row = dict(zip(orders_cols, r))
        oid = int(row[o_pk])
        cust_id = row.get(o_fk_customer)

        odt, oe = parse_dt(row.get(o_ts))
        total, te = parse_money(row.get(o_total))
        status = str(row.get(o_status) or "").strip().lower()

        try:
            cust_id_int = int(cust_id)
        except Exception:
            cust_id_int = None

# ✅ Only allow orders if customer was actually inserted
        if cust_id_int is None or cust_id_int not in inserted_customers:
            failed_rows.append({"table":"orders_hdr", "key":oid, "reason":"customer not migrated (customer quarantined or missing)"})
            if not DRY_RUN:
                with tgt:
                    quarantine_row(tgt, QUARANTINE_TABLE, run_id, "orders_hdr", "customer not migrated (customer quarantined or missing)", row)

    # also quarantine all its line items so you don't get dangling business data
            for lr in lines_by_order.get(oid, []):
                failed_rows.append({"table":"order_lines", "key":f"{oid}", "reason":"parent order quarantined (customer missing)"})
                if not DRY_RUN:
                    with tgt:
                        quarantine_row(tgt, QUARANTINE_TABLE, run_id, "order_lines", "parent order quarantined (customer missing)", lr)

            continue

# now safe to map uuid
        cuuid = idreg.customer_uuid(cust_id_int)
        ouuid = idreg.order_uuid(oid)
        odt, oe = parse_dt(row.get(o_ts))
        total, te = parse_money(row.get(o_total))
        status = str(row.get(o_status) or "").strip().lower()

        if oe or te:
            reason = "; ".join([x for x in [oe, te] if x])
            failed_rows.append({"table":"orders_hdr", "key":oid, "reason":reason})
            if not DRY_RUN:
                with tgt:
                    quarantine_row(tgt, QUARANTINE_TABLE, run_id, "orders_hdr", reason, row)
            continue

        if not DRY_RUN:
            with tgt:
                tgt.execute("INSERT INTO orders(order_uuid, customer_uuid, order_datetime, total_amount, status) VALUES(?,?,?,?,?)",
                            (ouuid, cuuid, odt, total, status))
        orders_written += 1

        # items
        for lr in lines_by_order.get(oid, []):
            qty, qe = parse_int(lr.get(i_qty))
            price, pe = parse_money(lr.get(i_price))

            (lr.get(i_sku), qty, price)

            if qe or pe:
                reason = "; ".join([x for x in [qe, pe] if x])
                failed_rows.append({"table":"order_lines", "key":f"{oid}", "reason":reason})
                if not DRY_RUN:
                    with tgt:
                        quarantine_row(tgt, QUARANTINE_TABLE, run_id, "order_lines", reason, lr)
                continue
            if not DRY_RUN:
                with tgt:
                    tgt.execute("INSERT INTO order_items(order_uuid, sku, quantity, unit_price) VALUES(?,?,?,?)",
                                (ouuid, lr.get("sku_code"), qty, price))
            items_written += 1

    # Save failures + id maps
    import pandas as pd
    pd.DataFrame(failed_rows).to_csv(failed_csv, index=False)

    id_maps_path = os.path.join(out_dir, "id_maps.json")
    write_json(id_maps_path, idreg.to_dict())

    print("\n--- MIGRATION COUNTS ---")
    print(f"Customers written: {customers_written}")
    print(f"Orders written   : {orders_written}")
    print(f"Items written    : {items_written}")
    print(f"Failures logged  : {len(failed_rows)}")
    print(f"Quarantine table : {QUARANTINE_TABLE} (in target DB)")
    print(f"Failures CSV     : {failed_csv}")
    print(f"ID maps          : {id_maps_path}")

    # Validation
    val = validate_enterprise(TGT_DB, enable_checksum=ENABLE_CHECKSUM_VALIDATION, sample_limit=CHECKSUM_SAMPLE_LIMIT)
    val_path = os.path.join(out_dir, "validation_report.json")
    write_json(val_path, val)

    print("\n--- VALIDATION SUMMARY ---")
    print(f"Status: {val['status']}")
    print(f"FK orphans: {val.get('fk_orphans', {})}")
    print(f"Validation report: {val_path}")

    # --- Executive summary (plain English) ---
    summary_path = os.path.join(out_dir, "executive_summary.txt")

    fk = val.get("fk_orphans", {})
    fk_lines = []
    for k, v in fk.items():
        fk_lines.append(f"  - {k}: {v}")

    summary = []
    summary.append(f"Migration Run: {run_id}")
    summary.append("")
    summary.append("What happened:")
    summary.append(f"- Customers written: {customers_written}")
    summary.append(f"- Orders written   : {orders_written}")
    summary.append(f"- Items written    : {items_written}")
    summary.append(f"- Failed/quarantined rows: {len(failed_rows)}")
    summary.append("")
    summary.append("Validation:")
    summary.append(f"- Status: {val.get('status','UNKNOWN')}")
    if fk_lines:
        summary.append("- Referential Integrity (FK orphans):")
        summary.extend(fk_lines)
    else:
        summary.append("- Referential Integrity: OK (no FK orphans)")
    summary.append("")
    summary.append("Where to review:")
    summary.append(f"- Mapping report: {mapping_path}")
    summary.append(f"- Validation report: {val_path}")
    summary.append(f"- Failed records CSV: {failed_csv  }")
    summary.append("")
    summary.append("Recommended next steps:")
    summary.append("- Review failed_records.csv and quarantine table for bad/invalid rows")
    summary.append("- Adjust transformation rules for frequent failure reasons")
    summary.append("- Re-run migration with the same run config to reproduce")

    with open(summary_path, "w", encoding="utf-8") as f:
        f.write("\n".join(summary))

    print(f"Executive summary saved: {summary_path}")


    # Close
    src.close()
    tgt.close()
    src_conn.close()
    tgt_conn.close()

    print(f"\n✅ Run complete: {run_id}" if val["status"] == "PASS" else f"\n⚠️ Run complete: {run_id} (needs attention)")

if __name__ == "__main__":
    main()
   

