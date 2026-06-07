"""Teilt Dokumente in RAG-kompatible Chunks auf.
"""
from __future__ import annotations

import logging
import re
from typing import List, Dict

LOG = logging.getLogger("widerspruch.processing.chunker")
LOG.addHandler(logging.NullHandler())


class Chunker:
    """Erzeugt Chunks mit konfigurierbarer Größe/Overlap (in approximierten Tokens/Wörtern)."""

    def __init__(self, chunk_size: int = 800, overlap: int = 100) -> None:
        self.chunk_size = chunk_size
        self.overlap = overlap

    def _word_chunks(self, words: List[str]) -> List[str]:
        chunks: List[str] = []
        i = 0
        n = len(words)
        while i < n:
            end = min(i + self.chunk_size, n)
            chunk = " ".join(words[i:end])
            chunks.append(chunk)
            i = end - self.overlap
            if i <= 0:
                i = end
        return chunks

    def chunk_document(self, doc: Dict[str, str]) -> List[Dict[str, str]]:
        """Erstellt Chunks aus `doc` und kopiert Metadaten in jeden Chunk.

        Gesetzestexte werden an §-Abschnitten getrennt, Urteile an Überschriften.
        """
        text = doc.get("text", "")
        if not text:
            return []
        # Spezielle Regeln
        if "gesetz" in doc or re.search(r"§\s*\d+", text):
            # split at paragraph markers
            parts = re.split(r"(?=\n§\s*\d+)|(?=§\s*\d+)", text)
            chunks: List[Dict[str, str]] = []
            for p in parts:
                words = p.split()
                for c in self._word_chunks(words):
                    chunk = {**doc, "chunk_text": c}
                    chunks.append(chunk)
            return chunks

        # Urteile: split bei Schlüsselwörtern
        splits = re.split(r"(Tatbestand|Entscheidungsgründe|Tenor)", text, flags=re.IGNORECASE)
        if len(splits) > 1:
            chunks = []
            for s in splits:
                if not s.strip():
                    continue
                words = s.split()
                for c in self._word_chunks(words):
                    chunks.append({**doc, "chunk_text": c})
            return chunks

        # Default: word-based chunking
        words = text.split()
        return [{**doc, "chunk_text": c} for c in self._word_chunks(words)]
