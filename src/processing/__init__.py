"""Processing-Pipeline (verschoben nach `src`)."""
from .cleaner import Cleaner
from .deduplicator import Deduplicator
from .chunker import Chunker
from .metadata import MetadataExtractor

__all__ = ["Cleaner", "Deduplicator", "Chunker", "MetadataExtractor"]
