"""Tests für Scraping-Module (lokale Extraktionsfunktionen ohne Netzwerk)."""
from __future__ import annotations

from src.scraping.gesetze import GesetzeScraper
from src.scraping.openjur import OpenJurScraper


def test_gesetze_extract():
    gs = GesetzeScraper(client=None)
    html = "<html><body><p>§1 Erstes</p><p>§2 Zweites</p></body></html>"
    docs = gs._extract_documents("bgb", "Bürgerliches Gesetzbuch", html)
    assert isinstance(docs, list)
    assert any("§1" in d.get("text", "") or "§ 1" in d.get("text", "") for d in docs)


def test_openjur_extract():
    oj = OpenJurScraper(client=None)
    html = "<html><body><h1>VG Muster</h1><p>Aktenzeichen: 1 A 2/23</p><p>Der Tenor lautet...</p></body></html>"
    doc = oj._extract_judgement(html)
    assert doc is not None
    assert "aktenzeichen" in doc
