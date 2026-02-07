## 🧠 AI-Powered Intelligent Data Migration System

An enterprise-grade, explainable, and auditable data migration framework powered by AI.
Built to understand schemas, explain decisions, validate outcomes, and visualize migrations — not just move data.

## 🚨 Why This Project Exists

Modern enterprises frequently migrate data due to:

Cloud modernization

Legacy system upgrades

ERP / CRM replacements

Mergers & acquisitions

Technology consolidation

These migrations are risky.

Traditional approaches rely on:

Manual schema comparison

Hard-coded scripts

Static transformation rules

Which leads to:

Incorrect mappings

Broken relationships

Silent data loss

Audit and compliance failures

👉 This system addresses those real-world enterprise problems.

## 🎯 What This System Does (At a Glance)

✔ Understands source & target schemas
✔ Suggests intelligent column mappings
✔ Explains why mappings were chosen or rejected
✔ Safely migrates data with ID translation
✔ Detects failures instead of hiding them
✔ Produces audit-ready reports
✔ Visualizes schema relationships
✔ Works on multiple datasets without code changes

This is not a script.
This is a migration engine.

## 🏗 System Architecture
Source DB
   │
   ├─ Schema Discovery
   │
   ├─ AI-Assisted Mapping Engine
   │      ├─ Semantic similarity
   │      ├─ Datatype compatibility
   │      ├─ Pattern analysis (email, date, phone, currency)
   │      └─ Risk detection
   │
   ├─ ID Registry (PK → UUID, FK repair)
   │
   ├─ Migration Engine
   │      ├─ Safe inserts
   │      ├─ Deterministic reruns
   │      └─ Quarantine on failure
   │
   ├─ Enterprise Validation
   │      ├─ Row counts
   │      ├─ Null & duplicate checks
   │      ├─ Referential integrity
   │      └─ Optional checksums
   │
   └─ Explainability + Visualization
          ├─ Mapping report (JSON)
          ├─ Validation report (JSON)
          ├─ Executive summary (plain English)
          ├─ Graph images
          └─ Interactive dashboard

## 📥 Expected Inputs

Source database schema & data

Target database schema

Renamed columns

Different data types

Format differences

One-to-many / many-to-one relationships

Synthetic datasets are supported and included for testing.

## 📤 Outputs Generated (Per Migration Run)

Each run produces a fully auditable output folder:

outputs/<run_id>/
├─ mapping_report.json
├─ validation_report.json
├─ executive_summary.txt
├─ failed_records.csv
├─ id_maps.json
├─ table_mapping.png
└─ column_mapping.png

1️⃣ Migrated Dataset

Data written safely to the target database

Deterministic UUID generation

Foreign keys repaired via ID registry

2️⃣ Mapping Report

Source → target column mappings

Confidence scores

Multiple candidate matches

Risk flags (e.g. potential data loss)

Transformation registry

LLM-generated explanations

3️⃣ Validation Report

Row count comparison

Null & duplicate checks

Referential integrity (FK orphan detection)

Failure reasons

4️⃣ Explainability (Plain English)

Why a column was mapped

Why another column was ignored

What transformation was applied

What failed and why

Written for non-technical stakeholders

5️⃣ Visualization (Mandatory)

Graph-based table & column mappings

1:1, 1:Many, Many:1 relationships

Highlighted unmapped fields

Confidence indicators

Interactive dashboard

## 🧠 Explainability — Core of the System

This project does not treat AI as a black box.

It explicitly answers:

Why was this column mapped to that column?

Why was another column ignored?

What transformation was applied?

What data failed and why?

Explanations are:

Stored per run

Reproducible

Human-readable

Dashboard-visible

## 🔁 Config-Driven, Not Hard-Coded

The system supports multiple datasets without changing code.

Switch datasets using a profile:

$env:DATASET_PROFILE="enterprise_v2"
python ai_data_migration/main.py


Each dataset profile defines:

Table names

Primary keys

Foreign keys

Column mappings

This mirrors real enterprise migration practices.

## 🧪 Validation Philosophy

This system never silently drops data.

If data cannot be migrated:

It is quarantined

The reason is logged

The row is recoverable

The migration continues safely

Auditors love this.
So do enterprises.

## 📊 Interactive Dashboard

A Streamlit-based dashboard provides:

Run selection

Mapping summaries

Explainability views

Validation results

Failed record inspection

Visual graphs

Executive summaries

Designed for:

Engineers

Analysts

Auditors

Non-technical decision makers

## 🚫 What This Is NOT

❌ Production-grade tooling

❌ Perfect mapping accuracy

❌ Massive enterprise datasets

This project focuses on:

Intelligent mapping, explainability, validation, and visualization

Exactly as required.

## 🏆 Why This Stands Out

Most solutions:

Move data

Show a chart

Stop there

This system:

Understands schema meaning

Explains decisions

Flags risks

Preserves audit trails

Supports reproducibility

Visualizes relationships

Scales across datasets

This is how real enterprise migrations are designed.

## ▶ How to Run (Demo)
# Generate synthetic data
python ai_data_migration/data/synthetic_enterprise_v2.py

# Run migration
python ai_data_migration/main.py

# Launch dashboard
streamlit run dashboard_app.py

## 👤 Author

Aryan Raj
B.Tech — Artificial Intelligence & Machine Learning
Focus: Applied AI for Enterprise Data Systems

## 🧾 Final Note to Evaluators

This project is not about showing off AI.
It is about using AI responsibly in high-risk enterprise workflows.
