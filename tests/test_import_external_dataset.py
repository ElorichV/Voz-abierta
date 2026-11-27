import csv
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np

from features.landmarks import DYNAMIC_FEATURE_DIM, STATIC_FEATURE_DIM
from recognition import import_external_dataset as importer


def test_importer_cli_exports_only_landmark_vectors(tmp_path, monkeypatch, capsys):
    root = tmp_path / "dataset"
    for label in ("A", "Ñ"):
        (root / label).mkdir(parents=True)
    frame = np.full((24, 24, 3), 255, dtype=np.uint8)
    assert cv2.imwrite(str(root / "A" / "image.JPG"), frame)
    assert cv2.imwrite(str(root / "A" / "image.png"), frame)
    (root / "A" / "corrupt.png").write_bytes(b"not an image")
    (root / "A" / "notes.txt").touch()
    for extension in ("gif", "mp4"):
        (root / "Ñ" / f"clip.{extension}").touch()

    captures = {}
    closed_trackers = []

    class Tracker:
        def __init__(self, *, models_dir, enable_face, enable_pose):
            assert not enable_face and not enable_pose

        def process_frame(self, image):
            coords = np.arange(63, dtype=float).reshape(21, 3) / 100 + image[0, 0, 0] / 255
            hand = SimpleNamespace(landmarks=coords, handedness="Left")
            return SimpleNamespace(primary_hand=hand, hands=[hand])

        def close(self):
            closed_trackers.append(True)

    class Capture:
        def __init__(self, path):
            self.frames = iter((frame, frame // 2))
            self.extension = Path(path).suffix
            captures[self.extension] = False

        def isOpened(self):
            return True

        def read(self):
            image = next(self.frames, None)
            return image is not None, image

        def release(self):
            captures[self.extension] = True

    monkeypatch.setattr(importer, "PerceptionTracker", Tracker)
    monkeypatch.setattr(importer.cv2, "VideoCapture", Capture)
    out = tmp_path / "out"
    static_csv, dynamic_csv = out / "static.csv", out / "dynamic.csv"
    args = [
        str(root), "--source", "Banco Local",
        "--static-csv", str(static_csv), "--dynamic-csv", str(dynamic_csv),
        "--db", str(tmp_path / "corpus.db"), "--batch-size", "2",
    ]
    assert importer.main(args) == 0
    assert "Muestras estáticas: 2; dinámicas: 2; archivos omitidos: 1." in capsys.readouterr().out
    assert captures == {".gif": True, ".mp4": True}
    assert closed_trackers == [True]
    assert set(out.iterdir()) == {static_csv, dynamic_csv}
    static_csv.unlink()
    assert importer.main([*args, "--resume"]) == 0
    assert "Muestras estáticas: 0; dinámicas: 0; archivos omitidos: 0." in capsys.readouterr().out
    assert closed_trackers == [True]

    for path, prefix, label, dimension in (
        (static_csv, "f", "A", STATIC_FEATURE_DIM),
        (dynamic_csv, "d", "Ñ", DYNAMIC_FEATURE_DIM),
    ):
        with path.open(encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        assert len(rows) == 2
        for row in rows:
            assert row["label"] == label
            assert row["source"] == "Banco Local"
            assert row["handedness"] == "Left"
            assert row["session_id"] == row["user_id"] == ""
            features = [float(row[f"{prefix}_{i}"]) for i in range(dimension)]
            assert np.isfinite(features).all()
            assert np.linalg.norm(features) > 0

    with static_csv.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        legacy = {**next(reader), "label": "B"}
        header = reader.fieldnames
    with static_csv.open("a", newline="", encoding="utf-8") as stream:
        csv.DictWriter(stream, fieldnames=header).writerow(legacy)
    assert importer.main([*args, "--resume"]) == 0
    with static_csv.open(newline="", encoding="utf-8") as stream:
        assert [row["label"] for row in csv.DictReader(stream)] == ["A", "A", "B"]
