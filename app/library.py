"""
The library: every checked file of an account, kept on the server so all its devices see it.

The app saves each check on the device first (works offline) and uploads it here when there is a connection:
the PDF once (PUT /library/{ref}/pdf) and the saved check (PUT /library/{ref}) whenever it changes.
Another device lists the library and downloads a check when it is opened.
"""
import json
import re
from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import settings
from .db import LibraryItem, User, get_db
from .security import current_user

router = APIRouter()
DB = Annotated[Session, Depends(get_db)]
ME = Annotated[User, Depends(current_user)]
REF = re.compile(r"^[A-Za-z0-9_-]{4,40}$")


def folder(user_id: int) -> Path:
    d = Path(settings.library_dir) / str(user_id)
    d.mkdir(parents=True, exist_ok=True)
    return d


def item(db: Session, user: User, reference: str, must: bool = True) -> LibraryItem | None:
    if not REF.match(reference):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "invalid_input")
    it = db.scalar(select(LibraryItem).where(LibraryItem.user_id == user.id, LibraryItem.reference == reference))
    if must and not it:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not_found")
    return it


def out(it: LibraryItem) -> dict:
    return {"reference": it.reference, "file_name": it.file_name, "pages": it.pages, "errors": it.errors,
            "summary": it.summary or {}, "saved_at": it.saved_at, "has_pdf": bool(it.pdf_size)}


class ItemIn(BaseModel):
    file_name: str = Field(max_length=300)
    pages: int = Field(ge=0, le=100000)
    errors: int = Field(ge=0)
    saved_at: str = Field(max_length=40)
    summary: dict[str, Any] = {}
    check: dict[str, Any]          # the saved check (findings, choices, report state) without the PDF


@router.get("/library")
def list_library(user: ME, db: DB) -> list[dict]:
    rows = db.scalars(select(LibraryItem).where(LibraryItem.user_id == user.id).order_by(LibraryItem.saved_at.desc()))
    return [out(r) for r in rows]


@router.put("/library/{reference}")
def put_item(reference: str, body: ItemIn, user: ME, db: DB) -> dict:
    it = item(db, user, reference, must=False)
    if it and it.saved_at > body.saved_at:
        return {"ok": True, "kept": "server"}          # the server copy is newer (saved on another device)
    if not it:
        it = LibraryItem(user_id=user.id, reference=reference)
        db.add(it)
    it.file_name, it.pages, it.errors, it.saved_at, it.summary = body.file_name, body.pages, body.errors, body.saved_at, body.summary
    (folder(user.id) / f"{reference}.json").write_text(json.dumps(body.check), encoding="utf-8")
    db.commit()
    return {"ok": True, "has_pdf": bool(it.pdf_size)}


@router.put("/library/{reference}/pdf")
async def put_pdf(reference: str, request: Request, user: ME, db: DB) -> dict:
    it = item(db, user, reference)
    data = await request.body()
    if len(data) > settings.library_max_mb * 1024 * 1024:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "too_large")
    if not data.startswith(b"%PDF"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "not_pdf")
    (folder(user.id) / f"{reference}.pdf").write_bytes(data)
    it.pdf_size = len(data)
    db.commit()
    return {"ok": True}


@router.get("/library/{reference}")
def get_item(reference: str, user: ME, db: DB) -> Response:
    item(db, user, reference)
    f = folder(user.id) / f"{reference}.json"
    if not f.exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not_found")
    return Response(f.read_bytes(), media_type="application/json")


@router.get("/library/{reference}/pdf")
def get_pdf(reference: str, user: ME, db: DB) -> FileResponse:
    it = item(db, user, reference)
    f = folder(user.id) / f"{reference}.pdf"
    if not it.pdf_size or not f.exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not_found")
    return FileResponse(f, media_type="application/pdf")


@router.delete("/library/{reference}")
def delete_item(reference: str, user: ME, db: DB) -> dict:
    it = item(db, user, reference, must=False)
    if it:
        db.delete(it)
        db.commit()
    for ext in ("json", "pdf"):
        (folder(user.id) / f"{reference}.{ext}").unlink(missing_ok=True)
    return {"ok": True}

