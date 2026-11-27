"""Herramienta de almacenamiento en CSV para captura de landmarks estáticos y dinámicos."""

from __future__ import annotations

import csv
import os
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
_CSV_LOCK = Lock()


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
    ) -> None:
        self.static_csv_path = Path(static_csv_path)
        self.dynamic_csv_path = Path(dynamic_csv_path)
        self.canonical_hand = canonical_hand

        self.static_csv_path.parent.mkdir(parents=True, exist_ok=True)
        self.dynamic_csv_path.parent.mkdir(parents=True, exist_ok=True)

    def save_static_sample(
        self,
        label: str,
        landmarks: Sequence[Sequence[float]] | np.ndarray,
        handedness: str = "Right",
        *,
        user_id: str = "",
        session_id: str = "",
        source: str = "local",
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
