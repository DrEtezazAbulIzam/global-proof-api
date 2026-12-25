"""Word files (.docx, .doc) to PDF, so a Word file gets the whole experience of a PDF in the app.

The app sends the file as it is; LibreOffice (Writer, headless, inside this container) lays it out with fonts
metrically compatible with Word's (Carlito = Calibri, Caladea = Cambria, Liberation = Times/Arial/Courier) and the
PDF comes back. Each call has its own temporary folder and LibreOffice profile (parallel calls never share one),
at most one conversion runs per API process (the API runs 2), and everything is deleted afterwards."""
from __future__ import annotations

import io
import logging
import os
import shutil
import signal
import subprocess
import tempfile
import threading
import zipfile
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from starlette.concurrency import run_in_threadpool

from .config import settings
from .db import User
from .security import current_user

log = logging.getLogger("globalproof.convert")
router = APIRouter(prefix="/convert", tags=["convert"])
ME = Annotated[User, Depends(current_user)]

SOFFICE = os.environ.get("SOFFICE", "") or shutil.which("soffice") or shutil.which("libreoffice") or "/usr/bin/soffice"
TIMEOUT_S = int(os.environ.get("CONVERT_TIMEOUT", "90"))
WAIT_S = int(os.environ.get("CONVERT_WAIT", "120"))     # how long a call waits for a free converter
_slots = threading.BoundedSemaphore(max(1, int(os.environ.get("CONVERT_JOBS", "1"))))

OLE2 = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"   # .doc (Word 97-2003)


def kind_of(data: bytes) -> str | None:
    """'docx' for a Word document (a zip with word/document.xml), 'doc' for Word 97-2003, else None."""
    if data[:4] == b"PK\x03\x04":
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                names = set(z.namelist())
        except zipfile.BadZipFile:
            return None
        return "docx" if "word/document.xml" in names and "[Content_Types].xml" in names else None
    if data[:8] == OLE2:
        return "doc"   # an OLE2 file; LibreOffice refuses (no PDF) anything that is not a Word document
    return None


def available() -> bool:
    return os.path.isfile(SOFFICE) and os.access(SOFFICE, os.X_OK)


def to_pdf(data: bytes, kind: str) -> bytes:
    if not _slots.acquire(timeout=WAIT_S):
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "busy")
    tmp = tempfile.mkdtemp(prefix="gp-convert-")
    try:
        src = os.path.join(tmp, f"document.{kind}")
        with open(src, "wb") as f:
            f.write(data)
        out = os.path.join(tmp, "out")
        profile = "file://" + os.path.join(tmp, "profile")
        cmd = [SOFFICE, f"-env:UserInstallation={profile}", "--headless", "--norestore", "--nologo",
               "--nodefault", "--nolockcheck", "--convert-to", "pdf:writer_pdf_Export", "--outdir", out, src]
        env = {**os.environ, "HOME": tmp, "TMPDIR": tmp}
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, cwd=tmp,
                             start_new_session=True)   # its own group: a stuck soffice.bin is killed with it
        try:
            _, err = p.communicate(timeout=TIMEOUT_S)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            p.communicate()
            raise HTTPException(status.HTTP_504_GATEWAY_TIMEOUT, "convert_timeout") from None
        pdf = os.path.join(out, "document.pdf")
        if not os.path.isfile(pdf) or os.path.getsize(pdf) < 100:
            log.warning("conversion failed (%s): %s", p.returncode, (err or b"")[-500:].decode("utf-8", "replace"))
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "convert_failed")
        with open(pdf, "rb") as f:
            return f.read()
    finally:
        _slots.release()
        shutil.rmtree(tmp, ignore_errors=True)


@router.get("/health")
def health() -> dict:
    return {"available": available()}


@router.post("/pdf", response_class=Response,
             responses={200: {"content": {"application/pdf": {}}}})
async def convert_pdf(request: Request, user: ME) -> Response:
    """Body: the Word file itself (.docx or .doc). Returns the PDF."""
    limit = settings.check_max_mb * 1024 * 1024
    if int(request.headers.get("content-length") or 0) > limit:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "too_large")
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > limit:
            raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "too_large")
    if not data:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "empty")
    kind = kind_of(bytes(data))
    if not kind:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "not_word")
    if not available():
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "converter_unavailable")
    pdf = await run_in_threadpool(to_pdf, bytes(data), kind)
    return Response(pdf, media_type="application/pdf", headers={"Cache-Control": "no-store"})
