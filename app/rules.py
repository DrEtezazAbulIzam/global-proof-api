"""
LanguageTool on our own server: thousands of grammar, spelling and punctuation rules written and tested by
linguists (LGPL, run unmodified as a separate service). The app sends the document text when it is online; the
text is checked in memory and never stored or logged.
"""
from __future__ import annotations

import json
import logging
import urllib.parse
import urllib.request
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from .config import settings
from .db import User
from .security import current_user

log = logging.getLogger("global-proof.rules")
router = APIRouter(prefix="/rules", tags=["rules"])

LANG = {"us": "en-US", "uk": "en-GB", "ca": "en-CA", "au": "en-AU"}
CHUNK = 20000
# typography taste (quote shapes, dashes, spaces) and style opinions are not errors in a proofreading report
DISABLED_CATEGORIES = "TYPOGRAPHY,STYLE,REDUNDANCY,PLAIN_ENGLISH,WIKIPEDIA,REPETITIONS_STYLE"


class RulesIn(BaseModel):
    text: str = Field(max_length=600_000)
    dialect: str = Field("us", max_length=4)


def _chunks(text: str) -> list[tuple[int, str]]:
    """Pieces of at most CHUNK characters, cut at paragraph (else line, else sentence) ends."""
    out, at = [], 0
    while at < len(text):
        end = min(len(text), at + CHUNK)
        if end < len(text):
            for sep in ("\n\n", "\n", ". "):
                k = text.rfind(sep, at + CHUNK // 2, end)
                if k > 0:
                    end = k + len(sep)
                    break
        out.append((at, text[at:end]))
        at = end
    return out


def _call(piece: str, lang: str) -> list[dict]:
    data = urllib.parse.urlencode({"text": piece, "language": lang, "disabledCategories": DISABLED_CATEGORIES,
                                   "level": "default"}).encode()
    req = urllib.request.Request(f"{settings.languagetool_url}/v2/check", data=data,
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=120) as r:  # noqa: S310 (internal URL)
        return json.loads(r.read().decode()).get("matches", [])


@router.get("/health")
def health() -> dict:
    try:
        _call("This is a test.", "en-US")
        return {"available": True}
    except Exception as e:  # noqa: BLE001 - the kind of failure, for whoever looks after the server (no text, no data)
        return {"available": False, "reason": type(e).__name__, "detail": str(getattr(e, "reason", e))[:120],
                "url": settings.languagetool_url}


@router.post("/check")
def check(body: RulesIn, user: Annotated[User, Depends(current_user)]) -> dict:
    lang = LANG.get(body.dialect, "en-US")
    matches = []
    try:
        for at, piece in _chunks(body.text):
            for m in _call(piece, lang):
                rule = m.get("rule") or {}
                matches.append({
                    "offset": at + int(m.get("offset", 0)),
                    "length": int(m.get("length", 0)),
                    "replacements": [r.get("value", "") for r in (m.get("replacements") or [])[:3]],
                    "rule": str(rule.get("id", ""))[:80],
                    "category": str((rule.get("category") or {}).get("id", ""))[:40],
                    "issue": str(rule.get("issueType", ""))[:40],
                    "message": str(m.get("message", ""))[:300],
                })
    except Exception:  # noqa: BLE001 - the device results stand on their own
        log.warning("languagetool unavailable")
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "rules_unavailable") from None
    return {"matches": matches}
