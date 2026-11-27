"""Carga el inventario LSM y fuentes con procedencia comprobada."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from avatar.corpus_store import CorpusStore
from avatar.ingest_pdf import ingest
from avatar.ingestion import add_batch_arguments, batches, digest, select_items, write_json

CATALOG_DIR = ROOT / "avatar" / "data"
CATALOG_BASE = "https://github.com/ElorichV/Voz-abierta/blob/2151b9f9fd1b5d165db24eecc620719c4a47c732/avatar/data"
PDF_SOURCE = "Manos con Voz (SEP/CONAPRED, 2011)"
PDF_CANDIDATE = "https://www.conapred.org.mx/documentos_cedoc/DiccioSenas_ManosVoz_ACCSS.pdf"
PDF_OUTPUT = CATALOG_DIR / "lexicon_manos_con_voz.extra.json"
MAX_PDF_BYTES = 128 * 1024 * 1024


def sync_catalog(store: CorpusStore, directory: Path, *, batch_size, limit, resume) -> int:
    """Indexa el léxico experimental y los gestos del alfabeto como pendientes."""
    total = 0
    for filename in ("lexicon_lsm.json", "alphabet_lsm.json"):
        raw = json.loads((directory / filename).read_text(encoding="utf-8"))
        source, url = filename, f"{CATALOG_BASE}/{filename}"
        prefix = f"catalog:{filename}:"
        signs = raw.get("senas")
        if signs is None:
            signs = [
                {"termino": letter, "glosa": letter, "categoria": "alfabeto",
                 "descripcion_movimiento": f"Configuración: {item['shape']}; "
                 f"palma: {item['palma']}; dedos: {item['dedos']}."}
                for letter, item in raw["letras"].items()
            ]
        items = (
            (prefix + digest((sign.get("glosa") or sign["termino"]).strip().upper()), [{
                "termino": sign["termino"], "glosa": sign.get("glosa", ""),
                "categoria": sign.get("categoria", ""), "variante_regional": sign.get("variante_regional", ""),
                "descripcion_movimiento": sign.get("descripcion_movimiento", ""),
                "fuente": source, "url_origen": url, "licencia": "MIT (archivo del repositorio)",
                "media_urls": [sign["imagen_url"]] if isinstance(sign.get("imagen_url"), str)
                and sign["imagen_url"].startswith(("https://", "http://")) else [],
            }])
            for sign in signs
        )
        selected = select_items(items, store.checkpoints(prefix), limit, resume)
        for number, batch in enumerate(batches(selected, batch_size), 1):
            added, skipped = store.ingest_batch(batch)
            total += added
            print(f"[{filename} lote {number}] +{added} registros | duplicados: {skipped}", flush=True)
    return total


def _download_pdf(url: str, path: Path) -> None:
    with urlopen(url, timeout=20) as response, path.open("wb") as stream:
        magic = response.read(5)
        if magic != b"%PDF-":
            raise ValueError("La URL no devolvió un PDF.")
        stream.write(magic)
        for block in iter(lambda: response.read(1024 * 1024), b""):
            if stream.tell() + len(block) > MAX_PDF_BYTES:
                raise ValueError("El PDF superó el límite de 128 MiB.")
            stream.write(block)


def _public_url(value: str) -> str:
    parts = urlsplit(value)
    if parts.scheme != "https" or not parts.hostname or parts.username is not None:
        raise argparse.ArgumentTypeError("Usa una URL HTTPS pública sin credenciales.")
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    add_batch_arguments(parser)
    parser.add_argument("--report", type=Path, default=ROOT / "docs" / "corpus_ingestion_summary.json")
    parser.add_argument("--pdf", type=Path, help="PDF local previamente verificado.")
    parser.add_argument("--pdf-url", type=_public_url, help="URL pública oficial de la edición a importar.")
    parser.add_argument("--pdf-license", help="Licencia comprobada del PDF.")
    parser.add_argument("--pdf-output", type=Path, default=PDF_OUTPUT)
    parser.add_argument("--dataset", type=Path, help="Carpeta local de un banco LSM verificado, por clase.")
    parser.add_argument("--dataset-format", choices=("media", "npy-sequences"), default="media")
    parser.add_argument("--dataset-source")
    parser.add_argument("--dataset-url", type=_public_url)
    parser.add_argument("--dataset-license")
    parser.add_argument("--config", type=Path, default=ROOT / "config.yaml")
    args = parser.parse_args(argv)
    if any((args.pdf, args.pdf_url, args.pdf_license)) and not (args.pdf_url and args.pdf_license):
        parser.error("Para importar el PDF se requieren URL oficial y licencia comprobada.")
    if any((args.dataset, args.dataset_source, args.dataset_url, args.dataset_license)) and not all(
        (args.dataset, args.dataset_source, args.dataset_url, args.dataset_license)
    ):
        parser.error("Para importar un dataset se requieren carpeta, fuente, URL y licencia comprobada.")

    store = CorpusStore(args.db)
    options = {"batch_size": args.batch_size, "limit": args.limit, "resume": args.resume}
    total = sync_catalog(store, CATALOG_DIR, **options)
    pdf_report = {
        "fuente": PDF_SOURCE, "url_origen": PDF_CANDIDATE, "estado": "omitido",
        "url_alternativa": "https://www.gob.mx/cms/uploads/attachment/file/200047/DiccioSenas_ManosVoz_ACCSS.pdf",
        "motivo": ("La URL de CONAPRED agotó el tiempo de espera; la copia candidata de gob.mx "
                   "respondió HTTP 404. No se verificó una descarga oficial ni su licencia."),
    }
    if args.pdf_url:
        try:
            with TemporaryDirectory(prefix="voz-lsm-", dir="/tmp") as tmp:
                source_path = args.pdf or Path(tmp) / "manos_con_voz.pdf"
                if args.pdf is None:
                    _download_pdf(args.pdf_url, source_path)
                total += ingest(
                    source_path, store, fuente=PDF_SOURCE, url_origen=args.pdf_url,
                    licencia=args.pdf_license, vigencia="2011", output=args.pdf_output, **options,
                )
            pdf_report = {"fuente": PDF_SOURCE, "url_origen": args.pdf_url,
                          "licencia": args.pdf_license, "estado": "procesado"}
        except (OSError, ValueError):
            parser.error("No se pudo cargar el PDF autorizado; los lotes guardados se conservan.")

    dataset_report = {"estado": "omitido", "motivo": "No se proporcionó un banco local verificado."}
    if args.dataset is not None:
        from recognition.import_external_dataset import count_landmark_sequences

        if args.dataset_format == "npy-sequences":
            classes = count_landmark_sequences(args.dataset, args.dataset_source, store, **options)
        else:
            from app.config import load_config
            from recognition.collector import SampleCollector
            from recognition.import_external_dataset import dataset_counts, import_dataset
            from recognition.profiles import recognition_profile

            config = load_config(args.config)
            profile = recognition_profile(config, "LSM")
            collector = SampleCollector(
                profile["dataset_csv"], profile["dynamic_dataset_csv"],
                canonical_hand=config.get("features", {}).get("canonical_hand", "Right"),
            )
            import_dataset(
                args.dataset, args.dataset_source, collector, store=store,
                models_dir=config.get("perception", {}).get("models_dir", "models/mediapipe"),
                stats_only=True, **options,
            )
            classes = dataset_counts(store, args.dataset_source, collector.canonical_hand)
        dataset_report = {"estado": "procesado", "fuente": args.dataset_source,
                          "url_origen": args.dataset_url, "licencia": args.dataset_license,
                          "clases": classes}
    write_json(args.report, {"corpus": store.counts_by_source(), "diccionario_oficial": pdf_report,
                             "dataset_externo": dataset_report})
    print(f"[LSM] +{total} registros en el corpus | PDF: {pdf_report['estado']} | "
          f"dataset externo: {dataset_report['estado']}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
