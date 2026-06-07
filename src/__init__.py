"""Paket-Initialisierung für das Quellverzeichnis.

Exportiert die wichtigsten Subpakete als `src.*`-Namespace.
"""
from .scraping import *  # noqa: F401,F403
from .processing import *  # noqa: F401,F403
from .vectorstore import *  # noqa: F401,F403

__all__ = ["scraping", "processing", "vectorstore"]
