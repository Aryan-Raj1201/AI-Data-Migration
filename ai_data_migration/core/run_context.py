import os, json
from datetime import datetime, timezone

def create_run_dir(base_dir: str, outputs_root: str) -> str:
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = os.path.join(base_dir, outputs_root, run_id)
    os.makedirs(out_dir, exist_ok=True)
    return out_dir

def write_run_metadata(out_dir: str, payload: dict):
    path = os.path.join(out_dir, "run_metadata.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return path
