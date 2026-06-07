"""Metadaten-Extraktion: §-Referenzen, Rechtsgebiet, Gerichtstyp, Datum.
"""
from __future__ import annotations

import logging
import re
from datetime import datetime
from typing import List, Dict, Optional

LOG = logging.getLogger("widerspruch.processing.metadata")
LOG.addHandler(logging.NullHandler())


class MetadataExtractor:
    """Extrahiert Paragraphen, klassifiziert Rechtsgebiet und normalisiert Daten."""

    def __init__(self) -> None:
        # Einfache Stichwörter zur Klassifikation
        self.mapping = {
            "Sozialrecht": ["SGB", "Rente", "Sozial"],
            "Mietrecht": ["Miet", "Mieter", "Vermieter"],
            "Steuerrecht": ["Steuer", "Finanzamt", "ESt"],
            "Verwaltungsrecht": ["Verwaltung", "Bescheid", "VG", "OVG"],
        }

    def extract_paragraphs(self, text: str) -> List[str]:
        """Führt Regex-Extraktion aller §-Referenzen durch."""
        refs = re.findall(r"§\s*\d+(?:\s*Abs\.\s*\d+)?", text)
        unique = []
        for r in refs:
            if r not in unique:
                unique.append(r)
        return unique

    def classify_rechtsgebiet(self, text: str) -> str:
        """Klassifiziert das Rechtsgebiet anhand von Schlüsselwörtern."""
        t = text.lower()
        for key, kws in self.mapping.items():
            for kw in kws:
                if kw.lower() in t:
                    return key
        return "Sonstiges"

    def classify_gericht(self, name: str) -> str:
        """Klassifiziert Gerichtstyp aus Gerichtsname."""
        name_up = (name or "").upper()
        if "VG" in name_up or "VERWALT" in name_up:
            return "Verwaltungsgericht"
        if "SG" in name_up or "SOZ" in name_up:
            return "Sozialgericht"
        if "OGV" in name_up or "OVG" in name_up:
            return "Oberverwaltungsgericht"
        return "Sonstiges"

    def normalize_date(self, raw: str) -> Optional[str]:
        """Versucht, Datum in ISO 8601 zu normalisieren (dd.mm.yyyy -> yyyy-mm-dd)."""
        if not raw:
            return None
        raw = raw.strip()
        # ISO
        try:
            dt = datetime.fromisoformat(raw)
            return dt.date().isoformat()
        except Exception:
            pass
        m = re.match(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", raw)
        if m:
            d, mo, y = m.groups()
            try:
                dt = datetime(int(y), int(mo), int(d))
                return dt.date().isoformat()
            except Exception:
                return None
        LOG.debug("Datum konnte nicht normalisiert werden: %s", raw)
        return None
