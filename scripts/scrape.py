"""CLI: Scraping aller Datenquellen (gesetze, urteile).
"""
from __future__ import annotations

import argparse
import asyncio
import logging
import os
from typing import Optional

from tqdm.asyncio import tqdm

from src.scraping.base import AsyncHTTPClient
from src.scraping.gesetze import GesetzeScraper
from src.scraping.openjur import OpenJurScraper

LOG = logging.getLogger("widerspruch.scripts.scrape")
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))


async def main_async(source: str, limit: Optional[int], resume: bool) -> None:
    client = AsyncHTTPClient()
    try:
        if source in ("gesetze", "alle"):
            gs = GesetzeScraper(client)
            await gs.crawl(limit=limit, resume=resume)
        if source in ("urteile", "alle"):
            oj = OpenJurScraper(client)
            await oj.crawl(limit=limit, resume=resume)
    finally:
        await client.close()


def main(argv: Optional[list[str]] = None) -> None:
    p = argparse.ArgumentParser(description="Scrape Quellen für Widerspruch")
    p.add_argument("--source", choices=["gesetze", "urteile", "alle"], default="alle")
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--resume", action="store_true")
    args = p.parse_args(argv)
    asyncio.run(main_async(args.source, args.limit, args.resume))


if __name__ == "__main__":
    main()
