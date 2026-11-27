"""Convierte un banco local de LSM en CSV de landmarks, sin guardar los medios."""

from __future__ import annotations

import argparse
from pathlib import Path

import cv2

from app.config import load_config
from perception.mediapipe_tracker import PerceptionTracker
from recognition.collector import SampleCollector
from recognition.profiles import recognition_profile

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}
VIDEO_EXTENSIONS = {".gif", ".mp4"}


def _save_clip(path: Path, label: str, source: str, tracker: PerceptionTracker,
               collector: SampleCollector) -> bool:
    capture = cv2.VideoCapture(str(path))
    best_frames, frames = [], []
    best_hand = handedness = None
    try:
        while capture.isOpened():
            ok, frame = capture.read()
            if not ok:
                break
            detection = tracker.process_frame(frame)
            hand = detection.primary_hand
            if handedness is not None and hand is not None and hand.handedness != handedness:
                hand = next(
                    (candidate for candidate in detection.hands if candidate.handedness == handedness),
                    hand,
                )
            if hand is None:
                frames, handedness = [], None
            else:
                if hand.handedness != handedness:
                    frames, handedness = [], hand.handedness
                frames.append(hand.landmarks.copy())
                if len(frames) > len(best_frames):
                    best_frames, best_hand = frames, handedness
    finally:
        capture.release()
    if len(best_frames) < 2:
        return False
    collector.save_dynamic_sequence(label, best_frames, best_hand, source=source)
    return True


def import_dataset(
    root: Path,
    source: str,
    collector: SampleCollector,
    *,
    label: str | None = None,
    models_dir: str | Path = "models/mediapipe",
) -> dict[str, int]:
    """Usa el primer subdirectorio como etiqueta, salvo que se indique label."""
    root = Path(root)
    if not root.is_dir():
        raise ValueError("La entrada debe ser una carpeta local.")
    source = source.strip()
    if not source or (label is not None and not label.strip()):
        raise ValueError("El nombre del dataset y la etiqueta no pueden estar vacíos.")

    counts = {"static": 0, "dynamic": 0, "skipped": 0}
    paths = [
        path for path in sorted(root.rglob("*"))
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS | VIDEO_EXTENSIONS
    ]
    if label is None and any(path.parent == root for path in paths):
        raise ValueError("Organiza los medios en subcarpetas por etiqueta o usa --label.")
    if not paths:
        return counts

    tracker = PerceptionTracker(models_dir=models_dir, enable_face=False, enable_pose=False)
    try:
        for path in paths:
            sample_label = label if label is not None else path.relative_to(root).parts[0]
            if path.suffix.lower() in IMAGE_EXTENSIONS:
                frame = cv2.imread(str(path))
                hand = tracker.process_frame(frame).primary_hand if frame is not None else None
                if hand is None:
                    counts["skipped"] += 1
                    continue
                collector.save_static_sample(
                    sample_label, hand.landmarks, hand.handedness, source=source,
                )
                counts["static"] += 1
            elif _save_clip(path, sample_label, source, tracker, collector):
                counts["dynamic"] += 1
            else:
                counts["skipped"] += 1
    finally:
        tracker.close()
    return counts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Carpeta local organizada por etiqueta.")
    parser.add_argument("--source", required=True, help="Nombre del dataset de origen.")
    parser.add_argument("--label", help="Etiqueta común para todos los archivos.")
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--static-csv", type=Path, help="Ruta de salida del CSV estático.")
    parser.add_argument("--dynamic-csv", type=Path, help="Ruta de salida del CSV dinámico.")
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
        profile = recognition_profile(config, "LSM")
        collector = SampleCollector(
            args.static_csv or profile["dataset_csv"],
            args.dynamic_csv or profile["dynamic_dataset_csv"],
            canonical_hand=config.get("features", {}).get("canonical_hand", "Right"),
        )
        counts = import_dataset(
            args.root, args.source, collector, label=args.label,
            models_dir=config.get("perception", {}).get("models_dir", "models/mediapipe"),
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(
        f"Muestras estáticas: {counts['static']}; dinámicas: {counts['dynamic']}; "
        f"archivos omitidos: {counts['skipped']}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
