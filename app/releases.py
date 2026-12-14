"""Android app updates without Google Play.

Every signed build on GitHub uploads its APK here (PUT /app-release, with APP_UPLOAD_TOKEN).
The app asks GET /app/latest on start; when a newer version exists it shows a notification and a dialog,
and "Update" downloads GET /app/download, which installs over the old one (same signing key).
"""
import hmac
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Header, HTTPException, Query, Request, status
from fastapi.responses import FileResponse

from .config import settings

router = APIRouter()
MAX_BYTES = 300 * 1024 * 1024
KEEP = 1  # only the latest version is kept: the server never fills up with old APKs


PROJECT_DIR = Path(__file__).resolve().parents[1] / "releases"


def _dir() -> Path:
    """The releases folder; if the configured one cannot be created (no permission), the project's releases/,
    then a folder in the home of the user that runs the API."""
    for d in (Path(settings.releases_dir), PROJECT_DIR, Path.home() / "global-proof-releases"):
        try:
            d.mkdir(parents=True, exist_ok=True)
            if os.access(d, os.W_OK):
                return d
        except OSError:
            continue
    raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "releases_folder_not_writable")


def _latest() -> dict | None:
    f = _dir() / "latest.json"
    try:
        return json.loads(f.read_text())
    except (OSError, ValueError):
        return None


@router.put("/app-release", status_code=201)
async def upload_release(request: Request, version_code: int = Query(ge=1), version_name: str = Query(max_length=40, pattern=r"^[0-9A-Za-z.\-]+$"),
                         x_upload_token: str = Header(default="")) -> dict:
    if not settings.app_upload_token or not hmac.compare_digest(x_upload_token, settings.app_upload_token):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "forbidden")
    cur = _latest()
    if cur and cur["version_code"] >= version_code:
        return cur   # an older or the same build: nothing to do
    d = _dir()
    name = f"global-proof-{version_code}.apk"
    tmp = d / (name + ".part")
    size = 0
    with tmp.open("wb") as out:
        async for chunk in request.stream():
            size += len(chunk)
            if size > MAX_BYTES:
                out.close(); tmp.unlink(missing_ok=True)
                raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "too_large")
            out.write(chunk)
    with tmp.open("rb") as f:
        if f.read(2) != b"PK":   # an APK is a zip file
            tmp.unlink(missing_ok=True)
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "not_an_apk")
    os.replace(tmp, d / name)
    info = {"version_code": version_code, "version_name": version_name, "file": name, "size": size,
            "published_at": datetime.now(timezone.utc).isoformat()}
    (d / "latest.json.part").write_text(json.dumps(info))
    os.replace(d / "latest.json.part", d / "latest.json")
    # delete the older version as soon as a new one arrives
    apks = sorted(d.glob("global-proof-*.apk"), key=lambda p: int(p.stem.rsplit("-", 1)[-1]))
    for old in apks[:-KEEP]:
        old.unlink(missing_ok=True)
    return info


@router.get("/app/latest")
def latest() -> dict:
    info = _latest()
    if not info:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no_release")
    return {k: info[k] for k in ("version_code", "version_name", "size", "published_at")} | {"url": f"{settings.public_url}/api/app/download"}


@router.get("/app/download")
def download() -> FileResponse:
    info = _latest()
    if not info or not (_dir() / info["file"]).exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no_release")
    return FileResponse(_dir() / info["file"], media_type="application/vnd.android.package-archive",
                        filename=f"Global-Proof-{info['version_name']}.apk")
