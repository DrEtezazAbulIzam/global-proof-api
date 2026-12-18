"""
The structure of a scientific PDF, read by GROBID (https://github.com/grobidOrg/grobid, Apache-2.0).

The app sends the PDF; GROBID finds the paragraphs of prose and, apart from them, author names, affiliations,
references, captions, formulas and notes, each with its boxes on the pages. The app then proofreads only the prose:
names, addresses and reference lists are never "corrected", without rules written for each case.
"""
import uuid
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from .config import settings
from .db import User
from .security import current_user

router = APIRouter(prefix="/zones", tags=["structure"])
ME = Annotated[User, Depends(current_user)]
TEI = "{http://www.tei-c.org/ns/1.0}"
# boxes asked for: prose (p), and what is never proofread inside or around it
COORDS = ["p", "persName", "affiliation", "biblStruct", "figure", "formula", "ref", "note", "title", "head"]
SKIP = {"persName", "affiliation", "biblStruct", "figure", "formula", "ref", "note"}


def boxes(coords: str) -> list[dict]:
    """GROBID's coords: "page,x,y,w,h;page,x,y,w,h…" in PDF points, origin at the top left of the page."""
    out = []
    for part in (coords or "").split(";"):
        bits = part.split(",")
        if len(bits) < 5:
            continue
        try:
            pg, x, y, w, h = int(float(bits[0])), *(float(b) for b in bits[1:5])
        except ValueError:
            continue
        out.append({"page": pg, "x": round(x, 2), "y": round(y, 2), "w": round(w, 2), "h": round(h, 2)})
    return out


def parse(tei: str) -> dict:
    """{prose: [box], skip: [box]} from GROBID's TEI."""
    root = ET.fromstring(tei)
    prose, skip = [], []
    for el in root.iter():
        tag = el.tag.replace(TEI, "")
        c = el.get("coords")
        if not c:
            continue
        if tag == "p":
            prose += boxes(c)
        elif tag in SKIP:
            skip += boxes(c)
    return {"prose": prose, "skip": skip}


def grobid(pdf: bytes) -> str:
    """Multipart call to GROBID's full-text service (stdlib only)."""
    b = uuid.uuid4().hex
    parts = [f'--{b}\r\nContent-Disposition: form-data; name="input"; filename="file.pdf"\r\nContent-Type: application/pdf\r\n\r\n'.encode() + pdf + b"\r\n"]
    for c in COORDS:
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="teiCoordinates"\r\n\r\n{c}\r\n'.encode())
    parts.append(f'--{b}\r\nContent-Disposition: form-data; name="consolidateHeader"\r\n\r\n0\r\n'.encode())
    parts.append(f'--{b}\r\nContent-Disposition: form-data; name="consolidateCitations"\r\n\r\n0\r\n--{b}--\r\n'.encode())
    req = urllib.request.Request(f"{settings.grobid_url}/api/processFulltextDocument", data=b"".join(parts),
                                 headers={"Content-Type": f"multipart/form-data; boundary={b}", "Accept": "application/xml"})
    with urllib.request.urlopen(req, timeout=120) as r:  # noqa: S310 (internal URL)
        return r.read().decode("utf-8", "replace")


@router.get("/health")
def health() -> dict:
    try:
        with urllib.request.urlopen(f"{settings.grobid_url}/api/isalive", timeout=5) as r:  # noqa: S310
            return {"available": r.read().decode().strip().lower() == "true"}
    except (urllib.error.URLError, OSError):
        return {"available": False}


@router.post("")
async def zones(request: Request, user: ME) -> dict:
    pdf = await request.body()
    if not pdf.startswith(b"%PDF"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "not_pdf")
    if len(pdf) > settings.library_max_mb * 1024 * 1024:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "too_large")
    try:
        return parse(grobid(pdf))
    except (urllib.error.URLError, OSError, ET.ParseError):
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "structure_unavailable") from None
