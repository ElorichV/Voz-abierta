import json
from io import BytesIO

from avatar import ingest_firecrawl as firecrawl
from avatar.corpus_store import CorpusStore


def _args(path, *extra):
    return ["--db", str(path), "--fuente", "Banco local", "--licencia", "CC0", *extra]


def test_dry_run_and_fixtures_never_make_requests(tmp_path, monkeypatch, capsys):
    db = tmp_path / "corpus.db"
    url = "https://example.org/glosa"
    monkeypatch.delenv("FIRECRAWL_API_KEY", raising=False)

    def no_network(*args, **kwargs):
        raise AssertionError("No se esperaba red")

    monkeypatch.setattr(firecrawl, "urlopen", no_network)
    assert firecrawl.main(_args(db, "--dry-run", "--max-credits", "0", url)) == 0
    assert "créditos previstos: 0" in capsys.readouterr().out
    assert not db.exists()

    fixture = tmp_path / "fixture.json"
    fixture.write_text(json.dumps({url: {"markdown": "# Hola\nAgita la mano.\n![clip](/sample.gif)"}}))
    assert firecrawl.main(_args(db, "--fixtures", str(fixture), "--max-credits", "0", url)) == 0
    [row] = CorpusStore(db).list_signs("pendiente_revision")
    assert row["glosa"] == "HOLA"
    assert row["media_urls"] == ["https://example.org/sample.gif"]


def test_cache_and_budget_use_published_v2_costs(tmp_path, monkeypatch):
    db = tmp_path / "corpus.db"
    requests = []
    monkeypatch.setenv("FIRECRAWL_API_KEY", "fixture-not-a-real-key")

    def fake_request(request, **kwargs):
        assert request.full_url == "https://api.firecrawl.dev/v2/scrape"
        payload = json.loads(request.data)
        requests.append(payload)
        response = {"success": True, "data": {
            "json": {"senas": [{"glosa": "Hola", "descripcion_movimiento": "Agita la mano."}]},
        }}
        return BytesIO(json.dumps(response).encode())

    monkeypatch.setattr(firecrawl, "urlopen", fake_request)
    url = "https://example.org/glosa"
    other = "https://example.org/otra"
    assert firecrawl.main(_args(db, "--use-json-llm", "--max-credits", "5", url, other)) == 0
    assert len(requests) == 1
    assert requests[0]["formats"][0]["type"] == "json"
    assert requests[0]["parsers"] == []

    assert firecrawl.main(_args(db, "--max-credits", "6", url + "#entrada", other)) == 0
    assert [payload["url"] for payload in requests] == [url, other]
    assert requests[1]["formats"] == ["markdown"]
    assert firecrawl.main(_args(db, "--max-credits", "6", other, url)) == 0
    assert len(requests) == 2
    assert len(CorpusStore(db).list_signs("pendiente_revision")) == 1


def test_uncertain_request_is_reserved_and_never_retried(tmp_path, monkeypatch):
    db, calls = tmp_path / "corpus.db", []
    monkeypatch.setenv("FIRECRAWL_API_KEY", "fixture-not-a-real-key")

    def timeout(request, **kwargs):
        calls.append(request)
        raise TimeoutError

    monkeypatch.setattr(firecrawl, "urlopen", timeout)
    for _ in range(2):
        assert firecrawl.main(_args(db, "--max-credits", "1", "https://example.org/")) == 0
    assert len(calls) == 1
