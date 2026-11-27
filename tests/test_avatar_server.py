import csv
import json
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from avatar.corpus_store import CorpusStore
from avatar.server import create_server
from recognition.collector import SampleCollector


@pytest.fixture
def avatar_api(tmp_path):
    corpus = CorpusStore(tmp_path / "corpus.db")
    collector = SampleCollector(tmp_path / "static.csv", tmp_path / "dynamic.csv")
    with create_server(port=0, corpus=corpus, collector=collector) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def request(path, payload=None):
            req = Request(f"http://127.0.0.1:{server.server_port}{path}")
            if payload is not None:
                req.add_header("Content-Type", "application/json")
                req.data = json.dumps(payload).encode("utf-8")
            try:
                with urlopen(req, timeout=3) as response:
                    return response.status, json.load(response)
            except HTTPError as error:
                with error:
                    return error.code, json.load(error)

        try:
            yield request, corpus, collector
        finally:
            server.shutdown()
            thread.join(timeout=3)


def test_corpus_review_routes(avatar_api):
    request, corpus, _ = avatar_api
    sign_id = corpus.add_extracted(termino="hola")
    route = "/api/corpus/review"
    status, records = request(f"{route}?estado=extraido")
    assert status == 200
    assert [record["id"] for record in records] == [sign_id]
    assert request(f"{route}?estado=aprobado") == (200, [])
    assert request(f"{route}?estado=incorrecto")[0] == 400

    review = {"id": sign_id, "calificacion": "ajustes", "revisor": "int_1",
              "notas_interprete": "Cambiar orientación"}
    assert request(route, {**review, "calificacion": "extraido"})[0] == 400
    assert request(route, {**review, "id": True})[0] == 400
    assert request(route, {**review, "id": 999})[0] == 404
    status, updated = request(route, review)
    assert status == 200
    assert updated["estado"] == "pendiente_revision"
    assert updated["revisor"] == review["revisor"]
    assert updated["notas_interprete"] == review["notas_interprete"]
    assert request(f"{route}?estado=aprobado") == (200, [])
    assert request(route, {**review, "calificacion": "aprobado"})[1]["estado"] == "aprobado"


def test_community_samples_require_consent_and_store_only_numeric_features(avatar_api):
    request, _, collector = avatar_api
    route = "/api/community/sample"
    points = [[i / 20, i / 40, 0] for i in range(21)]
    sample = {"participant_id": "001", "session_id": "s01", "consent_accepted": True,
              "label": "a", "landmarks": points}
    for override in (
        {"consent_accepted": False}, {"consent_accepted": 1},
        {"image": "data:image/png;base64,unused"}, {"video": "unused"},
        {"landmarks": ["1,2,3"]}, {"landmarks": [[True, 0]] * 21},
        {"landmarks": [[float("nan"), 0]] * 21},
    ):
        assert request(route, {**sample, **override})[0] == 400
    assert not collector.static_csv_path.exists()
    assert not collector.dynamic_csv_path.exists()

    assert request(route, sample) == (201, {"ok": True})
    assert request(route, {**sample, "label": "Ñ", "landmarks": [points, points]})[0] == 201

    for path, label, prefix, feature_count in (
        (collector.static_csv_path, "A", "f", 63),
        (collector.dynamic_csv_path, "Ñ", "d", 125),
    ):
        with path.open(encoding="utf-8", newline="") as fh:
            [row] = csv.DictReader(fh)
        expected_fields = {"label", "user_id", "session_id", "source", "handedness"}
        assert set(row) == expected_fields | {f"{prefix}_{i}" for i in range(feature_count)}
        assert row["label"] == label
        assert row["user_id"] == "001"
        assert row["session_id"] == "s01"
        assert row["source"] == "community"
        assert all(len(row[f"{prefix}_{i}"].split(".")[1]) == 6 for i in range(feature_count))
