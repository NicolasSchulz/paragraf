"""Asynchrone HTTP-Grundlagen: Client, Rate-Limit, Backoff, robots.txt.

Enthält `AsyncHTTPClient` mit deutschsprachigen Logs und Retry/Rate-Limit.
"""
from __future__ import annotations

import asyncio
import logging
import time
from typing import Dict, Optional
from urllib.parse import urlparse
from urllib import robotparser

import httpx
import os

LOG = logging.getLogger("widerspruch.scraping.base")
LOG.addHandler(logging.NullHandler())


class AsyncHTTPClient:
    """Asynchroner HTTP-Client mit Exponential-Backoff und Domain-Rate-Limit.

    Maximal 1 Request pro Sekunde und Domain (konfigurierbar über ENV).
    Überprüft robots.txt vor Anfragen.
    """

    def __init__(self, user_agent: Optional[str] = None, max_retries: int = 3) -> None:
        self._client = httpx.AsyncClient(timeout=30.0)
        self._locks: Dict[str, asyncio.Lock] = {}
        self._last_request: Dict[str, float] = {}
        self._robots: Dict[str, robotparser.RobotFileParser] = {}
        self.user_agent = user_agent or (
            "WiderspruchBot/0.1 (+https://github.com/widerspruch)"
        )
        self.max_retries = max_retries
        self.rate_limit_seconds = float(os.getenv("SCRAPING_DELAY_SECONDS", "1.0"))

    async def _ensure_domain_lock(self, domain: str) -> asyncio.Lock:
        if domain not in self._locks:
            self._locks[domain] = asyncio.Lock()
        return self._locks[domain]

    async def _get_robots(self, domain: str) -> robotparser.RobotFileParser:
        if domain in self._robots:
            return self._robots[domain]
        parser = robotparser.RobotFileParser()
        robots_url = f"https://{domain}/robots.txt"
        try:
            resp = await self._client.get(robots_url, headers={"User-Agent": self.user_agent})
            if resp.status_code == 200 and resp.text:
                parser.parse(resp.text.splitlines())
            else:
                parser.parse([])
        except Exception:
            parser.parse([])
        self._robots[domain] = parser
        return parser

    async def fetch(self, url: str, method: str = "GET", **kwargs) -> httpx.Response:
        """Führt eine Anfrage mit Retry, Backoff und Domain-Rate-Limit aus.

        Wirft eine `httpx.HTTPError` bei dauerhaften Fehlern.
        """
        parsed = urlparse(url)
        domain = parsed.netloc
        parser = await self._get_robots(domain)
        if not parser.can_fetch(self.user_agent, url):
            msg = f"Zugriff durch robots.txt verboten für {url}"
            LOG.warning(msg)
            raise PermissionError(msg)

        lock = await self._ensure_domain_lock(domain)
        async with lock:
            # Rate limiting pro Domain
            last = self._last_request.get(domain, 0.0)
            wait = self.rate_limit_seconds - (time.time() - last)
            if wait > 0:
                LOG.debug(f"Warte {wait:.2f}s für Domain {domain} (Rate-Limit)")
                await asyncio.sleep(wait)

            backoff = 1.0
            attempt = 0
            while attempt < self.max_retries:
                try:
                    headers = kwargs.pop("headers", {})
                    headers.setdefault("User-Agent", self.user_agent)
                    resp = await self._client.request(method, url, headers=headers, **kwargs)
                    self._last_request[domain] = time.time()
                    resp.raise_for_status()
                    LOG.debug(f"Erfolgreich: {method} {url} ({resp.status_code})")
                    return resp
                except (httpx.HTTPError, httpx.ReadTimeout) as exc:
                    attempt += 1
                    if attempt >= self.max_retries:
                        LOG.error(f"Fehler beim Abruf {url}: {exc}")
                        raise
                    LOG.warning(f"Fehler beim Abruf {url}, Versuch {attempt}/{self.max_retries}: {exc}")
                    await asyncio.sleep(backoff)
                    backoff *= 2.0

    async def fetch_text(self, url: str, **kwargs) -> str:
        """Hilfsfunktion, die Text zurückgibt."""
        resp = await self.fetch(url, **kwargs)
        return resp.text

    async def close(self) -> None:
        """Schließt den internen HTTP-Client."""
        await self._client.aclose()
