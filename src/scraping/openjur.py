"""Scraper für openjur.de.

Durchsucht Urteile nach Gerichtstyp und speichert JSONL-Dateien.
"""
from __future__ import annotations

import json
import logging
import os
import re
import asyncio
from typing import List, Dict, Optional

from bs4 import BeautifulSoup

from .base import AsyncHTTPClient

LOG = logging.getLogger("widerspruch.scraping.openjur")
LOG.addHandler(logging.NullHandler())


class OpenJurScraper:
    """Scraper für openjur.de. Fokussiert auf VG/SG/LSG/OVG.

    Hält sich an `OPENJUR_MAX_RPM` (Requests per Minute) aus ENV.
    """

    TARGETS = ["VG", "SG", "LSG", "OVG"]

    def __init__(self, client: AsyncHTTPClient, raw_path: Optional[str] = None) -> None:
        self.client = client
        self.raw_path = raw_path or os.getenv("DATA_RAW_PATH", "./data/raw")
        self.max_rpm = int(os.getenv("OPENJUR_MAX_RPM", "30"))
        os.makedirs(os.path.join(self.raw_path, "urteile"), exist_ok=True)

    async def crawl(self, limit: Optional[int] = None, resume: bool = True) -> None:
        """Durchsucht OpenJur nach den Gerichtstypen und speichert JSONL per Typ."""
        tasks = []
        for typ in self.TARGETS:
            tasks.append(self._crawl_for_type(typ, limit=limit, resume=resume))
        await asyncio.gather(*tasks)

    async def _crawl_for_type(self, court_type: str, limit: Optional[int], resume: bool) -> None:
        filename = os.path.join(self.raw_path, "urteile", f"{court_type}.jsonl")
        if resume and os.path.exists(filename):
            LOG.info(f"Überspringe vorhandene Datei {filename}")
            return

        results: List[Dict[str, str]] = []
        # Einfacher Such-URL Aufbau: openjur.de u.a. Parameter q
        base_search = f"https://openjur.de/simple.php?tx_openjursearch[search]={court_type}"
        try:
            html = await self.client.fetch_text(base_search)
        except Exception as exc:
            LOG.warning(f"Suche für {court_type} fehlgeschlagen: {exc}")
            html = ""

        soup = BeautifulSoup(html, "lxml")
        links = []
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if "openjur.de" in href and href not in links:
                links.append(href)

        # Beschränke Links
        if limit:
            links = links[:limit]

        delay = 60.0 / max(1, self.max_rpm)
        for link in links:
            try:
                page = await self.client.fetch_text(link)
                doc = self._extract_judgement(page)
                if doc:
                    results.append(doc)
                await asyncio.sleep(delay)
            except Exception as exc:
                LOG.warning(f"Fehler beim Abruf von {link}: {exc}")

        # Schreibe JSONL
        with open(filename, "w", encoding="utf-8") as fh:
            for r in results:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        LOG.info(f"Gespeichert {filename} mit {len(results)} Urteilen")

    def _extract_judgement(self, html: str) -> Optional[Dict[str, str]]:
        soup = BeautifulSoup(html, "lxml")
        # Suche Metadaten
        title = soup.find("h1")
        title_text = title.get_text(strip=True) if title else ""
        meta = {
            "gericht": "",
            "datum": "",
            "aktenzeichen": "",
            "normen": [],
            "leitsatz": "",
            "text": "",
        }
        # Datum
        date_match = re.search(r"(\d{1,2}\.\d{1,2}\.\d{4})", html)
        if date_match:
            meta["datum"] = date_match.group(1)

        # Aktenzeichen
        az = re.search(r"Aktenzeichen[:\s]*([A-Za-z0-9\-\/\.]+)", html)
        if az:
            meta["aktenzeichen"] = az.group(1)

        # Normen: einfache §-Funde
        normen = set(re.findall(r"§\s*\d+[a-zA-Z0-9\s\.]*", html))
        if normen:
            meta["normen"] = list(normen)

        # Leitsatz: oft in <p class="lead">
        lead = soup.find(attrs={"class": re.compile(r"lead|leitsatz|summary")})
        if lead:
            meta["leitsatz"] = lead.get_text(separator=" ", strip=True)

        # Volltext: pragmatisch alle <p>
        texts = [p.get_text(separator=" ", strip=True) for p in soup.find_all("p")]
        meta["text"] = "\n\n".join(t for t in texts if t)
        if not meta["text"] and title_text:
            meta["text"] = title_text

        # Gerichtstyp aus title versuchen
        for t in ["VG", "SG", "LSG", "OVG"]:
            if t in title_text.upper():
                meta["gericht"] = t
                break

        # Minimale Güteprüfung
        if not meta["text"]:
            return None
        return meta
