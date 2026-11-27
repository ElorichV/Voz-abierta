"""
Servidor local del avatar LSM.

    python -m avatar.server --port 8765        # o: python -m app avatar

Rutas:
    /                      visor Three.js (avatar/web)
    /api/translate?text=   texto -> glosa LSM -> secuencia de señas (JSON)
    /api/lexicon           términos disponibles en el léxico
    /api/corpus/review     consulta y registro de dictámenes
    /api/community/sample  captura consentida de landmarks
"""

from __future__ import annotations

import argparse
import json
import logging
from math import isfinite
import sqlite3
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from app.config import load_config
from avatar.corpus_store import CorpusStore
from avatar.lexicon import Lexicon
from features.landmarks import HAND_LANDMARK_COUNT
from recognition.collector import SampleCollector
from recognition.profiles import recognition_profile

WEB_DIR = Path(__file__).resolve().parent / "web"
LOGGER = logging.getLogger(__name__)
REVIEW_PATH = "/api/corpus/review"
SAMPLE_PATH = "/api/community/sample"
MAX_BODY_BYTES = 64 * 1024


def translate_text(lexicon: Lexicon, text: str) -> dict:
    return lexicon.translate(text[:500])


def list_lexicon(lexicon: Lexicon) -> list[dict]:
    return sorted(
        (
            {
                "termino": entry["termino"],
                "glosa": entry.get("glosa"),
                "categoria": entry.get("categoria"),
            }
            for entry in lexicon.entries.values()
        ),
        key=lambda entry: entry["termino"],
    )


def _identifier(value, field: str, extra_chars: str) -> str:
    if (
        not isinstance(value, str) or not value or len(value) > 80
        or not value[0].isalnum()
        or not all(char.isalnum() or char in extra_chars for char in value)
    ):
        raise ValueError(f"{field} no es un identificador válido.")
    return value


def _is_hand(points) -> bool:
    if not isinstance(points, list) or len(points) != HAND_LANDMARK_COUNT:
        return False
    if not isinstance(points[0], list) or len(points[0]) not in (2, 3):
        return False
    dimension = len(points[0])
    return all(
        isinstance(point, list) and len(point) == dimension and all(
            type(value) in (float, int) and isfinite(value) for value in point
        )
        for point in points
    )


def _save_community_sample(collector: SampleCollector, payload: dict) -> None:
    required = {"participant_id", "session_id", "consent_accepted", "label", "landmarks"}
    if not required <= payload.keys() <= required | {"handedness"}:
        raise ValueError("Campos inválidos: solo se aceptan identificadores y landmarks numéricos.")
    if payload["consent_accepted"] is not True:
        raise ValueError("Se requiere consentimiento explícito.")
    participant = _identifier(payload["participant_id"], "participant_id", "_-")
    session = _identifier(payload["session_id"], "session_id", "_-")
    label = _identifier(payload["label"], "label", " _-")
    handedness = payload.get("handedness", "Right")
    if handedness not in ("Left", "Right"):
        raise ValueError("handedness debe ser Left o Right.")

    points = payload["landmarks"]
    metadata = {"user_id": participant, "session_id": session, "source": "community"}
    if _is_hand(points):
        collector.save_static_sample(label, points, handedness, **metadata)
    elif (
        isinstance(points, list) and 2 <= len(points) <= 60
        and all(_is_hand(frame) and len(frame[0]) == len(points[0][0]) for frame in points)
    ):
        collector.save_dynamic_sequence(label, points, handedness, **metadata)
    else:
        raise ValueError("Se esperan 21 landmarks 2D o 3D por mano, o de 2 a 60 frames.")


class AvatarHandler(SimpleHTTPRequestHandler):
    lexicon: Lexicon
    corpus: CorpusStore
    collector: SampleCollector

    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript",
                      ".glb": "model/gltf-binary", ".json": "application/json"}

    def _json(self, payload, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        url = urlparse(self.path)
        if url.path == "/api/translate":
            text = parse_qs(url.query).get("text", [""])[0][:500]
            self._json(translate_text(self.lexicon, text))
        elif url.path == "/api/lexicon":
            self._json(list_lexicon(self.lexicon))
        elif url.path == REVIEW_PATH:
            states = parse_qs(url.query, keep_blank_values=True).get("estado", [])
            if len(states) > 1:
                self._json({"error": "Envía un solo estado."}, 400)
                return
            try:
                self._json(self.corpus.list_signs(states[0] if states else None))
            except ValueError as exc:
                self._json({"error": str(exc)}, 400)
            except sqlite3.Error:
                self._json({"error": "No se pudo leer el corpus."}, 500)
        else:
            super().do_GET()

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path not in (REVIEW_PATH, SAMPLE_PATH):
            self.send_error(404)
            return
        if self.headers.get_content_type() != "application/json":
            self._json({"error": "Se requiere Content-Type application/json."}, 415)
            return
        try:
            length = int(self.headers.get("Content-Length", ""))
            if length <= 0:
                raise ValueError
        except ValueError:
            self._json({"error": "Content-Length inválido."}, 400)
            return
        if length > MAX_BODY_BYTES:
            self._json({"error": "El cuerpo de la solicitud excede 64 KiB."}, 413)
            return
        try:
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError
        except (ValueError, RecursionError):
            self._json({"error": "Se requiere un objeto JSON válido."}, 400)
            return
        try:
            if path == SAMPLE_PATH:
                _save_community_sample(self.collector, payload)
                self._json({"ok": True}, 201)
            else:
                if payload.keys() != {"id", "calificacion", "revisor", "notas_interprete"}:
                    raise ValueError("Se requieren id, calificacion, revisor y notas_interprete.")
                record = self.corpus.review(
                    payload["id"], payload["calificacion"], payload["revisor"],
                    payload["notas_interprete"],
                )
                if record is None:
                    self._json({"error": "Seña no encontrada."}, 404)
                else:
                    self._json(record)
        except OverflowError:
            self._json({"error": "Coordenada fuera del rango numérico."}, 400)
        except ValueError as exc:
            self._json({"error": str(exc)}, 400)
        except (sqlite3.Error, OSError):
            self._json({"error": "No se pudo guardar el registro."}, 500)

    def log_message(self, fmt: str, *args) -> None:
        LOGGER.debug(fmt, *args)


def ensure_handshape_library() -> None:
    lib = WEB_DIR / "assets" / "handshapes.json"
    if not lib.exists():
        from avatar.handshapes import build_library

        build_library(lib)


def create_server(
    host: str = "127.0.0.1",
    port: int = 8765,
    lexicon: Lexicon | None = None,
    *,
    corpus: CorpusStore | None = None,
    collector: SampleCollector | None = None,
) -> ThreadingHTTPServer:
    """Crea el servidor local con un corpus y un destino CSV por instancia."""
    ensure_handshape_library()
    if collector is None:
        cfg = load_config() if Path("config.yaml").is_file() else {}
        profile = recognition_profile(cfg, "LSM")
        collector = SampleCollector(
            profile["dataset_csv"], profile["dynamic_dataset_csv"],
            canonical_hand=cfg.get("features", {}).get("canonical_hand", "Right"),
        )
    configured_handler = type(
        "ConfiguredAvatarHandler",
        (AvatarHandler,),
        {"lexicon": lexicon or Lexicon.load(), "corpus": corpus or CorpusStore(),
         "collector": collector},
    )
    handler = partial(configured_handler, directory=str(WEB_DIR))
    return ThreadingHTTPServer((host, port), handler)


def serve(host: str = "127.0.0.1", port: int = 8765, lexicon: Lexicon | None = None) -> None:
    httpd = create_server(host, port, lexicon)
    print(f"[avatar] Visor LSM en http://{host}:{httpd.server_port}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Visor del avatar LSM")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args(argv)
    serve(args.host, args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
