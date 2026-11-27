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
)
"""


class CorpusStore:
    """Mantiene la procedencia y el dictamen actual, con una versión por cambio."""

    def __init__(self, path: str | Path = "data/corpus_lsm.db") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as connection, connection:
            connection.execute(SCHEMA)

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
                """
                INSERT INTO senas (
                    termino, glosa, variante_regional, categoria, descripcion_movimiento,
                    media_urls, fuente, url_origen, licencia
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    termino.strip(), glosa, variante_regional, categoria, descripcion_movimiento,
                    json.dumps(list(media_urls), ensure_ascii=False), fuente, url_origen, licencia,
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
