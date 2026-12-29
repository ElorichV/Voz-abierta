"""Pruebas unitarias para la exportación zero-video .npy + manifest.csv."""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np

from app.config import load_config
from features.landmarks import HAND_LANDMARK_COUNT, STATIC_FEATURE_DIM
from recognition.collector import MANIFEST_COLUMNS, SampleCollector
from recognition.profiles import recognition_profile


def _sample_hand(seed: int = 1) -> np.ndarray:
    rng = np.random.default_rng(seed)
    pts = rng.uniform(0.2, 0.8, size=(HAND_LANDMARK_COUNT, 3)).astype(np.float64)
    pts[0] = [0.5, 0.5, 0.0]
    return pts


def test_static_npy_and_manifest_export(tmp_path: Path) -> None:
    raw_dir = tmp_path / "lsm_raw_landmarks"
    collector = SampleCollector(
        static_csv_path=tmp_path / "static.csv",
        dynamic_csv_path=tmp_path / "dynamic.csv",
        raw_landmarks_dir=raw_dir,
    )

    collector.save_static_sample(
        "A",
        _sample_hand(1),
        handedness="Right",
        user_id="S01",
        session_id="SES_01",
    )

    npy_files = list(raw_dir.rglob("*.npy"))
    assert len(npy_files) == 1
    data = np.load(npy_files[0])
    assert data.shape == (1, STATIC_FEATURE_DIM)
    assert data.dtype == np.float32

    manifest = raw_dir / "manifest.csv"
    assert manifest.exists()
    with manifest.open(encoding="utf-8") as fh:
        rows = list(csv.reader(fh))
    assert tuple(rows[0]) == MANIFEST_COLUMNS
    assert len(rows) == 2
    assert rows[1][1] == "S01"
    assert rows[1][2] == "SES_01"
    assert rows[1][3] == "A"
    assert rows[1][4] == "static_letter"
    assert rows[1][5] == "Right"
    assert rows[1][6] == "1"
    assert rows[1][7] == "S01/SES_01/A_0001.npy"


def test_dynamic_npy_resampling_and_increment_without_overwrite(tmp_path: Path) -> None:
    raw_dir = tmp_path / "lsm_raw_landmarks"
    collector = SampleCollector(
        static_csv_path=tmp_path / "static.csv",
        dynamic_csv_path=tmp_path / "dynamic.csv",
        raw_landmarks_dir=raw_dir,
    )

    seq = [_sample_hand(i) for i in range(12)]
    p1 = collector.save_npy_sample(
        "J",
        seq,
        handedness="Left",
        user_id="S02",
        session_id="SES_02",
        modality="dynamic_letter",
    )
    p2 = collector.save_npy_sample(
        "J",
        seq,
        handedness="Left",
        user_id="S02",
        session_id="SES_02",
        modality="classroom_sign",
        target_frames=30,
    )

    assert p1.exists() and p2.exists()
    assert p1 != p2
    assert np.load(p1).shape == (12, STATIC_FEATURE_DIM)
    assert np.load(p2).shape == (30, STATIC_FEATURE_DIM)
    assert np.load(p2).dtype == np.float32

    with (raw_dir / "manifest.csv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 2
    assert rows[0]["npy_path"] == "S02/SES_02/J_0001.npy"
    assert rows[1]["npy_path"] == "S02/SES_02/J_0002.npy"
    assert rows[1]["num_frames"] == "30"
    assert rows[1]["modality"] == "classroom_sign"


def test_safe_path_sanitization_and_zero_video_files(tmp_path: Path) -> None:
    raw_dir = tmp_path / "lsm_raw_landmarks"
    collector = SampleCollector(
        static_csv_path=tmp_path / "static.csv",
        dynamic_csv_path=tmp_path / "dynamic.csv",
        raw_landmarks_dir=raw_dir,
    )

    out_path = collector.save_npy_sample(
        "../HOLA!",
        _sample_hand(7),
        user_id="../../S01",
        session_id="../SES 01",
    )
    # Permanece estrictamente dentro de raw_dir
    out_path.resolve().relative_to(raw_dir.resolve())

    # Cero archivos de video o imagen
    forbidden_exts = {".mp4", ".avi", ".mov", ".png", ".jpg", ".jpeg", ".gif"}
    for item in raw_dir.rglob("*"):
        assert item.suffix.lower() not in forbidden_exts


def test_profiles_separate_demo_asl_and_lsm_raw_dirs() -> None:
    cfg = load_config("config.yaml")
    asl_prof = recognition_profile(cfg, "ASL")
    lsm_prof = recognition_profile(cfg, "LSM")

    assert asl_prof["raw_landmarks_dir"] == "data/demo_asl"
    assert lsm_prof["raw_landmarks_dir"] == "data/lsm_raw_landmarks"
    assert asl_prof["raw_landmarks_dir"] != lsm_prof["raw_landmarks_dir"]
