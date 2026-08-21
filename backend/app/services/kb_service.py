from __future__ import annotations

import json
import logging
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

logger = logging.getLogger(__name__)

_EMBED_MODEL_NAME = "all-MiniLM-L6-v2"
_SIMILARITY_THRESHOLD = 0.35  # entries below this score are ignored
_TOP_K = 3

# Module-level lazy singleton — loaded once on first search
_embedder = None


def _get_embedder():
    global _embedder
    if _embedder is None:
        try:
            from sentence_transformers import SentenceTransformer
            _embedder = SentenceTransformer(_EMBED_MODEL_NAME)
            logger.info("Sentence embedder loaded: %s", _EMBED_MODEL_NAME)
        except Exception as exc:
            logger.warning("sentence-transformers unavailable, falling back to keyword search: %s", exc)
            _embedder = False  # False = permanently unavailable, don't retry
    return _embedder if _embedder else None


def _cosine(a: list[float], b: list[float]) -> float:
    va, vb = np.array(a, dtype=np.float32), np.array(b, dtype=np.float32)
    denom = np.linalg.norm(va) * np.linalg.norm(vb)
    return float(np.dot(va, vb) / denom) if denom else 0.0


class KBService:
    """
    Manages a pluggable JSON knowledge base with semantic search.
    Each entry: { id, title, content, added_at, embedding }
    Falls back to keyword search if sentence-transformers is unavailable.
    """

    def __init__(self, kb_path: Path) -> None:
        self._path = kb_path
        self._path.parent.mkdir(parents=True, exist_ok=True)
        if not self._path.exists():
            self._path.write_text("[]", encoding="utf-8")

    # ── persistence ───────────────────────────────────────────────────────────

    def _load(self) -> list[dict]:
        try:
            return json.loads(self._path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return []

    def _save(self, entries: list[dict]) -> None:
        self._path.write_text(json.dumps(entries, indent=2, ensure_ascii=False), encoding="utf-8")

    # ── embeddings ────────────────────────────────────────────────────────────

    def _embed(self, text: str) -> list[float] | None:
        model = _get_embedder()
        if model is None:
            return None
        try:
            return model.encode(text, convert_to_numpy=True).tolist()
        except Exception as exc:
            logger.warning("Embedding failed: %s", exc)
            return None

    def _ensure_embeddings(self, entries: list[dict]) -> tuple[list[dict], bool]:
        """Backfill embeddings for any entry that is missing one. Returns (entries, changed)."""
        changed = False
        for entry in entries:
            if not entry.get("embedding"):
                vec = self._embed(entry["title"] + " " + entry["content"])
                if vec:
                    entry["embedding"] = vec
                    changed = True
        return entries, changed

    # ── CRUD ──────────────────────────────────────────────────────────────────

    def list_entries(self) -> list[dict]:
        # Strip embeddings from API responses — they're large and not useful to the UI
        return [
            {k: v for k, v in e.items() if k != "embedding"}
            for e in self._load()
        ]

    def add_entry(self, title: str, content: str) -> dict:
        entries = self._load()
        embedding = self._embed(title.strip() + " " + content.strip())
        entry: dict = {
            "id": str(uuid.uuid4()),
            "title": title.strip(),
            "content": content.strip(),
            "added_at": datetime.now(timezone.utc).isoformat(),
        }
        if embedding:
            entry["embedding"] = embedding
        entries.append(entry)
        self._save(entries)
        return {k: v for k, v in entry.items() if k != "embedding"}

    def delete_entry(self, entry_id: str) -> bool:
        entries = self._load()
        filtered = [e for e in entries if e["id"] != entry_id]
        if len(filtered) == len(entries):
            return False
        self._save(filtered)
        return True

    # ── search ────────────────────────────────────────────────────────────────

    def search(self, query: str, top_k: int = _TOP_K) -> list[dict]:
        if not query:
            return []

        entries = self._load()
        if not entries:
            return []

        # --- semantic search ---
        query_vec = self._embed(query)
        if query_vec:
            # Backfill any entries added before embeddings were available
            entries, changed = self._ensure_embeddings(entries)
            if changed:
                self._save(entries)

            scored: list[tuple[float, dict]] = []
            for entry in entries:
                if entry.get("embedding"):
                    score = _cosine(query_vec, entry["embedding"])
                    if score >= _SIMILARITY_THRESHOLD:
                        scored.append((score, entry))

            scored.sort(key=lambda x: x[0], reverse=True)
            results = [e for _, e in scored[:top_k]]
            if results:
                logger.info("KB semantic search: %d match(es) for query (top score %.2f)",
                            len(results), scored[0][0] if scored else 0)
                return results

        # --- keyword fallback ---
        logger.info("KB falling back to keyword search")
        tokens = set(re.findall(r"[a-zA-Z0-9]+", query.lower()))
        if not tokens:
            return []

        kw_scored: list[tuple[int, dict]] = []
        for entry in entries:
            haystack = (entry.get("title", "") + " " + entry.get("content", "")).lower()
            score = sum(1 for t in tokens if t in haystack)
            if score > 0:
                kw_scored.append((score, entry))

        kw_scored.sort(key=lambda x: x[0], reverse=True)
        return [e for _, e in kw_scored[:top_k]]

    def build_context(self, query: str) -> str:
        matches = self.search(query)
        if not matches:
            return ""
        parts = ["Relevant knowledge base entries (use these to guide your answer):"]
        for m in matches:
            parts.append(f"\n---\nTitle: {m['title']}\n{m['content']}")
        return "\n".join(parts)
