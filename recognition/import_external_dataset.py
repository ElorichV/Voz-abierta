"""Convierte un banco local de LSM en CSV de landmarks, sin guardar los medios."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from time import monotonic

import cv2
import numpy as np

from app.config import load_config
from avatar.corpus_store import CorpusStore
from avatar.ingestion import add_batch_arguments, batches, digest, file_digest, select_items
from features.landmarks import extract_dynamic_features, normalize_hand_landmarks
from perception.mediapipe_tracker import PerceptionTracker
from recognition.collector import SampleCollector
from recognition.profiles import recognition_profile

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}
VIDEO_EXTENSIONS = {".gif", ".mp4"}


def _clip_features(path: Path, tracker: PerceptionTracker, canonical_hand: str):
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
        return None, None
    return extract_dynamic_features(best_frames, best_hand, canonical_hand), best_hand


def _prefix(source: str, canonical_hand: str, stats_only: bool) -> str:
    kind = "dataset-counts" if stats_only else "dataset"
    return f"{kind}:{digest(source)}:{canonical_hand}:"


def dataset_counts(store: CorpusStore, source: str, canonical_hand: str) -> dict:
    entries = store.checkpoints(_prefix(source, canonical_hand, True)).values()
    return dict(sorted(Counter(
        row["payload"]["label"] for row in entries if row["payload"] is not None
    ).items()))


def count_landmark_sequences(root: Path, source: str, store: CorpusStore, *,
                             batch_size: int, limit: int | None, resume: bool) -> dict[str, int]:
    """Cuenta secuencias NumPy ya extraídas de una carpeta clase/secuencia/cuadro.npy."""
    if not root.is_dir():
        raise ValueError("La entrada debe ser una carpeta local.")
    prefix = f"dataset-sequences:{digest(source)}:"
    groups = (
        (label.name.strip().upper(), sorted(group.glob("*.npy")))
        for label in sorted(root.iterdir()) if label.is_dir()
        for group in sorted(label.iterdir()) if group.is_dir()
    )
    items = (
        (prefix + digest(label + ":" + ":".join(file_digest(frame) for frame in frames)), (label, frames))
        for label, frames in groups if label and frames
    )
    seen = set(store.checkpoints(prefix))
    selected = select_items(items, seen, limit, resume)
    for number, batch in enumerate(batches(selected, batch_size), 1):
        records = []
        for key, (label, frames) in batch:
            if key in seen:
                continue
            seen.add(key)
            valid = True
            for path in frames:
                try:
                    frame = np.load(path, allow_pickle=False)
                    valid = (isinstance(frame, np.ndarray) and frame.ndim in (1, 2)
                             and frame.size > 0 and frame.dtype.kind in "fiu" and np.isfinite(frame).all())
                except (OSError, ValueError, EOFError):
                    valid = False
                if not valid:
                    break
            records.append((key, int(valid), {"label": label} if valid else None))
        store.save_checkpoints(records)
        count = sum(record[1] for record in records)
        print(f"[landmarks lote {number}] +{count} secuencias | omitidas: {len(batch) - count}", flush=True)
    entries = store.checkpoints(prefix).values()
    return dict(sorted(Counter(row["payload"]["label"] for row in entries if row["payload"]).items()))


def import_dataset(
    root: Path,
    source: str,
    collector: SampleCollector,
    *,
    label: str | None = None,
    models_dir: str | Path = "models/mediapipe",
    store: CorpusStore | None = None,
    batch_size: int = 25,
    limit: int | None = None,
    resume: bool = False,
    stats_only: bool = False,
) -> dict[str, int]:
    """Usa el primer subdirectorio como etiqueta, salvo que se indique label."""
    root = Path(root)
    if not root.is_dir():
        raise ValueError("La entrada debe ser una carpeta local.")
    source = source.strip()
    if not source or (label is not None and not label.strip()):
        raise ValueError("El nombre del dataset y la etiqueta no pueden estar vacíos.")
    if source.casefold() in ("community", "local"):
        raise ValueError("Usa un nombre de dataset distinto de community y local.")

    counts = {"static": 0, "dynamic": 0, "skipped": 0}
    paths = [
        path for path in sorted(root.rglob("*"))
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS | VIDEO_EXTENSIONS
    ]
    if label is None and any(path.parent == root for path in paths):
        raise ValueError("Organiza los medios en subcarpetas por etiqueta o usa --label.")
    store = store or CorpusStore()
    prefix = _prefix(source, collector.canonical_hand, stats_only)
    checkpoints = store.checkpoints(prefix)
    samples = [entry["payload"] for entry in checkpoints.values() if entry["payload"] is not None]
    if samples and not stats_only:
        collector.export_imported_samples(source, samples)

    items = (
        (prefix + digest(f"{path.suffix.lower()}:{sample_label}:{file_digest(path)}"), (path, sample_label))
        for path in paths
        if (sample_label := (label or path.relative_to(root).parts[0]).strip().upper())
    )
    tracker = None
    seen = set(checkpoints)
    staged, batch_no, since = [], 0, monotonic()

    def commit_batch():
        nonlocal batch_no, since
        store.save_checkpoints((key, int(item is not None), item) for key, item in staged)
        if not stats_only:
            samples.extend(item for _, item in staged if item is not None)
            collector.export_imported_samples(source, samples)
        batch_no += 1
        valid = sum(item is not None for _, item in staged)
        print(f"[dataset lote {batch_no}] +{valid} muestras | omitidos: {len(staged) - valid}", flush=True)
        staged.clear()
        since = monotonic()

    try:
        for key, (path, sample_label) in select_items(items, seen, limit, resume):
            seen.add(key)
            if tracker is None:
                tracker = PerceptionTracker(models_dir=models_dir, enable_face=False, enable_pose=False)
            kind = "static" if path.suffix.lower() in IMAGE_EXTENSIONS else "dynamic"
            if path.suffix.lower() in IMAGE_EXTENSIONS:
                frame = cv2.imread(str(path))
                hand = tracker.process_frame(frame).primary_hand if frame is not None else None
                handedness = hand.handedness if hand is not None else None
                features = normalize_hand_landmarks(hand.landmarks, handedness, collector.canonical_hand) if hand else None
            else:
                features, handedness = _clip_features(path, tracker, collector.canonical_hand)
            if features is None or not np.isfinite(features).all():
                counts["skipped"] += 1
                staged.append((key, None))
            else:
                counts[kind] += 1
                payload = {"label": sample_label}
                if not stats_only:
                    payload.update(kind=kind, handedness=handedness, features=features.tolist())
                staged.append((key, payload))
            if len(staged) >= batch_size or monotonic() - since >= 20:
                commit_batch()
        if staged:
            commit_batch()
    finally:
        if tracker is not None:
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
    add_batch_arguments(parser)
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
            store=CorpusStore(args.db), batch_size=args.batch_size, limit=args.limit, resume=args.resume,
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
