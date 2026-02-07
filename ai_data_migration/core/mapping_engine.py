import re
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

model = SentenceTransformer("all-MiniLM-L6-v2")

EMAIL_RE = re.compile(r".+@.+\..+")
DATE_HINT_RE = re.compile(r"(\d{2}/\d{2}/\d{4})|(\d{4}-\d{2}-\d{2})")
MONEY_HINT_RE = re.compile(r"(₹|\$|INR|\d{1,3}(,\d{3})+(\.\d+)?)")
PHONE_HINT_RE = re.compile(r"(\+?\d[\d\-\s\(\)]{8,})")
_EMB_CACHE = {}

def _get_emb(texts):
    key = tuple(texts)
    if key not in _EMB_CACHE:
        _EMB_CACHE[key] = model.encode(texts, batch_size=64, show_progress_bar=False)
    return _EMB_CACHE[key]


def infer_pattern(samples):
    s = " ".join([str(x) for x in samples if x is not None][:30])
    if EMAIL_RE.search(s): return "email"
    if DATE_HINT_RE.search(s): return "date"
    if MONEY_HINT_RE.search(s): return "money"
    if PHONE_HINT_RE.search(s): return "phone"
    return "unknown"

def type_compat(src_type: str, tgt_type: str) -> float:
    st, tt = (src_type or "").upper(), (tgt_type or "").upper()
    if st == tt: return 1.0
    # weak compat buckets
    if "INT" in st and ("INT" in tt or "REAL" in tt): return 0.8
    if "CHAR" in st or "TEXT" in st:
        if "TEXT" in tt or "CHAR" in tt: return 0.9
        if "DATE" in tt: return 0.6
        if "REAL" in tt or "NUM" in tt: return 0.6
    return 0.3

def pk_hint(col_name: str) -> bool:
    n = col_name.lower()
    return n.endswith("_id") or n in {"id", "pk", "customer_id", "order_id"}

def risk_flags(src_col, tgt_col, src_pat, tgt_pat, src_type, tgt_type):
    flags = []
    # Possible data loss
    if "full_name" in src_col.lower() and tgt_col.lower() in {"last_name", "first_name"}:
        flags.append("Possible data loss: full_name mapped to partial name field")
    # Pattern mismatch
    if src_pat != "unknown" and tgt_pat != "unknown" and src_pat != tgt_pat:
        flags.append(f"Pattern mismatch: {src_pat} -> {tgt_pat}")
    # Type mismatch
    tc = type_compat(src_type, tgt_type)
    if tc < 0.6:
        flags.append(f"Type mismatch risk: {src_type} -> {tgt_type}")
    return flags

def suggest_mappings(source_schema, target_schema, sample_provider, threshold=0.6, top_k=3):
    """
    sample_provider(table, col) -> list of sample values
    Returns: mappings, candidates, unmapped
    """
    mappings, candidates, unmapped = [], [], []

    for s_table, s_cols in source_schema.items():
        for t_table, t_cols in target_schema.items():

            s_names = [c["name"] for c in s_cols]
            t_names = [c["name"] for c in t_cols]

            s_emb = _get_emb(s_names)
            t_emb = _get_emb(t_names)

            sim = cosine_similarity(s_emb, t_emb)

            t_types = {c["name"]: c.get("type") for c in t_cols}
            s_types = {c["name"]: c.get("type") for c in s_cols}

            for i, s_col in enumerate(s_names):
                row = sim[i]
                ranked = row.argsort()[::-1]

                s_samples = sample_provider(s_table, s_col)
                s_pat = infer_pattern(s_samples)
                s_type = s_types.get(s_col, "")

                top = []
                for idx in ranked[:top_k]:
                    t_col = t_names[idx]
                    t_samples = sample_provider(t_table, t_col)
                    t_pat = infer_pattern(t_samples)
                    t_type = t_types.get(t_col, "")

                    # Combined score: embeddings + type compat + pattern match + PK hint
                    base = float(row[idx])
                    tc = type_compat(s_type, t_type)
                    pm = 1.0 if (s_pat != "unknown" and s_pat == t_pat) else 0.75
                    pkb = 1.05 if (pk_hint(s_col) and pk_hint(t_col)) else 1.0

                    combined = base * (0.65 + 0.20*tc + 0.15*pm) * pkb
                    combined = min(combined, 1.0)

                    flags = risk_flags(s_col, t_col, s_pat, t_pat, s_type, t_type)

                    top.append({
                        "target_table": t_table,
                        "target_column": t_col,
                        "embedding_score": round(base, 2),
                        "combined_score": round(combined, 2),
                        "src_pattern": s_pat,
                        "tgt_pattern": t_pat,
                        "src_type": s_type,
                        "tgt_type": t_type,
                        "risk_flags": flags
                    })

                candidates.append({
                    "source_table": s_table,
                    "source_column": s_col,
                    "top_candidates": top
                })

                best = top[0]
                if best["combined_score"] >= threshold:
                    mappings.append({
                        "source_table": s_table,
                        "source_column": s_col,
                        "target_table": best["target_table"],
                        "target_column": best["target_column"],
                        "confidence": best["combined_score"],
                        "reason": "Combined: semantics + datatype + pattern + key hints",
                        "risk_flags": best["risk_flags"],
                        "signals": {
                            "embedding": best["embedding_score"],
                            "pattern": f"{best['src_pattern']}->{best['tgt_pattern']}",
                            "type": f"{best['src_type']}->{best['tgt_type']}"
                        }
                    })
                else:
                    unmapped.append({
                        "source_table": s_table,
                        "source_column": s_col,
                        "best_guess": best["target_column"],
                        "best_score": best["combined_score"],
                        "reason": f"Below threshold {threshold}",
                        "risk_flags": best["risk_flags"]
                    })

    return mappings, candidates, unmapped
