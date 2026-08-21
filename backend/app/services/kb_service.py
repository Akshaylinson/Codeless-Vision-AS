from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path


class KBService:
    """
    Manages a pluggable JSON knowledge base.
    Each entry: { id, title, content, added_at }
    """

    def __init__(self, kb_path: Path) -> None:
        self._path = kb_path
        self._path.parent.mkdir(parents=True, exist_ok=True)
        if not self._path.exists():
            self._path.write_text("[]", encoding="utf-8")

    # ── persistence ──────────────────────────────────────────────────────────

    def _load(self) -> list[dict]:
        try:
            return json.loads(self._path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return []

    def _save(self, entries: list[dict]) -> None:
        self._path.write_text(json.dumps(entries, indent=2, ensure_ascii=False), encoding="utf-8")

    # ── CRUD ─────────────────────────────────────────────────────────────────

    def list_entries(self) -> list[dict]:
        return self._load()

    def add_entry(self, title: str, content: str) -> dict:
        entries = self._load()
        entry = {
            "id": str(uuid.uuid4()),
            "title": title.strip(),
            "content": content.strip(),
            "added_at": datetime.now(timezone.utc).isoformat(),
        }
        entries.append(entry)
        self._save(entries)
        return entry

    def delete_entry(self, entry_id: str) -> bool:
        entries = self._load()
        filtered = [e for e in entries if e["id"] != entry_id]
        if len(filtered) == len(entries):
            return False
        self._save(filtered)
        return True

    # ── search ────────────────────────────────────────────────────────────────

    def search(self, query: str, top_k: int = 3) -> list[dict]:
        """
        Keyword search over title + content.
        Returns up to top_k entries ranked by number of matching tokens.
        """
        if not query:
            return []

        tokens = set(re.findall(r"[a-zA-Z0-9]+", query.lower()))
        if not tokens:
            return []

        scored: list[tuple[int, dict]] = []
        for entry in self._load():
            haystack = (entry.get("title", "") + " " + entry.get("content", "")).lower()
            score = sum(1 for t in tokens if t in haystack)
            if score > 0:
                scored.append((score, entry))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [e for _, e in scored[:top_k]]

    def build_context(self, query: str) -> str:
        """
        Returns a formatted context string to inject into the LLM prompt,
        or empty string if nothing relevant is found.
        """
        matches = self.search(query)
        if not matches:
            return ""

        parts = ["Relevant knowledge base entries (use these to guide your answer):"]
        for m in matches:
            parts.append(f"\n---\nTitle: {m['title']}\n{m['content']}")
        return "\n".join(parts)
