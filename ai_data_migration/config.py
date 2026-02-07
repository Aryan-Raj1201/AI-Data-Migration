import os

DATASET_PROFILE = os.getenv("DATASET_PROFILE", "enterprise_v1")

# --- Mapping ---
CONFIDENCE_THRESHOLD = 0.60
TOP_K_PER_SOURCE_COL = 2

# --- Runs / Output ---
OUTPUTS_ROOT = "outputs"
DRY_RUN = False  # True = do everything except insert
DETERMINISTIC_UUIDS = True
UUID_NAMESPACE = "ai-data-migration-demo-v1"

# --- LLM (Ollama) ---
USE_LOCAL_LLM = True
LOCAL_LLM_PROVIDER = "ollama"
LOCAL_LLM_MODEL = "llama3"

# --- Validation ---
ENABLE_CHECKSUM_VALIDATION = True
CHECKSUM_SAMPLE_LIMIT = 200  # avoid slow runs on big data

# --- Quarantine ---
QUARANTINE_TABLE = "migration_quarantine"
