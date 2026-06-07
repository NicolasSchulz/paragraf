"""CLI: Verarbeitungs-Pipeline (cleaner -> deduplicator -> chunker -> metadata).
"""
from __future__ import annotations

import argparse
import json
import logging
import os
from typing import Optional, List

from src.processing.cleaner import Cleaner
from src.processing.deduplicator import Deduplicator
from src.processing.chunker import Chunker
from src.processing.metadata import MetadataExtractor

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
LOG = logging.getLogger("widerspruch.scripts.process")


def process_source(raw_dir: str, processed_dir: str, source: str) -> None:
    cleaner = Cleaner()
    dedup = Deduplicator()
    chunker = Chunker()
    meta = MetadataExtractor()

    src_dir = os.path.join(raw_dir, "gesetze" if source == "gesetze" else "urteile")
    out_dir = os.path.join(processed_dir, source)
    os.makedirs(out_dir, exist_ok=True)

    all_docs = []
    for fname in os.listdir(src_dir) if os.path.exists(src_dir) else []:
        path = os.path.join(src_dir, fname)
        with open(path, "r", encoding="utf-8") as fh:
            for line in fh:
                try:
                    doc = json.loads(line)
                except Exception:
                    continue
                raw_text = doc.get("text") or doc.get("titel") or ""
                cleaned = cleaner.clean(raw_text)
                if not cleaned:
                    continue
                doc["text"] = cleaned
                all_docs.append(doc)

    unique, stats = dedup.deduplicate(all_docs)
    LOG.info("Verarbeitungs-Deduplikation: %s", stats)

    chunked: List[dict] = []
    idx = 0
    for d in unique:
        chunks = chunker.chunk_document(d)
        for c in chunks:
            c["id"] = f"doc_{idx}"
            # Metadaten ergänzen
            c["paragraphs"] = meta.extract_paragraphs(c.get("chunk_text", ""))
            c["rechtsgebiet"] = meta.classify_rechtsgebiet(c.get("chunk_text", ""))
            chunked.append(c)
            idx += 1

    # Schreibe alle Chunks nach JSONL
    out_file = os.path.join(out_dir, "chunks.jsonl")
    with open(out_file, "w", encoding="utf-8") as fh:
        for c in chunked:
            fh.write(json.dumps(c, ensure_ascii=False) + "\n")

    LOG.info("Verarbeitung abgeschlossen: %d Chunks geschrieben nach %s", len(chunked), out_file)


def main(argv: Optional[list[str]] = None) -> None:
    p = argparse.ArgumentParser(description="Verarbeitungspipeline für Widerspruch")
    p.add_argument("--source", choices=["gesetze", "urteile", "alle"], default="alle")
    args = p.parse_args(argv)

    raw = os.getenv("DATA_RAW_PATH", "./data/raw")
    processed = os.getenv("DATA_PROCESSED_PATH", "./data/processed")
    os.makedirs(processed, exist_ok=True)

    if args.source in ("gesetze", "alle"):
        process_source(raw, processed, "gesetze")
    if args.source in ("urteile", "alle"):
        process_source(raw, processed, "urteile")


if __name__ == "__main__":
    main()
