"""
Ingesta de diccionarios de LSM en PDF (p. ej. "Manos con Voz", SEP/CONAPRED) con PyMuPDF.

Extrae, por página, los bloques de texto de cada término (término en mayúsculas/negritas seguido de
su descripción de movimiento) y las imágenes asociadas. Genera `data/lexicon_<nombre>.extra.json`
con el formato del documento de la tesis; `Lexicon.load()` lo combina automáticamente y convierte
cada `descripcion_movimiento` en animación con `parse_description`.

    pip install pymupdf
    python -m avatar.ingest_pdf diccionario_lsm.pdf --fuente "Manos con Voz (SEP/CONAPRED, 2011)" \
        --url-origen <URL-oficial> --licencia <licencia-verificada> --vigencia 2011 --paginas 10-400
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from urllib.parse import urldefrag, urlsplit

from avatar.corpus_store import CorpusStore
from avatar.ingestion import add_batch_arguments, batches, digest, file_digest, select_items, write_json
from avatar.lexicon import DATA_DIR

TERM_RE = re.compile(r"^[A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜ \-()]{1,40}$")
MOVEMENT_HINTS = ("mano", "dedo", "palma", "índice", "pulgar", "movimiento", "mueve", "toca", "puño")


def parse_page_text(lines: list[str]) -> list[tuple[str, str]]:
    """Agrupa líneas en pares (término, descripción). Un término es una línea en mayúsculas."""
    pairs, term, desc = [], None, []
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if TERM_RE.match(line) and not line.isdigit():
            if term and desc:
                pairs.append((term, " ".join(desc)))
            term, desc = line.title() if len(line) > 1 else line, []
        elif term:
            desc.append(line)
    if term and desc:
        pairs.append((term, " ".join(desc)))
    return [(t, d) for t, d in pairs if any(h in d.lower() for h in MOVEMENT_HINTS)]


def ingest(pdf_path: Path, store: CorpusStore, *, fuente: str, url_origen: str, licencia: str,
           output: Path, vigencia: str = "", pages: range | None = None,
           images_dir: Path | None = None, categoria: str = "general",
           batch_size: int = 25, limit: int | None = None, resume: bool = False) -> int:
    """Carga páginas nuevas y materializa el léxico experimental desde el corpus."""
    import pymupdf

    origin = urlsplit(url_origen)
    if origin.scheme not in ("http", "https") or not origin.hostname or origin.username is not None:
        raise ValueError("Se requiere una URL HTTP(S) oficial sin credenciales.")
    if not fuente.strip() or not licencia.strip():
        raise ValueError("Se requieren fuente y licencia.")
    prefix = f"pdf:{digest(fuente)}:{file_digest(pdf_path)}:"
    checkpoints = store.checkpoints(prefix)
    inserted = 0
    with pymupdf.open(pdf_path) as doc:
        selected_pages = pages if pages is not None else range(len(doc))
        items = ((f"{prefix}{page + 1}", page) for page in selected_pages if 0 <= page < len(doc))
        for n, batch in enumerate(batches(select_items(items, checkpoints, limit, resume), batch_size), 1):
            records = []
            for key, pno in batch:
                page = doc[pno]
                pairs = parse_page_text(page.get_text("text").splitlines())
                images = []
                if images_dir is not None and pairs:
                    images_dir.mkdir(parents=True, exist_ok=True)
                    for i, img in enumerate(page.get_images(full=True)):
                        pix = pymupdf.Pixmap(doc, img[0])
                        if pix.n - pix.alpha > 3:
                            pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
                        image = images_dir / f"p{pno + 1:04d}_{i}.png"
                        pix.save(image)
                        images.append(str(image))
                records.append((key, [
                    dict(termino=term.lower(), glosa=term.upper(), categoria=categoria,
                         descripcion_movimiento=desc, fuente=fuente, licencia=licencia,
                         url_origen=f"{urldefrag(url_origen).url}#page={pno + 1}",
                         media_urls=images[i:i + 1])
                    for i, (term, desc) in enumerate(pairs)
                ]))
            added, skipped = store.ingest_batch(records)
            inserted += added
            print(f"[PDF lote {n}] páginas: {len(batch)} | +{added} registros | duplicados: {skipped}", flush=True)
    entries = [
        {**{k: record[k] for k in ("termino", "glosa", "categoria", "descripcion_movimiento",
                                   "url_origen", "licencia")},
         "fuente_oficial": fuente, "vigencia": vigencia, "revisado_por_interprete": False,
         "imagen_url": next(iter(record["media_urls"]), None)}
        for record in store.signs_from(fuente) if record["estado"] != "rechazado"
    ]
    write_json(output, {"fuente": fuente, "senas": entries})
    return inserted


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Ingesta de diccionario LSM en PDF")
    ap.add_argument("pdf", type=Path)
    ap.add_argument("--fuente", required=True)
    ap.add_argument("--url-origen", required=True)
    ap.add_argument("--licencia", required=True)
    ap.add_argument("--vigencia", default="")
    ap.add_argument("--categoria", default="general")
    ap.add_argument("--paginas", default=None, help="Rango 1-indexado, p. ej. 10-200")
    ap.add_argument("--imagenes", type=Path, default=None, help="Carpeta para extraer imágenes")
    ap.add_argument("--nombre", default=None, help="Sufijo del archivo de salida")
    add_batch_arguments(ap)
    args = ap.parse_args(argv)
    pages = None
    if args.paginas:
        a, b = (int(x) for x in args.paginas.split("-"))
        pages = range(a - 1, b)
    name = re.sub(r"\W+", "_", (args.nombre or args.pdf.stem).lower())
    out = DATA_DIR / f"lexicon_{name}.extra.json"
    total = ingest(
        args.pdf, CorpusStore(args.db), fuente=args.fuente, url_origen=args.url_origen,
        licencia=args.licencia, output=out, vigencia=args.vigencia, pages=pages,
        images_dir=args.imagenes, categoria=args.categoria, batch_size=args.batch_size,
        limit=args.limit, resume=args.resume,
    )
    print(f"[PDF] +{total} registros")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
