"""Scraping-Module (verschoben nach `src`)."""
from .gesetze import GesetzeScraper
from .openjur import OpenJurScraper
from .base import AsyncHTTPClient

__all__ = ["AsyncHTTPClient", "GesetzeScraper", "OpenJurScraper"]
