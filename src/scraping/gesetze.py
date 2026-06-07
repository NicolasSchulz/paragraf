"""Scraper für gesetze-im-internet.de.

Lädt die XML-Teilliste, extrahiert Paragraphen und speichert JSONL-Dateien.
"""
from __future__ import annotations

import json
import logging
import os
import re
from typing import Iterable, List, Dict, Optional

from bs4 import BeautifulSoup

from .base import AsyncHTTPClient

LOG = logging.getLogger("widerspruch.scraping.gesetze")
LOG.addHandler(logging.NullHandler())


class GesetzeScraper:
    """Scraper für gesetze-im-internet.de, speichert JSONL pro Gesetz."""

    PRIORITY = ["sgb_2", "sgb_5", "bgb", "wogg", "bafoeg", "bkgg", "sgb_12"]

    def __init__(self, client: AsyncHTTPClient, raw_path: Optional[str] = None) -> None:
        self.client = client
        self.raw_path = raw_path or os.getenv("DATA_RAW_PATH", "./data/raw")
        os.makedirs(os.path.join(self.raw_path, "gesetze"), exist_ok=True)

    async def _fetch_toc(self) -> str:
        url = "https://www.gesetze-im-internet.de/Teilliste.xml"
        return await self.client.fetch_text(url)

    def _parse_toc(self, xml_text: str) -> List[Dict[str, str]]:
        soup = BeautifulSoup(xml_text, "lxml")
        items = []
        for entry in soup.find_all("file"):
            slug = entry.get("name") or entry.text.strip()
            title = entry.get("title") or entry.text.strip()
            if slug:
                items.append({"slug": slug, "title": title})
        return items

    async def crawl(self, limit: Optional[int] = None, resume: bool = True) -> None:
        """Starte den Crawl; speichert JSONL in `data/raw/gesetze/`.

        `limit` begrenzt die Anzahl heruntergeladener Gesetze (für Tests).
        """
        try:
            toc = await self._fetch_toc()
        except Exception:
            LOG.warning("Konnte Teilliste nicht laden; versuche Prioritätsliste")
            toc_items = [{"slug": s, "title": s} for s in self.PRIORITY]
        else:
            toc_items = self._parse_toc(toc)

        # Reorder by priority: bring prioritized slugs to front
        priority_lower = {p.lower() for p in self.PRIORITY}
        ordered: List[Dict[str, str]] = []
        others: List[Dict[str, str]] = []
        for item in toc_items:
            if any(p in item["slug"].lower() for p in priority_lower):
                ordered.append(item)
            else:
                others.append(item)
        all_items = ordered + others

        count = 0
        for item in all_items:
            slug = item["slug"]
            if limit and count >= limit:
                break
            filename = os.path.join(self.raw_path, "gesetze", f"{slug}.jsonl")
            if resume and os.path.exists(filename):
                LOG.info(f"Überspringe bereits vorhandenes Gesetz {slug}")
                continue
            try:
                url = f"https://www.gesetze-im-internet.de/{slug}/index.html"
                text = await self.client.fetch_text(url)
                docs = self._extract_documents(slug, item.get("title", slug), text)
                with open(filename, "w", encoding="utf-8") as fh:
                    for doc in docs:
                        fh.write(json.dumps(doc, ensure_ascii=False) + "\n")
                LOG.info(f"Gespeichert: {filename} ({len(docs)} Einträge)")
                count += 1
            except Exception as exc:
                LOG.warning(f"Fehler beim Verarbeiten von {slug}: {exc}")

    def _extract_documents(self, slug: str, title: str, html: str) -> List[Dict[str, str]]:
        soup = BeautifulSoup(html, "lxml")
        # Versuche Paragraphen/Abschnitte zu finden
        body = soup.find("div", {"class": "body"}) or soup
        texts: List[str] = []
        # Häufig haben Gesetzestexte Absätze in <p>
        for p in body.find_all(["p", "div"]):
            txt = p.get_text(separator=" ", strip=True)
            if txt:
                texts.append(txt)

        if not texts:
            texts = [s.get_text(separator=" ", strip=True) for s in soup.stripped_strings]

        docs: List[Dict[str, str]] = []
        for i, t in enumerate(texts):
            docs.append(
                {
                    "gesetz": slug,
                    "titel": title,
                    "teil_index": i,
                    "text": t,
                }
            )
        return docs
