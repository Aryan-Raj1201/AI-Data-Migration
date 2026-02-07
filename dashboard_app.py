import os
import json
from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.express as px
import base64
from pathlib import Path

def img_to_base64(path: str) -> str:
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


# --------------------------
# Styling (Blue + Yellow)
# --------------------------
st.set_page_config(page_title="AI Data Migration Dashboard", layout="wide")

# ---- Background image (optional) ----
bg_path = os.path.join(os.path.dirname(__file__), "assets", "bg.jpg")

if not os.path.exists(bg_path):
    st.warning("Background image not found. Using gradient only.")
    bg_base64 = None
else:
    bg_base64 = img_to_base64(bg_path)


bg_css = ""
if bg_base64:
    bg_css = f"""
    .stApp {{
        background-image:
            radial-gradient(circle at 15% 20%, rgba(0, 255, 200, 0.12) 0%, rgba(0,0,0,0) 45%),
            radial-gradient(circle at 85% 30%, rgba(255, 180, 0, 0.10) 0%, rgba(0,0,0,0) 45%),
            linear-gradient(180deg, rgba(0,0,0,0.45) 0%, rgba(0,0,0,0.60) 55%, rgba(0,0,0,0.75) 100%),
            url("data:image/jpg;base64,{bg_base64}");
        background-size: cover;
        background-attachment: fixed;
        background-position: center;
        filter: brightness(1.15) contrast(1.05) saturate(1.10);
    }}
    """
else:
    bg_css = """
    .stApp {
        background:
            radial-gradient(circle at 15% 20%, rgba(0, 255, 200, 0.14) 0%, rgba(0,0,0,0) 45%),
            radial-gradient(circle at 85% 30%, rgba(255, 180, 0, 0.12) 0%, rgba(0,0,0,0) 45%),
            linear-gradient(180deg, #05060a 0%, #070b16 55%, #02030a 100%);
    }
    """

st.markdown(
    """
    <style>
    .stApp {
        background:
            radial-gradient(circle at 12% 20%, rgba(0, 180, 255, 0.12), transparent 45%),
            radial-gradient(circle at 88% 18%, rgba(255, 200, 80, 0.10), transparent 40%),
            linear-gradient(180deg, #0b1220 0%, #0f172a 60%, #020617 100%);
        background-attachment: fixed;
        color: #e5e7eb;
    }

    /* Cards */
    .card {
        background: rgba(255, 255, 255, 0.05);
        border-radius: 14px;
        padding: 1rem;
        border: 1px solid rgba(255,255,255,0.08);
        box-shadow: 0 10px 30px rgba(0,0,0,0.35);
        backdrop-filter: blur(10px);
    }

    /* Metrics */
    [data-testid="stMetric"] {
        background: rgba(255,255,255,0.06);
        padding: 1rem;
        border-radius: 14px;
        border: 1px solid rgba(255,255,255,0.08);
        box-shadow: 0 8px 24px rgba(0,0,0,0.3);
    }

    /* Headings */
    h1, h2, h3 {
        color: #f9fafb;
    }

    /* Tables */
    .stDataFrame {
        background: rgba(255,255,255,0.04);
        border-radius: 12px;
        box-shadow: 0 6px 18px rgba(0,0,0,0.3);
    }
    </style>
    """,
    unsafe_allow_html=True
)


# --------------------------
# Helpers
# --------------------------
from pathlib import Path

def find_outputs_dir() -> Path:
    """
    Robust: find the nearest ai_data_migration/outputs OR outputs folder.
    Works whether dashboard_app.py is in project root or inside ai_data_migration/.
    """
    here = Path(__file__).resolve()

    # walk upwards a few levels looking for outputs
    for parent in [here.parent] + list(here.parents):
        # case 1: dashboard in root -> ai_data_migration/outputs
        p1 = parent / "ai_data_migration" / "outputs"
        if p1.exists():
            return p1

        # case 2: dashboard inside ai_data_migration -> outputs
        p2 = parent / "outputs"
        if p2.exists() and parent.name == "ai_data_migration":
            return p2

    # fallback (keeps your error message meaningful)
    return here.parent / "ai_data_migration" / "outputs"



def list_runs(outputs_dir: Path):
    if not outputs_dir.exists():
        return []
    runs = [p for p in outputs_dir.iterdir() if p.is_dir()]
    # sort by name (your run ids are timestamp-based)
    runs.sort(key=lambda p: p.name, reverse=True)
    return runs

def safe_read_json(path: Path):
    if not path.exists():
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None

def safe_read_csv(path: Path):
    if not path.exists():
        return None
    try:
        return pd.read_csv(path)
    except Exception:
        return None

def status_badge(status: str):
    if status == "PASS":
        st.success("✅ PASS")
    elif status == "FAIL":
        st.error("❌ FAIL")
    else:
        st.warning(f"⚠️ {status}")

# --------------------------
# App
# --------------------------
st.markdown('<h1><span class="accent">AI-Powered</span> Data Migration Dashboard</h1>', unsafe_allow_html=True)

outputs_dir = find_outputs_dir()
runs = list_runs(outputs_dir)

if not runs:
    st.markdown(
        f"""
        <div class="card">
        Couldn't find any runs in <code>{outputs_dir}</code>.<br><br>
        Run your pipeline first:
        <pre>python .\\ai_data_migration\\main.py</pre>
        </div>
        """,
        unsafe_allow_html=True
    )
    st.stop()

with st.sidebar:
    st.markdown("### Run Selection")
    run_names = [r.name for r in runs]
    selected_run = st.selectbox("Choose a run", run_names, index=0)
    run_path = outputs_dir / selected_run

    st.markdown("---")
    st.markdown("### Files detected")
    st.write(run_path)

# Expected artifacts
mapping_path = run_path / "mapping_report.json"
validation_path = run_path / "validation_report.json"
failed_path = run_path / "failed_records.csv"
idmaps_path = run_path / "id_maps.json"
table_map_img = run_path / "table_map.png"
col_map_img = run_path / "mapping_graph.png"
run_meta_path = run_path / "run_metadata.json"

mapping = safe_read_json(mapping_path) or {}
validation = safe_read_json(validation_path) or {}
run_meta = safe_read_json(run_meta_path) or {}
failed_df = safe_read_csv(failed_path)
idmaps = safe_read_json(idmaps_path) or {}

# --------------------------
# Top summary row
# --------------------------
c1, c2, c3, c4 = st.columns(4)

status = validation.get("status", "UNKNOWN")
with c1:
    st.metric("Run ID", selected_run)
with c2:
    st.metric("Status", status)
with c3:
    st.metric("Mapped Fields", len(mapping.get("mappings", [])))
with c4:
    st.metric("Unmapped Fields", len(mapping.get("unmapped", [])))

st.markdown("---")

# --------------------------
# Tabs
# --------------------------
tab1, tab2, tab3, tab4 = st.tabs(["Overview", "Mappings", "Validation", "Failures & Quarantine"])

# --------------------------
# Overview
# --------------------------
with tab1:
    left, right = st.columns([1.2, 1])
    st.subheader("📘 Executive Summary")

    summary_path = run_path / "executive_summary.txt"
    if summary_path.exists():
        with open(summary_path, "r", encoding="utf-8") as f:
            st.markdown(
                f"<div class='card'><pre>{f.read()}</pre></div>",
                unsafe_allow_html=True
            )
    else:
        st.info("Executive summary not found for this run.")

    with left:
        st.markdown("### Run Metadata")
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.json(run_meta if run_meta else {"info": "run_metadata.json not found"})
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("### ID Maps (counts)")
        cust_map_count = len(idmaps.get("customers", {}))
        order_map_count = len(idmaps.get("orders", {}))
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.write(f"Customers mapped (cust_id → uuid): **{cust_map_count}**")
        st.write(f"Orders mapped (order_id → uuid): **{order_map_count}**")
        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        st.markdown("### Mapping Visuals")
        if table_map_img.exists():
            st.image(str(table_map_img), caption="Table Mapping", use_container_width=True)
        else:
            st.info("table_map.png not found (generate it in pipeline).")

        if col_map_img.exists():
            st.image(str(col_map_img), caption="Column Mapping Graph", use_container_width=True)
        else:
            st.info("mapping_graph.png not found (generate it in pipeline).")

# --------------------------
# Mappings tab
# --------------------------
with tab2:
    st.markdown("### Mapping Summary")
    mapped = mapping.get("mappings", [])
    unmapped = mapping.get("unmapped", [])
    candidates = mapping.get("candidates", [])

    mc1, mc2 = st.columns(2)
    with mc1:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.write(f"**Mapped:** {len(mapped)}")
        st.write(f"**Unmapped:** {len(unmapped)}")
        st.markdown("</div>", unsafe_allow_html=True)

    # Risk flags overview
    risk_rows = []
    for m in mapped:
        for rf in m.get("risk_flags", []) or []:
            risk_rows.append({
                "source": f"{m.get('source_table')}.{m.get('source_column')}",
                "target": f"{m.get('target_table')}.{m.get('target_column')}",
                "risk": rf,
                "confidence": m.get("confidence", None)
            })
    risk_df = pd.DataFrame(risk_rows) if risk_rows else pd.DataFrame(columns=["source","target","risk","confidence"])

    with mc2:
        st.markdown("### Risk Flags")
        st.dataframe(risk_df, use_container_width=True, height=220)

    st.markdown("### Mapped Fields Table")
    mapped_df = pd.DataFrame(mapped) if mapped else pd.DataFrame()
    st.dataframe(mapped_df, use_container_width=True, height=320)

    st.markdown("### Unmapped Fields Table")
    unmapped_df = pd.DataFrame(unmapped) if unmapped else pd.DataFrame()
    st.dataframe(unmapped_df, use_container_width=True, height=260)

    # Plot: mapped vs unmapped
    st.markdown("### Quick Chart")
    chart_df = pd.DataFrame([{"type": "mapped", "count": len(mapped)},
                             {"type": "unmapped", "count": len(unmapped)}])
    fig = px.bar(chart_df, x="type", y="count", title="Mapped vs Unmapped")
    st.plotly_chart(fig, use_container_width=True)

# --------------------------
# Validation tab
# --------------------------
with tab3:
    st.markdown("### Validation Status")
    status_badge(status)

    fk_orphans = validation.get("fk_orphans", {})
    tables = validation.get("tables", {})
    checksums = validation.get("checksums", {})

    c1, c2 = st.columns([1, 1])

    with c1:
        st.markdown("### FK Orphans")
        if fk_orphans:
            fk_df = pd.DataFrame([{"constraint": k, "orphans": v} for k, v in fk_orphans.items()])
            st.dataframe(fk_df, use_container_width=True, height=220)

            fig = px.bar(fk_df, x="constraint", y="orphans", title="FK Orphans by Constraint")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No fk_orphans section found in validation_report.json")

    with c2:
        st.markdown("### Table Row Counts")
        rows = []
        for t, info in tables.items():
            rows.append({"table": t, "rows": info.get("rows", 0)})
        rows_df = pd.DataFrame(rows)
        st.dataframe(rows_df, use_container_width=True, height=220)

        if not rows_df.empty:
            fig = px.bar(rows_df, x="table", y="rows", title="Row Counts per Table")
            st.plotly_chart(fig, use_container_width=True)

    st.markdown("### Null Counts (per table)")
    # Show one table selector
    table_list = sorted(list(tables.keys()))
    if table_list:
        selected_table = st.selectbox("Select a table", table_list)
        nulls = tables[selected_table].get("null_counts", {})
        null_df = pd.DataFrame([{"column": k, "nulls": v} for k, v in nulls.items()])
        st.dataframe(null_df, use_container_width=True, height=280)

        if not null_df.empty:
            fig = px.bar(null_df, x="column", y="nulls", title=f"Null Counts: {selected_table}")
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No table details found.")

    st.markdown("### Checksums Snapshot")
    if checksums:
        cs_df = pd.DataFrame([{"table": k, "checksum": v} for k, v in checksums.items()])
        st.dataframe(cs_df, use_container_width=True, height=220)
    else:
        st.info("Checksums not found (or disabled).")

# --------------------------
# Failures tab
# --------------------------
with tab4:
    st.markdown("### Failed Records CSV")
    if failed_df is None or failed_df.empty:
        st.info("failed_records.csv not found or empty.")
    else:
        st.dataframe(failed_df, use_container_width=True, height=350)

        st.markdown("### Failures by Table")
        if "table" in failed_df.columns:
            ft = failed_df.groupby("table").size().reset_index(name="count")
            fig = px.pie(ft, names="table", values="count", title="Failures Distribution")
            st.plotly_chart(fig, use_container_width=True)

        st.markdown("### Failures by Reason (top 10)")
        if "reason" in failed_df.columns:
            fr = failed_df.groupby("reason").size().sort_values(ascending=False).head(10).reset_index(name="count")
            fig = px.bar(fr, x="reason", y="count", title="Top Failure Reasons")
            st.plotly_chart(fig, use_container_width=True)

st.markdown("---")
st.caption("If this looks too clean, don't worry. Real enterprise dashboards are usually worse.")
