"""Advanced analysis jobs (contextual grammar for level 2, levels 3-4): the app sends the document's paragraphs (text only, never the PDF),
the worker runs the server's own model, the app polls for progress and reads the results.
The text is deleted as soon as the job finishes; the job itself is deleted once read (or after a day)."""
from __future__ import annotations

import json
import logging
import secrets
import time
import urllib.request
from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from . import llm
from .config import settings
from .db import SessionLocal, StyleJob, User, get_db, now
from .security import current_user

log = logging.getLogger("globalproof.style")
router = APIRouter(prefix="/style", tags=["levels 3-4"])
DB = Annotated[Session, Depends(get_db)]
ME = Annotated[User, Depends(current_user)]


class Paragraph(BaseModel):
    id: int
    text: str = Field(max_length=20000)


class Candidate(BaseModel):
    """A finding from the device, for the model's second opinion (the sentence only, not the document)."""
    id: str = Field(max_length=40)
    sentence: str = Field(max_length=1200)
    problem: str = Field(max_length=200)
    suggestion: str = Field("", max_length=200)


VERIFY_BATCH = 8
VERIFY_MAX = 40


class JobIn(BaseModel):
    paragraphs: list[Paragraph] = Field(default_factory=list, max_length=5000)
    verify: list[Candidate] = Field(default_factory=list, max_length=600)
    levels: list[int]
    lang: str = "en"
    dialect: str = "us"
    consent: bool = False  # the user agreed that the text is sent to the server


def job_out(j: StyleJob, with_results: bool = True) -> dict:
    return {"id": j.id, "status": j.status, "progress": j.progress, "total": j.total, "levels": j.levels,
            "error": j.error, "verified": bool(j.verified) or j.status == "done",
            # the verdicts come as soon as they are ready, so the app can show the findings already judged
            "results": j.results if with_results and (j.status == "done" or j.verified) else []}


@router.get("/health")
def health() -> dict:
    """Whether the model is up (the app shows levels 3-4 as unavailable otherwise)."""
    try:
        with urllib.request.urlopen(f"{settings.llm_url}/models", timeout=3) as r:  # noqa: S310
            json.loads(r.read())
        return {"available": True}
    except Exception:  # noqa: BLE001
        return {"available": False}


@router.post("/jobs", status_code=201)
def create_job(body: JobIn, user: ME, db: DB) -> dict:
    if not body.consent:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "consent_required")
    # 2: the medium edit (ambiguous or awkward sentences); 3-4: the heavy edit (style rewrites, structure)
    levels = sorted({lv for lv in body.levels if lv in (2, 3, 4)})
    paras = [p.model_dump() for p in body.paragraphs if p.text.strip()] if levels else []
    # a second opinion on the most doubtful findings only: verifying hundreds took an hour on a long file
    verify = [c.model_dump() for c in body.verify][:VERIFY_MAX]
    if not (levels and paras) and not verify:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "nothing_to_check")
    if sum(len(p["text"]) for p in paras) > settings.style_max_chars:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "too_long")
    active = db.scalar(select(func.count(StyleJob.id)).where(
        StyleJob.user_id == user.id, StyleJob.status.in_(("queued", "running"))))
    if active >= settings.style_jobs_per_user:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "busy")
    total = (-(-len([p for p in paras if len(p["text"].split()) >= 8]) // llm.CLARITY_BATCH) if 2 in levels else 0) \
        + (len([p for p in paras if len(p["text"].split()) >= 8]) if 3 in levels else 0) + (1 if 4 in levels else 0) \
        + -(-len(verify) // VERIFY_BATCH)
    j = StyleJob(id=secrets.token_hex(16), user_id=user.id, levels=levels, lang=body.lang[:4], dialect=body.dialect[:4],
                 payload={"paragraphs": paras, "verify": verify}, total=max(1, total))
    db.add(j)
    db.commit()
    return job_out(j, False)


def _own(db: Session, user: User, job_id: str) -> StyleJob:
    j = db.get(StyleJob, job_id)
    if not j or j.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not_found")
    return j


@router.get("/jobs/{job_id}")
def get_job(job_id: str, user: ME, db: DB) -> dict:
    j = _own(db, user, job_id)
    out = job_out(j)
    if j.status == "queued":  # how many jobs are ahead in the queue
        out["ahead"] = db.scalar(select(func.count(StyleJob.id)).where(
            StyleJob.status.in_(("queued", "running")), StyleJob.created_at < j.created_at))
    return out


@router.delete("/jobs/{job_id}")
def delete_job(job_id: str, user: ME, db: DB) -> dict:
    """Cancel a running job or forget a finished one (the app calls this after reading the results)."""
    db.delete(_own(db, user, job_id))
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- worker

def _claim(db: Session) -> StyleJob | None:
    # the shortest job first: a check of a few pages never waits behind a long book
    q = select(StyleJob).where(StyleJob.status == "queued").order_by(StyleJob.total, StyleJob.created_at).limit(1)
    if db.bind.dialect.name == "postgresql":
        q = q.with_for_update(skip_locked=True)
    j = db.scalar(q)
    if j:
        j.status, j.updated_at = "running", now()
        db.commit()
    return j


def process(job_id: str) -> None:
    """Run one claimed job; progress is saved after every paragraph so the app can show it."""
    with SessionLocal() as db:
        j = db.get(StyleJob, job_id)
        if not j or not j.payload:
            return
        payload = j.payload
        paras = payload.get("paragraphs", []) if isinstance(payload, dict) else payload
        verify = payload.get("verify", []) if isinstance(payload, dict) else []
        levels, lang, dialect = j.levels, j.lang, j.dialect
    results: list[dict] = []
    done = 0

    def step() -> bool:
        nonlocal done
        done += 1
        with SessionLocal() as db:
            j = db.get(StyleJob, job_id)
            if not j:  # cancelled by the user
                return False
            j.progress, j.updated_at = done, now()
            db.commit()
        return True

    try:
        # second opinion on the device's findings first: the quickest part, and it changes what the reviewer sees
        for k in range(0, len(verify), VERIFY_BATCH):
            try:
                results += llm.verify_findings(verify[k:k + VERIFY_BATCH], dialect)
            except Exception:  # noqa: BLE001 - an unclear answer keeps the findings as they are
                log.warning("verify batch failed in job %s", job_id)
            if not step():
                return
        with SessionLocal() as db:
            j = db.get(StyleJob, job_id)
            if not j:
                return
            j.results, j.verified, j.updated_at = list(results), True, now()
            db.commit()
        if 2 in levels:
            # the medium edit: ambiguous or awkward sentences only, a few paragraphs per request
            prose = [p for p in paras if len(p["text"].split()) >= 8]
            for k in range(0, len(prose), llm.CLARITY_BATCH):
                try:
                    results += llm.check_clarity(prose[k:k + llm.CLARITY_BATCH], lang, dialect)
                except Exception:  # noqa: BLE001 - one unclear answer does not end the job
                    log.warning("clarity batch failed in job %s", job_id)
                if not step():
                    return
        if 3 in levels:
            for p in paras:
                if len(p["text"].split()) < 8:
                    continue
                results += llm.check_style(p["id"], p["text"], lang, dialect)
                if not step():
                    return
        if 4 in levels:
            results += llm.check_structure(paras, lang)
            done += 1
        with SessionLocal() as db:
            j = db.get(StyleJob, job_id)
            if j:
                j.results, j.progress, j.status, j.payload, j.updated_at = results, done, "done", None, now()
                db.commit()
    except Exception as e:  # noqa: BLE001 - any model/network failure ends the job, text is deleted
        log.exception("style job %s failed", job_id)
        with SessionLocal() as db:
            j = db.get(StyleJob, job_id)
            if j:
                j.status, j.error, j.payload, j.updated_at = "error", "model_unavailable" if "urlopen" in repr(e) or "Connection" in repr(e) else "failed", None, now()
                db.commit()


def cleanup(db: Session) -> None:
    """Forget old jobs and fail jobs stuck because a worker restarted."""
    # kept for a month: a phone that lost its connection, or another device of the account, reads the results later
    db.execute(delete(StyleJob).where(StyleJob.created_at < now() - timedelta(days=30)))
    for j in db.scalars(select(StyleJob).where(StyleJob.status == "running", StyleJob.updated_at < now() - timedelta(minutes=30))):
        j.status, j.error, j.payload = "error", "failed", None
    db.commit()


def run_worker(poll_seconds: float = 2.0) -> None:  # pragma: no cover - long-running loop
    from .db import init_db
    init_db()
    log.info("style worker started, model at %s", settings.llm_url)
    last_cleanup = 0.0
    while True:
        with SessionLocal() as db:
            if time.monotonic() - last_cleanup > 600:
                cleanup(db)
                last_cleanup = time.monotonic()
            j = _claim(db)
            job_id = j.id if j else None
        if job_id:
            process(job_id)
        else:
            time.sleep(poll_seconds)


if __name__ == "__main__":  # python -m app.style
    logging.basicConfig(level=logging.INFO)
    run_worker()
