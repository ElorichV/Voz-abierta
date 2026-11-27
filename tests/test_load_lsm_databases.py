import json

import numpy as np
import pymupdf

from avatar.corpus_store import CorpusStore
from scripts import load_lsm_databases as loader


def test_orchestrator_resumes_catalog_and_local_pdf_in_small_batches(tmp_path, monkeypatch, capsys):
    catalog = tmp_path / "catalog"
    catalog.mkdir()
    (catalog / "lexicon_lsm.json").write_text(json.dumps({
        "senas": [{"termino": "hola"}, {"termino": "ayuda", "revisado_por_interprete": True}],
    }))
    (catalog / "alphabet_lsm.json").write_text(json.dumps({"letras": {
        letter: {"shape": letter, "palma": "frente", "dedos": "arriba"} for letter in ("A", "B")
    }}))
    monkeypatch.setattr(loader, "CATALOG_DIR", catalog)
    monkeypatch.setattr(loader, "urlopen", lambda *a, **k: (_ for _ in ()).throw(AssertionError("Sin red")))

    pdf = tmp_path / "local.pdf"
    with pymupdf.open() as doc:
        for header in ("HOLA", "ADIOS"):
            page = doc.new_page()
            page.insert_text((40, 40), f"{header}\nMueve la mano.")
        doc.save(pdf)

    db = tmp_path / "corpus.db"
    report, output = tmp_path / "summary.json", tmp_path / "lexicon.extra.json"
    args = ["--db", str(db), "--report", str(report), "--pdf", str(pdf), "--pdf-output", str(output),
            "--pdf-url", "https://example.org/licensed.pdf", "--pdf-license", "CC0", "--batch-size", "1"]
    assert loader.main([*args, "--limit", "1"]) == 0
    assert len(CorpusStore(db).list_signs("pendiente_revision")) == 3
    assert loader.main([*args, "--limit", "1", "--resume"]) == 0
    assert len(CorpusStore(db).list_signs("pendiente_revision")) == 6
    assert loader.main([*args, "--resume"]) == 0
    assert len(CorpusStore(db).list_signs()) == 6
    assert capsys.readouterr().out.count("[PDF lote ") == 2
    assert json.loads(report.read_text())["diccionario_oficial"]["estado"] == "procesado"
    signs = json.loads(output.read_text())["senas"]
    assert [row["url_origen"] for row in signs] == [
        "https://example.org/licensed.pdf#page=1", "https://example.org/licensed.pdf#page=2",
    ]
    assert not any(row["revisado_por_interprete"] for row in signs)


def test_orchestrator_counts_precomputed_landmark_sequences_without_exporting_them(tmp_path, monkeypatch):
    monkeypatch.setattr(loader, "sync_catalog", lambda *args, **kwargs: 0)
    for label, name, value in (("hola", "01", 0), ("hola", "02", 1), ("otro", "01", np.nan)):
        path = tmp_path / "sequences" / label / name
        path.mkdir(parents=True)
        for frame in range(2):
            np.save(path / f"{frame}.npy", np.full(226, value + frame))
    db, report = tmp_path / "corpus.db", tmp_path / "summary.json"
    args = ["--db", str(db), "--report", str(report), "--dataset", str(tmp_path / "sequences"),
            "--dataset-format", "npy-sequences", "--dataset-source", "Local",
            "--dataset-url", "https://example.org/data", "--dataset-license", "CC0", "--batch-size", "1"]
    assert loader.main([*args, "--limit", "1"]) == 0
    assert json.loads(report.read_text())["dataset_externo"]["clases"] == {"HOLA": 1}
    assert loader.main([*args, "--resume"]) == 0
    assert json.loads(report.read_text())["dataset_externo"]["clases"] == {"HOLA": 2}
    assert CorpusStore(db).list_signs() == []
    assert list(tmp_path.rglob("*.csv")) == []
