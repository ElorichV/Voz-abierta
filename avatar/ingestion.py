"""Opciones y utilidades comunes de las cargas locales por lotes."""

import argparse
import hashlib
import json
import os
from itertools import islice
from pathlib import Path
from tempfile import NamedTemporaryFile


def positive_int(value):
    result = int(value)
    if result < 1:
        raise argparse.ArgumentTypeError("Se requiere un entero positivo.")
    return result


def add_batch_arguments(parser, batch_size=25):
    parser.add_argument("--batch-size", type=positive_int, default=batch_size)
    parser.add_argument("--limit", type=positive_int)
    parser.add_argument("--resume", action="store_true", help="Aplica el límite a elementos sin checkpoint.")
    parser.add_argument("--db", type=Path, default=Path("data/corpus_lsm.db"))


def batches(items, batch_size):
    iterator = iter(items)
    while batch := list(islice(iterator, batch_size)):
        yield batch


def select_items(items, seen, limit=None, resume=False):
    if resume:
        items = (item for item in items if item[0] not in seen)
    return (item for item in islice(items, limit) if item[0] not in seen)


def digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def file_digest(path: Path) -> str:
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(block)
    return checksum.hexdigest()


def write_json(path: Path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            json.dump(content, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.close()
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)
