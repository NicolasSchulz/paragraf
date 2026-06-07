"""ChromaDB-Wrapper mit SentenceTransformer-Embeddings.
"""
from __future__ import annotations

import logging
import os
from typing import List, Dict, Optional

from sentence_transformers import SentenceTransformer

import chromadb
from chromadb.config import Settings

LOG = logging.getLogger("widerspruch.vectorstore.store")
LOG.addHandler(logging.NullHandler())


class VectorStore:
    """Einfacher ChromaDB-Wrapper mit Batch-Insert und Similarity-Search.

    Persistenter Speicher wird über `CHROMADB_PATH` konfiguriert.
    """

    def __init__(self, persist_path: Optional[str] = None, model_name: str = "paraphrase-multilingual-mpnet-base-v2") -> None:
        self.persist_path = persist_path or os.getenv("CHROMADB_PATH", "./data/chromadb")
        os.makedirs(self.persist_path, exist_ok=True)
        settings = Settings(persist_directory=self.persist_path)
        self.client = chromadb.Client(settings)
        self.collection = self.client.get_or_create_collection("widerspruch")
        self.embedder = SentenceTransformer(model_name)

    def _embed_batch(self, texts: List[str]) -> List[List[float]]:
        return self.embedder.encode(texts, convert_to_numpy=False).tolist()

    def add_documents(self, docs: List[Dict], batch_size: int = 500) -> None:
        """Fügt Dokumente zur ChromaDB-Collection hinzu.

        `docs` sind Dicts und müssen mindestens `id` und `chunk_text` enthalten.
        """
        items = docs
        for i in range(0, len(items), batch_size):
            batch = items[i : i + batch_size]
            ids = [str(d.get("id", f"doc_{i}_{j}")) for j, d in enumerate(batch)]
            texts = [d.get("chunk_text", "") for d in batch]
            metadatas = [{k: v for k, v in d.items() if k != "chunk_text"} for d in batch]
            embeddings = self._embed_batch(texts)
            self.collection.add(ids=ids, embeddings=embeddings, metadatas=metadatas, documents=texts)
        self.client.persist()

    def similarity_search(self, query: str, k: int = 5) -> List[Dict]:
        emb = self.embedder.encode([query], convert_to_numpy=False).tolist()[0]
        results = self.collection.query(query_embeddings=[emb], n_results=k)
        docs = []
        for idx, doc in enumerate(results.get("documents", [[]])[0]):
            docs.append({
                "document": doc,
                "metadata": results.get("metadatas", [[]])[0][idx],
            })
        return docs

    def get_stats(self) -> Dict[str, int]:
        return {"count": self.collection.count()} if hasattr(self.collection, "count") else {"count": 0}
