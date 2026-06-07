"""Duplikaterkennung mittels SimHash.
"""
from __future__ import annotations

import logging
from typing import List, Dict, Tuple

from simhash import Simhash

LOG = logging.getLogger("widerspruch.processing.deduplicator")
LOG.addHandler(logging.NullHandler())


class Deduplicator:
    """Deduplicator mit 64-bit SimHash und Hamming-Distanz < 3 als Duplikat."""

    def __init__(self) -> None:
        pass

    @staticmethod
    def _hamming(a: int, b: int) -> int:
        x = a ^ b
        return x.bit_count()

    def deduplicate(self, docs: List[Dict[str, str]]) -> Tuple[List[Dict[str, str]], Dict[str, int]]:
        """Entfernt Duplikate aus `docs` und liefert (unique_docs, stats)."""
        seen: List[int] = []
        unique: List[Dict[str, str]] = []
        total = len(docs)
        duplicates = 0
        for d in docs:
            text = d.get("text") or d.get("titel") or ""
            h = Simhash(text).value
            is_dup = False
            for s in seen:
                if self._hamming(h, s) < 3:
                    is_dup = True
                    duplicates += 1
                    break
            if not is_dup:
                seen.append(h)
                unique.append(d)
        stats = {"total": total, "duplicates": duplicates, "unique": len(unique)}
        LOG.info("Dedup-Statistik: %s", stats)
        return unique, stats
