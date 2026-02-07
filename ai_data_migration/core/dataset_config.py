# ai_data_migration/core/dataset_config.py
from config import DATASET_PROFILE
from dataset_profiles import DATASET_PROFILES

def get_dataset_profile():
    if DATASET_PROFILE not in DATASET_PROFILES:
        raise ValueError(
            f"Unknown DATASET_PROFILE={DATASET_PROFILE}. "
            f"Available: {list(DATASET_PROFILES.keys())}"
        )
    return DATASET_PROFILES[DATASET_PROFILE]
