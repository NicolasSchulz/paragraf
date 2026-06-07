"""Tests für Processing-Module: Cleaner, Deduplicator, Chunker, Metadata."""
from __future__ import annotations

from src.processing.cleaner import Cleaner
from src.processing.deduplicator import Deduplicator
from src.processing.chunker import Chunker
from src.processing.metadata import MetadataExtractor


def test_cleaner_basic():
    c = Cleaner()
    html = "<html><body><h1>Test</h1><p>§12 Abs.1 Dies ist ein Test.</p>" + (" Wort" * 200) + "</body></html>"
    cleaned = c.clean(html)
    assert cleaned is not None
    assert "§ 12 Abs. 1" in cleaned or "§ 12" in cleaned


def test_deduplicator():
    d = Deduplicator()
    docs = [{"text": "Das ist ein Text"}, {"text": "Das ist ein Text"}, {"text": "Ein anderer Text anders"}]
    unique, stats = d.deduplicate(docs)
    assert stats["total"] == 3
    assert stats["unique"] >= 1


def test_chunker_and_metadata():
    chunker = Chunker(chunk_size=10, overlap=2)
    meta = MetadataExtractor()
    doc = {"text": "Tatbestand:\nDies ist ein Test. Entscheidungsgründe:\nMehr Text hier." + (" Wort" * 100)}
    chunks = chunker.chunk_document(doc)
    assert len(chunks) > 0
    paragraphs = meta.extract_paragraphs("§ 12 Abs. 1 und § 5")
    assert "§ 12 Abs. 1" in paragraphs or "§ 12" in paragraphs
