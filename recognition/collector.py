"""Herramienta de almacenamiento en CSV para captura de landmarks estáticos y dinámicos."""

from __future__ import annotations

import csv
import os
import re
from collections import Counter
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock
from typing import Sequence

import numpy as np
import pandas as pd

from features.landmarks import (
    DYNAMIC_FEATURE_DIM,
    STATIC_FEATURE_DIM,
    extract_dynamic_features,
    normalize_hand_landmarks,
)

METADATA_DEFAULTS = {"user_id": "", "session_id": "", "source": "local", "handedness": ""}
MANIFEST_COLUMNS = (
    "sample_id",
    "signer_id",
    "session_id",
    "label",
    "modality",
    "handedness",
    "num_frames",
    "npy_path",
)
_CSV_LOCK = Lock()
_SAFE_SEG_RE = re.compile(r"[^A-Za-z0-9_-]+")


def _safe_segment(value: str, fallback: str) -> str:
    """Limpia un segmento de ruta dejando solo [A-Za-z0-9_-] para evitar path traversal."""
    cleaned = _SAFE_SEG_RE.sub("_", value.strip()).strip("_")
    return cleaned or fallback


def get_collection_guidance(current_idx: int, total_target: int, is_dynamic: bool = False) -> str:
    """
    Devuelve avisos en pantalla según el progreso de captura para guiar al usuario
    a variar ángulo, distancia e iluminación.
    """
    if is_dynamic:
        return "Realiza el trazo completo de la letra con movimiento fluido frente a la cámara."

    ratio = current_idx / max(1, total_target)
    if ratio < 0.34:
        return "Fase 1/3: Mantén la mano de frente a distancia media (ángulo base)."
    if ratio < 0.67:
        return "Fase 2/3: Inclina/rota ligeramente la mano (±15°) para variar el ángulo."
    return "Fase 3/3: Acerca/aleja la mano (~15 cm) y varía ligeramente la posición/luz."


class SampleCollector:
    """Gestiona el guardado incremental de vectores de landmarks en archivos CSV."""

    def __init__(
        self,
        static_csv_path: str | Path = "data/landmarks_static.csv",
        dynamic_csv_path: str | Path = "data/landmarks_dynamic.csv",
        canonical_hand: str = "Right",
        raw_landmarks_dir: str | Path | None = None,
    ) -> None:
        self.static_csv_path = Path(static_csv_path)
        self.dynamic_csv_path = Path(dynamic_csv_path)
        self.canonical_hand = canonical_hand
        self.raw_landmarks_dir = Path(raw_landmarks_dir) if raw_landmarks_dir is not None else None

        self.static_csv_path.parent.mkdir(parents=True, exist_ok=True)
        self.dynamic_csv_path.parent.mkdir(parents=True, exist_ok=True)
        if self.raw_landmarks_dir is not None:
            self.raw_landmarks_dir.mkdir(parents=True, exist_ok=True)

    def save_npy_sample(
        self,
        label: str,
        frames_landmarks: Sequence[Sequence[float]] | Sequence[Sequence[Sequence[float]]] | np.ndarray,
        handedness: str = "Right",
        *,
        user_id: str = "",
        session_id: str = "",
        modality: str = "static_letter",
        target_frames: int | None = None,
    ) -> Path:
        """
        Guarda una muestra estática `(1, 63)` o dinámica `(T, 63)` en `.npy` (float32)
        bajo `{raw_landmarks_dir}/{signer}/{session}/{label}_{idx:04d}.npy` y registra
        una fila en `{raw_landmarks_dir}/manifest.csv` sin almacenar video ni imágenes.
        """
        if self.raw_landmarks_dir is None:
            raise ValueError("raw_landmarks_dir no está configurado en SampleCollector.")

        arr = np.asarray(frames_landmarks, dtype=np.float64)
        if arr.ndim == 2:
            seq = [
                normalize_hand_landmarks(
                    arr, handedness=handedness, canonical_hand=self.canonical_hand
                )
            ]
        elif arr.ndim == 3:
            if arr.shape[0] < 1:
                raise ValueError("La secuencia de landmarks está vacía.")
            seq = [
                normalize_hand_landmarks(
                    frame, handedness=handedness, canonical_hand=self.canonical_hand
                )
                for frame in arr
            ]
        else:
            raise ValueError(f"Forma inválida para landmarks: {arr.shape}")

        data = np.stack(seq, axis=0).astype(np.float32)
        if not np.isfinite(data).all():
            raise ValueError("Los landmarks deben ser números finitos.")

        if target_frames is not None:
            if target_frames < 1:
                raise ValueError("target_frames debe ser >= 1.")
            if data.shape[0] != target_frames:
                if data.shape[0] == 1:
                    data = np.repeat(data, target_frames, axis=0)
                else:
                    t_src = np.linspace(0.0, 1.0, data.shape[0])
                    t_dst = np.linspace(0.0, 1.0, target_frames)
                    resampled = np.empty((target_frames, data.shape[1]), dtype=np.float32)
                    for col in range(data.shape[1]):
                        resampled[:, col] = np.interp(t_dst, t_src, data[:, col]).astype(np.float32)
                    data = resampled

        signer_seg = _safe_segment(user_id, "anon")
        session_seg = _safe_segment(session_id, "ses_01")
        label_seg = _safe_segment(label.upper(), "UNKNOWN")

        out_dir = self.raw_landmarks_dir / signer_seg / session_seg
        manifest_path = self.raw_landmarks_dir / "manifest.csv"

        with _CSV_LOCK:
            out_dir.mkdir(parents=True, exist_ok=True)
            idx = 1
            while True:
                sample_file = out_dir / f"{label_seg}_{idx:04d}.npy"
                if not sample_file.exists():
                    break
                idx += 1

            np.save(sample_file, data)
            rel_path = sample_file.relative_to(self.raw_landmarks_dir).as_posix()
            sample_id = f"{signer_seg}_{session_seg}_{label_seg}_{idx:04d}"
            file_exists = manifest_path.exists() and manifest_path.stat().st_size > 0
            with manifest_path.open("a", newline="", encoding="utf-8") as fh:
                writer = csv.writer(fh)
                if not file_exists:
                    writer.writerow(MANIFEST_COLUMNS)
                writer.writerow([
                    sample_id,
                    signer_seg,
                    session_seg,
                    label_seg,
                    modality,
                    handedness,
                    int(data.shape[0]),
                    rel_path,
                ])

        return sample_file

    def save_static_sample(
        self,
        label: str,
        landmarks: Sequence[Sequence[float]] | np.ndarray,
        handedness: str = "Right",
        *,
        user_id: str = "",
        session_id: str = "",
        source: str = "local",
        modality: str | None = None,
    ) -> np.ndarray:
        """Normaliza los 21 landmarks de una mano y añade una fila al CSV estático."""
        feat = normalize_hand_landmarks(
            landmarks,
            handedness=handedness,
            canonical_hand=self.canonical_hand,
        )
        self._append_row(
            self.static_csv_path, label.strip().upper(), feat, STATIC_FEATURE_DIM, "f",
            (user_id, session_id, source, handedness),
        )
        if self.raw_landmarks_dir is not None:
            self.save_npy_sample(
                label,
                landmarks,
                handedness=handedness,
                user_id=user_id,
                session_id=session_id,
                modality=modality or "static_letter",
            )
        return feat

    def save_dynamic_sequence(
        self,
        label: str,
        frames_landmarks: Sequence[Sequence[Sequence[float]] | np.ndarray],
        handedness: str = "Right",
        *,
        user_id: str = "",
        session_id: str = "",
        source: str = "local",
        modality: str | None = None,
    ) -> np.ndarray:
        """Extrae características de una ventana temporal y añade una fila al CSV dinámico."""
        feat = extract_dynamic_features(
            frames_landmarks,
            handedness=handedness,
            canonical_hand=self.canonical_hand,
        )
        self._append_row(
            self.dynamic_csv_path, label.strip().upper(), feat, DYNAMIC_FEATURE_DIM, "d",
            (user_id, session_id, source, handedness),
        )
        if self.raw_landmarks_dir is not None:
            self.save_npy_sample(
                label,
                frames_landmarks,
                handedness=handedness,
                user_id=user_id,
                session_id=session_id,
                modality=modality or "dynamic_letter",
            )
        return feat

    @staticmethod
    def _append_row(
        csv_path: Path,
        label: str,
        features: np.ndarray,
        expected_dim: int,
        prefix: str,
        metadata: tuple[str, str, str, str],
    ) -> None:
        if not np.isfinite(features).all():
            raise ValueError("Las características deben ser números finitos.")
        feature_header = ["label", *(f"{prefix}_{i}" for i in range(expected_dim))]
        header = [*feature_header, *METADATA_DEFAULTS]
        row = [label, *(f"{float(v):.6f}" for v in features), *metadata]
        with _CSV_LOCK:
            file_exists = csv_path.exists() and csv_path.stat().st_size > 0
            if file_exists:
                with csv_path.open(newline="", encoding="utf-8-sig") as fh:
                    existing_header = next(csv.reader(fh), [])
                if existing_header != header:
                    SampleCollector._upgrade_header(csv_path, existing_header, header, feature_header)
            with csv_path.open("a", newline="", encoding="utf-8") as fh:
                writer = csv.writer(fh)
                if not file_exists:
                    writer.writerow(header)
                writer.writerow(row)

    @staticmethod
    def _upgrade_header(
        path: Path, existing: list[str], header: list[str], feature_header: list[str]
    ) -> None:
        if (len(existing) != len(set(existing)) or not set(feature_header) <= set(existing)
                or not set(existing) <= set(header)):
            raise ValueError("Encabezado CSV incompatible.")
        temp_path = None
        try:
            with path.open(newline="", encoding="utf-8-sig") as original, NamedTemporaryFile(
                mode="w", newline="", encoding="utf-8", dir=path.parent, delete=False
            ) as upgraded:
                temp_path = Path(upgraded.name)
                writer = csv.DictWriter(upgraded, fieldnames=header)
                writer.writeheader()
                for row in csv.DictReader(original):
                    writer.writerow({**METADATA_DEFAULTS, **row})
            os.replace(temp_path, path)
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)

    def count_samples_by_label(self, is_dynamic: bool = False) -> dict[str, int]:
        """Devuelve el conteo de muestras almacenadas por cada letra."""
        path = self.dynamic_csv_path if is_dynamic else self.static_csv_path
        if not path.exists() or path.stat().st_size == 0:
            return {}
        try:
            df = pd.read_csv(path, usecols=["label"])
            counts = df["label"].astype(str).value_counts().to_dict()
            return {str(k): int(v) for k, v in sorted(counts.items())}
        except Exception:
            return {}

    def export_imported_samples(self, source: str, samples: list[dict]) -> None:
        """Completa las filas recuperadas del checkpoint conservando el CSV previo."""
        for kind, path, prefix, dim in (
            ("static", self.static_csv_path, "f", STATIC_FEATURE_DIM),
            ("dynamic", self.dynamic_csv_path, "d", DYNAMIC_FEATURE_DIM),
        ):
            selected = [item for item in samples if item["kind"] == kind]
            if not selected:
                continue
            feature_cols = [f"{prefix}_{i}" for i in range(dim)]
            header = ["label", *feature_cols, *METADATA_DEFAULTS]
            pending = Counter(
                (item["label"], *(f"{value:.6f}" for value in item["features"]),
                 "", "", source, item["handedness"]) for item in selected
            )
            with _CSV_LOCK, NamedTemporaryFile(
                "w", newline="", encoding="utf-8", dir=path.parent, delete=False,
            ) as out:
                temp = Path(out.name)
                try:
                    writer = csv.writer(out)
                    writer.writerow(header)
                    if path.exists() and path.stat().st_size:
                        with path.open(newline="", encoding="utf-8-sig") as existing:
                            for row in csv.DictReader(existing):
                                data = {**METADATA_DEFAULTS, **row}
                                values = tuple(data[column] for column in header)
                                writer.writerow(values)
                                if pending[values]:
                                    pending[values] -= 1
                    if any(pending.values()):
                        for values, count in pending.items():
                            for _ in range(count):
                                writer.writerow(values)
                        out.close()
                        os.replace(temp, path)
                finally:
                    out.close()
                    temp.unlink(missing_ok=True)
