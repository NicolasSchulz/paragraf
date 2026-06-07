"""CLI: Baut den Vektorindex aus verarbeiteten Chunks.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
from typing import Optional, List

from src.vectorstore.store import VectorStore

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
LOG = logging.getLogger("widerspruch.scripts.build_index")


def main(argv: Optional[list[str]] = None) -> None:
    p = argparse.ArgumentParser(description="Baue Vektorindex für Widerspruch")
    p.add_argument("--processed", default=os.getenv("DATA_PROCESSED_PATH", "./data/processed"))
    args = p.parse_args(argv)

    vs = VectorStore()
    docs: List[dict] = []
    for source in ("gesetze", "urteile"):
        path = os.path.join(args.processed, source, "chunks.jsonl")
        if not os.path.exists(path):
            continue
        with open(path, "r", encoding="utf-8") as fh:
            for line in fh:
                try:
                    docs.append(json.loads(line))
                except Exception:
                    continue

    if not docs:
        LOG.info("Keine Chunks gefunden zum Indexieren.")
        return

    vs.add_documents(docs)
    stats = vs.get_stats()
    LOG.info("Index gebaut: %s", stats)

    # Beispielabfrage
    sample = "Rechte bei Arbeitslosengeld nach SGB II"
    results = vs.similarity_search(sample, k=3)
    LOG.info("Beispielabfrage: %s", sample)
    for r in results:
        LOG.info("Treffer: %s", r.get("metadata"))


if __name__ == "__main__":
    main()
