"""Pruebas deterministas del catálogo núcleo de aula LSM (Sprint 3)."""

from __future__ import annotations

import json
from pathlib import Path

from avatar.lexicon import Lexicon, normalize

CORE_PATH = Path(__file__).resolve().parents[1] / "avatar" / "data" / "classroom_core_lsm.json"


def test_classroom_core_catalog_integrity_and_ethics() -> None:
    data = json.loads(CORE_PATH.read_text(encoding="utf-8"))
    signs = data["senas_nucleo"]

    assert 25 <= len(signs) <= 30
    assert "no sustituto" in data["postura_etica"].lower()

    pitch_signs = [item for item in signs if item.get("en_pitch_5min") is True]
    assert len(pitch_signs) >= 10

    # Ninguna seña debe marcarse como validada antes de revisión real de un intérprete LSM
    for item in signs:
        assert item["revisado_por_interprete"] is False
        assert item["estado"] == "pendiente_interprete"
        assert item["referencia_documental"]


def test_classroom_core_terms_exist_and_translate_offline() -> None:
    data = json.loads(CORE_PATH.read_text(encoding="utf-8"))
    lexicon = Lexicon.load()

    for item in data["senas_nucleo"]:
        term = item["termino"]
        key = normalize(term)
        assert key in lexicon.entries, f"Término faltante en Lexicon: {term} (clave: {key})"
        if item.get("en_pitch_5min"):
            result = lexicon.translate(term)
            assert result["secuencia"], f"Secuencia vacía para término de pitch: {term}"
