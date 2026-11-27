"""Pruebas unitarias para colección CSV, entrenamiento, inferencia y adaptador de voz."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
import pytest

from avatar.train import load_repo_csv
from features.landmarks import HAND_LANDMARK_COUNT
from recognition import trainer as trainer_module
from recognition.collector import SampleCollector
from recognition.predictor import SignPredictor
from recognition.trainer import train_models
from speech.voice_adapter import SpeechOutput


def _synthetic_hand_for_class(class_idx: int, rng: np.random.Generator) -> np.ndarray:
    pts = np.zeros((HAND_LANDMARK_COUNT, 3), dtype=np.float64)
    for i in range(1, HAND_LANDMARK_COUNT):
        angle = (i * 0.25) + class_idx * 1.2
        pts[i, 0] = np.cos(angle) * (0.1 + 0.02 * i) + rng.normal(0, 0.005)
        pts[i, 1] = np.sin(angle) * (0.1 + 0.02 * i) + rng.normal(0, 0.005)
        pts[i, 2] = (class_idx * 0.05) + rng.normal(0, 0.002)
    return pts


def test_collector_trainer_and_predictor_pipeline(tmp_path: Path) -> None:
    static_csv = tmp_path / "static.csv"
    dynamic_csv = tmp_path / "dynamic.csv"
    static_model = tmp_path / "static_model.joblib"
    dynamic_model = tmp_path / "dynamic_model.joblib"

    collector = SampleCollector(static_csv_path=static_csv, dynamic_csv_path=dynamic_csv)
    rng = np.random.default_rng(42)

    classes = ["A", "B", "C"]
    for idx, label in enumerate(classes):
        for sample in range(15):
            lm = _synthetic_hand_for_class(idx, rng)
            collector.save_static_sample(label, lm, handedness="Right", user_id=f"u{sample % 3}")

    counts = collector.count_samples_by_label(is_dynamic=False)
    assert counts == {"A": 15, "B": 15, "C": 15}

    reports = train_models(
        static_csv=static_csv,
        dynamic_csv=dynamic_csv,
        static_model_path=static_model,
        dynamic_model_path=dynamic_model,
        classifier_type="knn",
        alphabet="ASL",
    )
    assert len(reports) == 1
    assert reports[0].accuracy >= 0.90
    assert static_model.exists()

    predictor = SignPredictor(
        static_model_path=static_model,
        dynamic_model_path=dynamic_model,
    )
    assert predictor.is_ready
    sample_a = _synthetic_hand_for_class(0, rng)
    pred = predictor.predict(sample_a, handedness="Right")
    assert pred.letter == "A"
    assert pred.confidence > 0.70
    assert pred.mode == "static"


@pytest.mark.parametrize("group_column", ["user_id", "session_id", None])
def test_training_report_uses_disjoint_groups_or_no_metrics(tmp_path, monkeypatch, group_column):
    static_csv = tmp_path / "static.csv"
    model_path = tmp_path / "model.joblib"
    group = group_column or "user_id"
    with static_csv.open("w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["label", "f_0", "f_1", group, "source"])
        writer.writerows(
            [label, idx, feature, f"{idx:02}" if group_column and idx < 3 else "", "test"]
            for idx in range(4) for feature, label in enumerate(("A", "B"))
        )

    folds = []

    class Classifier:
        def fit(self, X, y):
            self.train_ids = set(X[:, 0])
            assert X.shape[1] == 2

        def predict(self, X):
            test_ids = set(X[:, 0])
            assert self.train_ids.isdisjoint(test_ids)
            assert 3 not in self.train_ids | test_ids
            folds.append(test_ids)
            return np.where(X[:, 1] == 0, "A", "B")

    monkeypatch.setattr(trainer_module, "_build_classifier", lambda *_: Classifier())
    monkeypatch.setattr(trainer_module.joblib, "dump", lambda *args: None)
    train_models(static_csv, tmp_path / "dynamic.csv", static_model_path=model_path)
    saved = json.loads((tmp_path / "training_report.json").read_text())["models"][0]

    assert saved["num_samples"] == 8
    assert saved["validation_group"] == group_column
    if group_column is None:
        assert saved["validation_mode"] == "insufficient_for_independent_eval"
        assert saved["num_validation_samples"] == 0
        assert saved["accuracy"] is saved["macro_f1"] is saved["confusion_matrix"] is None
        assert folds == []
    else:
        assert saved["validation_mode"] == "group_kfold"
        assert saved["num_validation_samples"] == 6
        assert saved["accuracy"] == saved["macro_f1"] == 1.0
        assert saved["confusion_matrix"] == [[3, 0], [0, 3]]
        assert sorted(next(iter(fold)) for fold in folds) == [0, 1, 2]


def test_collector_appends_metadata_to_a_legacy_csv(tmp_path):
    path = tmp_path / "legacy.csv"
    with path.open("w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["label", *(f"f_{i}" for i in range(63))])
        writer.writerow(["A", *([0.125] * 63)])
    collector = SampleCollector(path, tmp_path / "dynamic.csv")
    collector.save_static_sample(
        "B", np.zeros((21, 3)), "Left", user_id="001", session_id="s2", source="test",
    )
    with path.open(newline="") as fh:
        legacy, new = csv.DictReader(fh)
    assert legacy["f_62"] == "0.125"
    assert [legacy[key] for key in ("user_id", "session_id", "source", "handedness")] == [
        "", "", "local", "",
    ]
    assert [new[key] for key in ("user_id", "session_id", "source", "handedness")] == [
        "001", "s2", "test", "Left",
    ]
    assert load_repo_csv(path)["A"][0][20, 2] == 0.125


def test_speech_output_loads_voice_translate_or_stub() -> None:
    adapter = SpeechOutput(voice_translate_dir="./voice-translate", async_playback=False)
    # Con texto vacío no debe invocar síntesis
    assert adapter.speak("   ") is False
