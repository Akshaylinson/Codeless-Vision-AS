from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ..core.config import get_settings
from ..services.kb_service import KBService

router = APIRouter(prefix="/api/v1/kb", tags=["knowledge-base"])


def _get_kb() -> KBService:
    return KBService(get_settings().kb_file_path)


class KBEntryIn(BaseModel):
    title: str
    content: str


@router.get("")
def list_kb() -> list[dict]:
    return _get_kb().list_entries()


@router.post("", status_code=201)
def add_kb(body: KBEntryIn) -> dict:
    if not body.title.strip() or not body.content.strip():
        raise HTTPException(status_code=422, detail="title and content are required.")
    return _get_kb().add_entry(body.title, body.content)


@router.delete("/{entry_id}", status_code=204)
def delete_kb(entry_id: str) -> None:
    if not _get_kb().delete_entry(entry_id):
        raise HTTPException(status_code=404, detail="Entry not found.")
