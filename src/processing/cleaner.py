"""Reinigt Dokumente: HTML entfernen, §-Normalisierung, Encoding-Fixes.
"""
from __future__ import annotations

import logging
import re
from typing import Optional

from bs4 import BeautifulSoup

LOG = logging.getLogger("widerspruch.processing.cleaner")
LOG.addHandler(logging.NullHandler())


class Cleaner:
    """Bereitstellt Textbereinigung für Rohdokumente.

    Methoden sind idempotent und auf Deutsch kommentiert.
    """

    MIN_WORDS = 150

    def __init__(self) -> None:
        pass

    def clean_html(self, html: str) -> str:
        """Entfernt HTML-Tags und gibt sauberen Text zurück."""
        soup = BeautifulSoup(html, "lxml")
        for script in soup(["script", "style"]):
            script.decompose()
        text = soup.get_text(separator="\n")
        return text

    def fix_encoding(self, text: str) -> str:
        """Versucht typische CP1252/latin-1 Probleme zu beheben."""
        # Falls bereits ein str, wir versuchen Ersetzungen bekannter Steuerzeichen
        replacements = {
            "\u2013": "-",
            "\u2014": "-",
            "\u2018": "'",
            "\u2019": "'",
            "\u201c": '"',
            "\u201d": '"',
        }
        for k, v in replacements.items():
            text = text.replace(k, v)
        return text

    def normalize_paragraph_refs(self, text: str) -> str:
        """Normalisiert §-Referenzen: '§12 Abs.1' -> '§ 12 Abs. 1'."""
        # § gesetzt, dann Ziffern, optional Abs./Nr.
        text = re.sub(r"§\s*([0-9]+)\s*[,\.]?\s*Abs\.?\s*\.?\s*([0-9]+)", r"§ \1 Abs. \2", text)
        text = re.sub(r"§\s*([0-9]+)", r"§ \1", text)
        text = re.sub(r"Abs\.?\s*([0-9]+)", r"Abs. \1", text)
        return text

    def normalize_whitespace(self, text: str) -> str:
        """Konsolidiert Leerzeilen und Whitespace."""
        # Ersetze mehrere Leerzeilen durch zwei
        text = re.sub(r"\r\n", "\n", text)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = text.strip()
        return text

    def clean(self, raw: str) -> Optional[str]:
        """Komplettreinigung: HTML entfernen, Encodings, §-Normalization, Filterung.

        Gibt `None` zurück, wenn Dokument zu kurz ist.
        """
        if not raw:
            return None
        text = self.clean_html(raw)
        text = self.fix_encoding(text)
        text = self.normalize_paragraph_refs(text)
        text = self.normalize_whitespace(text)
        # Wortanzahl
        words = [w for w in text.split() if w.strip()]
        if len(words) < self.MIN_WORDS:
            LOG.info("Dokument gefiltert: weniger als %d Wörter", self.MIN_WORDS)
            return None
        return text
