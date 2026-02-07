import json
from datetime import datetime

def generate_mapping_report(mappings, candidates=None, unmapped=None, out_json_path=None, llm_explanations=None):
    print("\n--- MAPPING REPORT ---")

    for m in mappings:
        extra = ""
        if llm_explanations and (m["source_column"], m["target_column"]) in llm_explanations:
            extra = f"\n  LLM: {llm_explanations[(m['source_column'], m['target_column'])]}"
        print(
            f"{m['source_column']} -> {m['target_column']} | "
            f"Confidence: {m['confidence']} | Reason: {m['reason']}{extra}"
        )

    if unmapped:
        print("\n--- UNMAPPED SOURCE FIELDS ---")
        for u in unmapped:
            print(f"{u['source_column']} (best guess: {u['best_guess']} score={u['best_score']}) -> {u['reason']}")

    if out_json_path:
        payload = {
            "generated_at": datetime.utcnow().isoformat() + "Z",
            "mappings": mappings,
            "candidates": candidates or [],
            "unmapped": unmapped or []
        }
        with open(out_json_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
