import pytest

from avatar.corpus_store import CorpusStore


def test_corpus_persists_provenance_and_requires_an_explicit_review(tmp_path):
    db = tmp_path / "corpus.db"
    corpus = CorpusStore(db)
    sign_id = corpus.add_extracted(
        termino="buenos días", glosa="BUENOS DÍAS", variante_regional="CDMX",
        categoria="saludos", descripcion_movimiento="Desplazar ambas manos.",
        media_urls=["https://example.org/saludo.gif"], fuente="Diccionario",
        url_origen="https://example.org", licencia="CC-BY-4.0",
    )

    [extracted] = CorpusStore(db).list_signs("extraido")
    assert extracted["id"] == sign_id
    assert extracted["estado"] == "extraido"
    assert extracted["revisor"] is None
    assert extracted["version"] == 1
    assert extracted["licencia"] == "CC-BY-4.0"
    assert extracted["media_urls"] == ["https://example.org/saludo.gif"]
    assert extracted["updated_at"].endswith("Z")
    assert corpus.list_signs("aprobado") == []

    pending = corpus.review(sign_id, "ajustes", "Intérprete 1", "Corregir la palma")
    assert pending["estado"] == "pendiente_revision"
    assert pending["version"] == 2
    assert pending["notas_interprete"] == "Corregir la palma"
    assert corpus.list_signs("aprobado") == []

    approved = corpus.review(sign_id, "aprobado", "Intérprete 2", "")
    assert CorpusStore(db).list_signs("aprobado") == [approved]
    assert approved["revisor"] == "Intérprete 2"
    assert approved["version"] == 3
    assert corpus.review(sign_id, "rechazado", "Intérprete 1", "")["estado"] == "rechazado"
    assert corpus.review(999, "aprobado", "Intérprete 1", "") is None


def test_corpus_rejects_invalid_state_and_review(tmp_path):
    corpus = CorpusStore(tmp_path / "corpus.db")
    sign_id = corpus.add_extracted(termino="hola")
    with pytest.raises(ValueError, match="Estado"):
        corpus.list_signs("publicado")
    with pytest.raises(ValueError, match="Calificación"):
        corpus.review(sign_id, "publicado", "Intérprete", "")
    assert corpus.list_signs()[0]["estado"] == "extraido"
