"""Pruebas unitarias para validación LeaveOneGroupOut, matriz PNG y benchmark CPU."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from recognition import trainer as trainer_module
from recognition.trainer import train_models
from scripts.benchmark_cpu import run_benchmark


def test_leave_one_group_out_and_confusion_matrix_png(tmp_path: Path, monkeypatch) -> None:
    static_csv = tmp_path / "static.csv"
    model_path = tmp_path / "lsm_model.joblib"
    with static_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["label", "f_0", "f_1", "user_id", "session_id", "source"])
        for subj in range(4):
            for feat, label in enumerate(("A", "B")):
                writer.writerow([label, subj, feat, f"S{subj:02d}", "SES_01", "test"])

    held_out: list[set[float]] = []

    class DummyClf:
        def fit(self, X, y):
            self.train_subj = set(X[:, 0])

        def predict(self, X):
            test_subj = set(X[:, 0])
            assert self.train_subj.isdisjoint(test_subj)
            held_out.append(test_subj)
            return np.where(X[:, 1] == 0, "A", "B")

    monkeypatch.setattr(trainer_module, "_build_classifier", lambda *_: DummyClf())
    monkeypatch.setattr(trainer_module.joblib, "dump", lambda *args: None)
    reports = train_models(
        static_csv=static_csv,
        dynamic_csv=tmp_path / "dynamic.csv",
        static_model_path=model_path,
        alphabet="LSM",
        validation_strategy="leave_one_group_out",
        export_confusion_png=True,
    )

    assert len(reports) == 1
    rep = reports[0]
    assert rep.validation_mode == "leave_one_group_out"
    assert rep.validation_group == "user_id"
    assert rep.accuracy == 1.0
    assert rep.macro_f1 == 1.0
    assert len(held_out) == 4
    assert rep.confusion_matrix_png is not None

    png_path = Path(rep.confusion_matrix_png)
    assert png_path.exists()
    assert png_path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"

    saved = json.loads((tmp_path / "training_report.json").read_text(encoding="utf-8"))
    assert saved["models"][0]["validation_mode"] == "leave_one_group_out"
    assert saved["models"][0]["confusion_matrix_png"] == str(png_path)


def test_invalid_validation_strategy_raises(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        train_models(
            static_csv=tmp_path / "static.csv",
            validation_strategy="random_shuffle",
        )


def test_benchmark_cpu_writes_json_and_markdown_reports(tmp_path: Path) -> None:
    json_out = tmp_path / "bench.json"
    md_out = tmp_path / "bench.md"

    class FakeTracker:
        def process_frame(self, frame, timestamp_ms=None):
            return SimpleNamespace(primary_hand=None, active_gestures=set())

    class FakePredictor:
        is_ready = True

        def predict(self, landmarks, handedness="Right"):
            return SimpleNamespace(letter=None, confidence=0.0)

    class FakeBuffer:
        def update(self, letter, confidence, active_gestures=None):
            return None

    dummy_frame = np.zeros((480, 640, 3), dtype=np.uint8)
    report = run_benchmark(
        frames=8,
        warmup=2,
        alphabet="LSM",
        frame_source="synthetic_test",
        tracker=FakeTracker(),
        predictor=FakePredictor(),
        text_buffer=FakeBuffer(),
        frame_provider=lambda: dummy_frame,
        json_out=json_out,
        md_out=md_out,
    )

    assert json_out.exists() and md_out.exists()
    parsed = json.loads(json_out.read_text(encoding="utf-8"))
    assert parsed["frames_measured"] == 8
    assert parsed["warmup_frames"] == 2
    assert parsed["alphabet"] == "LSM"
    for key in ("os", "processor", "cpu_count", "ram_total_gb", "python"):
        assert key in parsed["hardware"]
    for key in (
        "fps_avg",
        "frame_ms_avg",
        "frame_ms_p50",
        "frame_ms_p95",
        "rss_start_mb",
        "rss_peak_mb",
        "rss_end_mb",
    ):
        assert key in parsed["metrics"]

    md_text = md_out.read_text(encoding="utf-8")
    assert "FPS promedio" in md_text
    assert "RAM pico (RSS)" in md_text
    assert report["metrics"]["fps_avg"] >= 0.0
