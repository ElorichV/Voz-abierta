"""Ingesta LSM con la API v2 de Firecrawl y caché local por URL."""

from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from time import monotonic
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.request import Request, urlopen

from avatar.corpus_store import CorpusStore
from avatar.ingestion import add_batch_arguments, digest, select_items

ENDPOINT = "https://api.firecrawl.dev/v2/scrape"
COSTS = {"markdown": 1, "json": 5}
HEADING = re.compile(r"^#{1,6}\s+(?P<glosa>.+?)\s*#*\s*$", re.MULTILINE)
MEDIA = re.compile(r"""(?:\]\(|(?:src|href)=["'])([^\s"'<>]+?\.(?:mp4|gif|png)(?:[?#][^\s"'<>)]*)?)(?=[)"'\s])""", re.I)
CACHE_SCHEMA = """
CREATE TABLE IF NOT EXISTS firecrawl_cache (
    url_hash TEXT PRIMARY KEY,
    mode TEXT NOT NULL,
    credits INTEGER NOT NULL,
    payload TEXT
)
"""


def canonical_url(value: str) -> str:
    parts = urlsplit(value.strip())
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username is not None:
        raise ValueError("Se requiere una URL pública HTTP(S) sin credenciales.")
    host = parts.netloc.lower()
    if parts.port == (443 if parts.scheme == "https" else 80):
        host = host.rsplit(":", 1)[0]
    return urlunsplit((parts.scheme, host, parts.path or "/", parts.query, ""))


def parse_markdown(markdown: str, url: str) -> list[dict]:
    """Extrae bloques encabezados y resuelve sus enlaces de medios."""
    signs = []
    headings = list(HEADING.finditer(markdown))
    for index, heading in enumerate(headings):
        end = headings[index + 1].start() if index + 1 < len(headings) else len(markdown)
        section = markdown[heading.end():end].strip()
        gloss = heading["glosa"].strip(" *")
        description = " ".join(line.strip() for line in section.splitlines()
                               if line.strip() and not line.lstrip().startswith(("![", "<")))
        if gloss and description:
            media = [
                link for match in MEDIA.finditer(section)
                if (link := urljoin(url, match[1])).startswith(("http://", "https://"))
            ]
            signs.append({"glosa": gloss, "descripcion_movimiento": description,
                          "media_urls": list(dict.fromkeys(media))})
    return signs


def _scrape(url: str, mode: str, key: str) -> dict:
    output = "markdown" if mode == "markdown" else {
        "type": "json",
        "prompt": ("Devuelve un objeto con una lista senas de LSM. Cada elemento tiene glosa, "
                   "descripcion_movimiento y media_urls. No inventes datos."),
    }
    request = Request(
        ENDPOINT, method="POST",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        data=json.dumps({"url": url, "formats": [output], "parsers": [], "proxy": "basic",
                         "onlyMainContent": True, "timeout": 15000}).encode(),
    )
    with urlopen(request, timeout=20) as response:
        body = json.loads(response.read(2 * 1024 * 1024))
    if not body.get("success") or not isinstance(body.get("data"), dict):
        raise ValueError("Firecrawl no devolvió contenido válido.")
    data = body["data"]
    return {field: data[field] for field in ("markdown", "json") if field in data}


class ScrapeCache:
    """Reserva el coste antes de enviar y nunca repite una solicitud incierta."""

    def __init__(self, path: Path, *, read_only: bool = False):
        self.path = path
        self.exists = not read_only
        if not read_only:
            with closing(sqlite3.connect(path)) as db, db:
                db.execute(CACHE_SCHEMA)
        elif path.is_file():
            with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
                self.exists = bool(db.execute(
                    "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'firecrawl_cache'"
                ).fetchone())

    def snapshot(self) -> tuple[set[str], int]:
        if not self.exists:
            return set(), 0
        with closing(sqlite3.connect(self.path)) as db:
            return {row[0] for row in db.execute("SELECT url_hash FROM firecrawl_cache")}, self._spent(db)

    @staticmethod
    def _spent(db) -> int:
        return db.execute("SELECT COALESCE(SUM(credits), 0) FROM firecrawl_cache").fetchone()[0]

    def get(self, key, mode, cost, budget, fetch) -> tuple[dict | None, str]:
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            cached = db.execute("SELECT payload FROM firecrawl_cache WHERE url_hash = ?", (key,)).fetchone()
            if cached is not None:
                return (json.loads(cached[0]), "cache") if cached[0] is not None else (None, "uncertain")
            if cost and self._spent(db) + cost > budget:
                return None, "budget"
            db.execute("INSERT INTO firecrawl_cache VALUES (?, ?, ?, NULL)", (key, mode, cost))
        try:
            data = fetch()
        except (OSError, ValueError):
            return None, "uncertain"
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE firecrawl_cache SET payload = ? WHERE url_hash = ?",
                       (json.dumps(data, ensure_ascii=False), key))
        return data, "fetched"


def _signs(data: dict, url: str, source: str, license_name: str):
    if isinstance(data.get("markdown"), str):
        rows = parse_markdown(data["markdown"], url)
    else:
        extracted = data.get("json")
        rows = extracted.get("senas", []) if isinstance(extracted, dict) else []
    signs = []
    for row in rows if isinstance(rows, list) else ():
        if not isinstance(row, dict):
            continue
        gloss = row.get("glosa")
        description = row.get("descripcion_movimiento")
        if not isinstance(gloss, str) or not gloss.strip() or not isinstance(description, str):
            continue
        media = row.get("media_urls", [])
        signs.append(dict(termino=gloss.lower(), glosa=gloss,
                          descripcion_movimiento=description, fuente=source, url_origen=url,
                          licencia=license_name, media_urls=[link for link in media
                              if isinstance(link, str) and link.startswith(("http://", "https://"))]
                          if isinstance(media, list) else []))
    return signs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("urls", nargs="+")
    parser.add_argument("--fuente", required=True)
    parser.add_argument("--licencia", required=True)
    parser.add_argument("--mode", choices=COSTS, default="markdown")
    parser.add_argument("--use-json-llm", action="store_true")
    parser.add_argument("--max-credits", type=int, default=300)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--fixtures", type=Path, help="JSON local: URL → data de Firecrawl.")
    add_batch_arguments(parser, batch_size=20)
    args = parser.parse_args(argv)
    if args.mode == "json" and not args.use_json_llm:
        parser.error("--mode json requiere --use-json-llm.")
    if not 1 <= args.batch_size <= 20 or not 0 <= args.max_credits <= 300:
        parser.error("El máximo es 20 URLs/lote y 300 créditos.")
    if not args.fuente.strip() or not args.licencia.strip():
        parser.error("Se requieren fuente y licencia.")
    mode = "json" if args.use_json_llm else args.mode
    prefix = f"web:{digest(args.fuente)}:"
    try:
        urls = list(dict.fromkeys(canonical_url(url) for url in args.urls))
        db_path = args.db.resolve()
        if args.dry_run:
            keys, spent = ScrapeCache(db_path, read_only=True).snapshot()
            remaining = max(args.max_credits - spent, 0)
            selected = list(select_items(((digest(url), url) for url in urls), keys,
                                         args.limit, args.resume))
            cost = 0 if args.fixtures else COSTS[mode]
            possible = min(len(selected), remaining // cost) if cost else len(selected)
            print(f"[web dry-run] URLs nuevas: {len(selected)} | dentro del presupuesto: {possible} | "
                  f"créditos previstos: {possible * cost}")
            return 0
        key = None if args.fixtures else os.environ.get("FIRECRAWL_API_KEY")
        if not key and not args.fixtures:
            parser.error("Usa --dry-run o --fixtures sin configurar FIRECRAWL_API_KEY.")
        fixtures = json.loads(args.fixtures.read_text(encoding="utf-8")) if args.fixtures else None
        store = CorpusStore(db_path)
        cache = ScrapeCache(db_path)
        seen = store.checkpoints(prefix)
        pending = select_items(((prefix + digest(url), url) for url in urls), seen, args.limit, args.resume)
        rows, omitted, block, since = [], 0, 0, monotonic()
        for source_key, url in pending:
            if fixtures is not None and url not in fixtures:
                parser.error("Falta una URL solicitada en las fixtures.")
            cost = COSTS[mode] if fixtures is None else 0
            data, result = cache.get(
                digest(url), mode, cost, args.max_credits,
                lambda: _scrape(url, mode, key) if fixtures is None else fixtures[url],
            )
            if result == "budget":
                print("[web] Tope de créditos alcanzado; no se envió la siguiente URL.", flush=True)
                break
            if data is None:
                omitted += 1
            else:
                rows.append((source_key, _signs(data, url, args.fuente, args.licencia)))
            if len(rows) + omitted >= args.batch_size or monotonic() - since >= 20:
                added, duplicates = store.ingest_batch(rows)
                block += 1
                print(f"[web lote {block}] +{added} registros | omitidos: {duplicates + omitted}", flush=True)
                rows, omitted, since = [], 0, monotonic()
        if rows or omitted:
            added, duplicates = store.ingest_batch(rows)
            print(f"[web lote {block + 1}] +{added} registros | omitidos: {duplicates + omitted}", flush=True)
    except (OSError, ValueError):
        parser.error("No se pudo completar la ingesta web; revisa las URLs y las fixtures.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
