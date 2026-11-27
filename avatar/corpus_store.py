"""Catálogo local de LSM y dictámenes de intérpretes."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Sequence
from contextlib import closing
from pathlib import Path

STATES = frozenset({"extraido", "pendiente_revision", "aprobado", "rechazado"})
REVIEW_STATES = {
    "aprobado": "aprobado",
    "ajustes": "pendiente_revision",
    "rechazado": "rechazado",
}
SCHEMA = """
CREATE TABLE IF NOT EXISTS senas (
    id INTEGER PRIMARY KEY,
    termino TEXT NOT NULL,
    glosa TEXT NOT NULL,
    variante_regional TEXT NOT NULL,
    categoria TEXT NOT NULL,
    descripcion_movimiento TEXT NOT NULL,
    media_urls TEXT NOT NULL,
    fuente TEXT NOT NULL,
    url_origen TEXT NOT NULL,
    licencia TEXT NOT NULL,
    estado TEXT NOT NULL DEFAULT 'extraido'
        CHECK (estado IN ('extraido', 'pendiente_revision', 'aprobado', 'rechazado')),
    revisor TEXT,
    notas_interprete TEXT,
    version INTEGER NOT NULL DEFAULT 1,
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE INDEX IF NOT EXISTS senas_glosa_fuente ON senas(glosa COLLATE NOCASE, fuente COLLATE NOCASE);
CREATE TABLE IF NOT EXISTS ingestion_checkpoints (
    source_key TEXT PRIMARY KEY,
    status TEXT NOT NULL,
    items_count INTEGER NOT NULL,
    payload TEXT,
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
"""

SIGN_INSERT = """
INSERT INTO senas (
    termino, glosa, variante_regional, categoria, descripcion_movimiento,
    media_urls, fuente, url_origen, licencia, estado
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""


class CorpusStore:
    """Mantiene la procedencia y el dictamen actual, con una versión por cambio."""

    def __init__(self, path: str | Path = "data/corpus_lsm.db") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as connection, connection:
            connection.executescript(SCHEMA)

    def checkpoints(self, prefix: str) -> dict[str, dict]:
        """Carga los resultados de una fuente sin volver a abrir sus medios."""
        with closing(self._connect()) as connection:
            rows = connection.execute(
                "SELECT * FROM ingestion_checkpoints WHERE substr(source_key, 1, ?) = ? ORDER BY source_key",
                (len(prefix), prefix),
            )
            return {
                row["source_key"]: {
                    "status": row["status"], "items_count": row["items_count"],
                    "payload": json.loads(row["payload"]) if row["payload"] is not None else None,
                }
                for row in rows
            }

    @staticmethod
    def _checkpoint(connection, source_key, count, payload=None):
        connection.execute(
            """INSERT INTO ingestion_checkpoints (source_key, status, items_count, payload)
               VALUES (?, 'completed', ?, ?) ON CONFLICT(source_key) DO NOTHING""",
            (source_key, count, json.dumps(payload, ensure_ascii=False) if payload is not None else None),
        )

    def save_checkpoints(self, records) -> None:
        """Guarda un lote de resultados numéricos o vacíos en una transacción."""
        with closing(self._connect()) as connection, connection:
            for key, count, payload in records:
                self._checkpoint(connection, key, count, payload)

    def ingest_batch(self, items) -> tuple[int, int]:
        """Inserta señas pendientes y sus checkpoints en la misma transacción."""
        inserted = skipped = 0
        with closing(self._connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            for key, signs in items:
                if connection.execute(
                    "SELECT 1 FROM ingestion_checkpoints WHERE source_key = ?", (key,),
                ).fetchone():
                    skipped += len(signs)
                    continue
                added = 0
                for sign in signs:
                    term = sign["termino"].strip()
                    gloss = (sign.get("glosa") or term).strip().upper()
                    source, url, license_name = (sign[k].strip() for k in ("fuente", "url_origen", "licencia"))
                    if not all((term, gloss, source, url, license_name)):
                        raise ValueError("La seña ingerida requiere término, glosa, fuente, URL y licencia.")
                    duplicate = connection.execute(
                        "SELECT 1 FROM senas WHERE glosa = ? COLLATE NOCASE AND fuente = ? COLLATE NOCASE",
                        (gloss, source),
                    ).fetchone()
                    if duplicate:
                        skipped += 1
                        continue
                    connection.execute(SIGN_INSERT, (
                        term, gloss, sign.get("variante_regional", ""), sign.get("categoria", ""),
                        sign.get("descripcion_movimiento", ""),
                        json.dumps(sign.get("media_urls", []), ensure_ascii=False),
                        source, url, license_name, "pendiente_revision",
                    ))
                    added += 1
                self._checkpoint(connection, key, added)
                inserted += added
        return inserted, skipped

    def counts_by_source(self) -> list[dict]:
        """Cuenta el inventario por fuente y estado sin devolver descripciones."""
        with closing(self._connect()) as connection:
            return [dict(row) for row in connection.execute(
                "SELECT fuente, estado, COUNT(*) AS count FROM senas "
                "GROUP BY fuente, estado ORDER BY fuente, estado"
            )]

    def signs_from(self, source: str) -> list[dict]:
        with closing(self._connect()) as connection:
            return [self._record(row) for row in connection.execute(
                "SELECT * FROM senas WHERE fuente = ? ORDER BY id", (source,),
            )]

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    @staticmethod
    def _record(row: sqlite3.Row) -> dict:
        record = dict(row)
        record["media_urls"] = json.loads(record["media_urls"])
        return record

    def add_extracted(
        self,
        *,
        termino: str,
        glosa: str = "",
        variante_regional: str = "",
        categoria: str = "",
        descripcion_movimiento: str = "",
        media_urls: Sequence[str] = (),
        fuente: str = "",
        url_origen: str = "",
        licencia: str = "",
    ) -> int:
        """Añade un término extraído que todavía no cuenta con un dictamen."""
        if not isinstance(termino, str) or not termino.strip():
            raise ValueError("Se requiere un término no vacío.")
        if isinstance(media_urls, str) or not all(isinstance(url, str) for url in media_urls):
            raise ValueError("media_urls debe ser una lista de cadenas.")
        with closing(self._connect()) as connection, connection:
            result = connection.execute(
                SIGN_INSERT,
                (
                    termino.strip(), glosa, variante_regional, categoria, descripcion_movimiento,
                    json.dumps(list(media_urls), ensure_ascii=False), fuente, url_origen, licencia,
                    "extraido",
                ),
            )
            return result.lastrowid

    def list_signs(self, estado: str | None = None) -> list[dict]:
        """Lista todo el catálogo o únicamente las señas en el estado indicado."""
        if estado is not None and (not isinstance(estado, str) or estado not in STATES):
            raise ValueError("Estado de revisión inválido.")
        with closing(self._connect()) as connection:
            rows = connection.execute(
                "SELECT * FROM senas WHERE (? IS NULL OR estado = ?) ORDER BY id",
                (estado, estado),
            )
            return [self._record(row) for row in rows]

    def review(
        self, sign_id: int, calificacion: str, revisor: str, notas_interprete: str
    ) -> dict | None:
        """Aplica un dictamen explícito; ajustes mantiene la seña en revisión."""
        if type(sign_id) is not int or not 0 < sign_id < 2**63:
            raise ValueError("id debe ser un entero positivo.")
        if not isinstance(calificacion, str) or calificacion not in REVIEW_STATES:
            raise ValueError("Calificación inválida.")
        if not isinstance(revisor, str) or not revisor.strip() or len(revisor) > 128:
            raise ValueError("revisor debe ser una cadena no vacía de hasta 128 caracteres.")
        if not isinstance(notas_interprete, str) or len(notas_interprete) > 4000:
            raise ValueError("notas_interprete debe ser una cadena de hasta 4000 caracteres.")
        with closing(self._connect()) as connection, connection:
            result = connection.execute(
                """
                UPDATE senas
                SET estado = ?, revisor = ?, notas_interprete = ?,
                    version = version + 1, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?
                """,
                (REVIEW_STATES[calificacion], revisor.strip(), notas_interprete, sign_id),
            )
            if not result.rowcount:
                return None
            row = connection.execute("SELECT * FROM senas WHERE id = ?", (sign_id,)).fetchone()
            return self._record(row)
