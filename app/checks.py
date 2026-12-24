"""The check itself (levels 1-2) on the server, whenever the device is online.

The app reads the PDF (it shows it anyway) and sends the document's text and character positions; the checker
container runs the same engines as the app (Harper, GECToR, the rules) and the findings come back with the same
offsets and places. The job lives on the server: when the phone loses its connection the check goes on, and the
app reads the result when it is back (or another device of the account does). The text is deleted when the job
finishes; the job after a month."""
from __future__ import annotations

import gzip
import json
import logging
import secrets
import time
import urllib.request
from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from .config import settings
from .db import CheckJob, SessionLocal, User, get_db, now
from .security import current_user

log = logging.getLogger("globalproof.checks")
router = APIRouter(prefix="/check-jobs", tags=["levels 1-2"])
DB = Annotated[Session, Depends(get_db)]
ME = Annotated[User, Depends(current_user)]


def job_out(j: CheckJob) -> dict:
    return {"id": j.id, "status": j.status, "progress": j.progress or {}, "error": j.error, "model": j.model,
            "findings": j.results if j.status == "done" else []}


@router.get("/health")
def health() -> dict:
    try:
        with urllib.request.urlopen(f"{settings.checker_url}/health", timeout=3) as r:  # noqa: S310 (internal URL)
            return {"available": bool(json.loads(r.read()).get("ok"))}
    except Exception:  # noqa: BLE001
        return {"available": False}


@router.post("", status_code=201)
async def create_job(request: Request, user: ME, db: DB) -> dict:
    """Body: {doc, opt} as JSON, gzip-compressed when the app can (Content-Encoding: gzip)."""
    raw = await request.body()
    limit = settings.check_max_mb * 1024 * 1024
    if len(raw) > limit:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "too_long")
    try:
        if request.headers.get("content-encoding", "").lower() == "gzip":
            with gzip.GzipFile(fileobj=__import__("io").BytesIO(raw)) as g:
                raw = g.read(limit + 1)
            if len(raw) > limit:
                raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "too_long")
        body = json.loads(raw)
        doc, opt = body["doc"], body.get("opt") or {}
        text = doc["text"]
        if not isinstance(text, str) or not isinstance(doc.get("boxes"), list):
            raise ValueError
    except HTTPException:
        raise
    except Exception:  # noqa: BLE001
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "bad_document") from None
    # the checker is not running (not started yet, or down): the app checks on the device at once
    if not health()["available"]:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "checker_unavailable")
    active = db.scalar(select(func.count(CheckJob.id)).where(
        CheckJob.user_id == user.id, CheckJob.status.in_(("queued", "running"))))
    if active >= settings.check_jobs_per_user:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "busy")
    j = CheckJob(id=secrets.token_hex(16), user_id=user.id, payload={"doc": doc, "opt": opt}, size=len(text),
                 progress={"stage": "extract", "done": 0, "total": 1})
    db.add(j)
    db.commit()
    return job_out(j)


def _own(db: Session, user: User, job_id: str) -> CheckJob:
    j = db.get(CheckJob, job_id)
    if not j or j.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not_found")
    return j


@router.get("/{job_id}")
def get_job(job_id: str, user: ME, db: DB) -> dict:
    j = _own(db, user, job_id)
    out = job_out(j)
    if j.status == "queued":
        out["ahead"] = db.scalar(select(func.count(CheckJob.id)).where(
            CheckJob.status.in_(("queued", "running")), CheckJob.created_at < j.created_at))
    return out


@router.delete("/{job_id}")
def delete_job(job_id: str, user: ME, db: DB) -> dict:
    """Stop a check, or forget a finished one."""
    db.delete(_own(db, user, job_id))
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- worker

def _claim(db: Session) -> CheckJob | None:
    # the shortest document first: a few pages never wait behind a long book
    q = select(CheckJob).where(CheckJob.status == "queued").order_by(CheckJob.size, CheckJob.created_at).limit(1)
    if db.bind.dialect.name == "postgresql":
        q = q.with_for_update(skip_locked=True)
    j = db.scalar(q)
    if j:
        j.status, j.updated_at = "running", now()
        db.commit()
    return j


def _set(job_id: str, **kw) -> bool:
    with SessionLocal() as db:
        j = db.get(CheckJob, job_id)
        if not j:  # stopped by the user
            return False
        for k, v in kw.items():
            setattr(j, k, v)
        j.updated_at = now()
        db.commit()
        return True


def process(job_id: str) -> None:
    with SessionLocal() as db:
        j = db.get(CheckJob, job_id)
        if not j or not j.payload:
            return
        data = json.dumps(j.payload).encode()
    try:
        req = urllib.request.Request(f"{settings.checker_url}/check", data=data, headers={"Content-Type": "application/json"})
        last = 0.0
        with urllib.request.urlopen(req, timeout=3600) as r:  # noqa: S310 (internal URL)
            for line in r:
                if not line.strip():
                    continue
                msg = json.loads(line)
                if "progress" in msg:
                    if time.monotonic() - last > 1 and not _set(job_id, progress=msg["progress"]):
                        return
                    last = time.monotonic()
                elif "findings" in msg:
                    _set(job_id, results=msg["findings"], model=bool(msg.get("model", True)), status="done", payload=None,
                         progress={"stage": "done", "done": 1, "total": 1})
                    return
                elif "error" in msg:
                    raise RuntimeError(msg["error"])
        raise RuntimeError("no result")
    except Exception as e:  # noqa: BLE001 - the app checks on the device instead
        log.exception("check job %s failed", job_id)
        unavailable = "urlopen" in repr(e) or "Connection" in repr(e) or "refused" in repr(e)
        _set(job_id, status="error", error="checker_unavailable" if unavailable else "failed", payload=None)


def cleanup(db: Session) -> None:
    db.execute(delete(CheckJob).where(CheckJob.created_at < now() - timedelta(days=30)).execution_options(synchronize_session=False))
    # a job left running by a restarted worker goes back to the queue (its text is still there)
    for j in db.scalars(select(CheckJob).where(CheckJob.status == "running", CheckJob.updated_at < now() - timedelta(minutes=10))):
        if j.payload:
            j.status = "queued"
        else:
            j.status, j.error = "error", "failed"
    db.commit()


def run_worker(poll_seconds: float = 0.5) -> None:  # pragma: no cover - long-running loop
    from .db import init_db
    init_db()
    log.info("check worker started, checker at %s", settings.checker_url)
    last_cleanup = 0.0
    while True:
        with SessionLocal() as db:
            if time.monotonic() - last_cleanup > 120:
                cleanup(db)
                last_cleanup = time.monotonic()
            j = _claim(db)
            job_id = j.id if j else None
        if job_id:
            process(job_id)
        else:
            time.sleep(poll_seconds)


if __name__ == "__main__":  # python -m app.checks
    logging.basicConfig(level=logging.INFO)
    run_worker()
