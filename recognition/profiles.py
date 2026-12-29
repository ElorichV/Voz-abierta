"""Selección de datos y modelos por lengua de señas."""

from typing import Any


def recognition_profile(config: dict[str, Any], alphabet: str) -> dict[str, Any]:
    common = config.get("recognition", {})
    lsm = alphabet == "LSM"
    prefix = "lsm_" if lsm else ""
    profile = {
        "dataset_csv": f"data/{prefix}landmarks_static.csv",
        "dynamic_dataset_csv": f"data/{prefix}landmarks_dynamic.csv",
        "raw_landmarks_dir": f"data/{'lsm_raw_landmarks' if lsm else 'demo_asl'}",
        "model_path": f"models/{prefix}sign_classifier.joblib",
        "dynamic_model_path": f"models/{prefix}sign_dynamic_classifier.joblib",
        "bootstrap_public_dataset": False,
        "samples_per_letter": common.get("samples_per_letter", 150),
        "dynamic_sequences_per_letter": common.get("dynamic_sequences_per_letter", 20),
        "classifier_type": common.get("classifier_type", "mlp"),
    }
    if not lsm:
        profile.update({key: common[key] for key in profile if key in common})
    profile.update(common.get("profiles", {}).get(alphabet, {}))
    profile["bootstrap_public_dataset"] = (
        alphabet == "ASL" and profile["bootstrap_public_dataset"]
    )
    return profile
