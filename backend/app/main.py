"""Prototype API for the video dubbing project.

This API accepts video uploads and tracks a basic job record. It does NOT
transcribe, translate, synthesize speech, or render a dubbed video yet.
"""
from pathlib import Path
from tempfile import gettempdir
from uuid import uuid4
from datetime import datetime, timezone
import os

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

APP_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", str(Path(gettempdir()) / "duble-translate-uploads")))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MAX_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(500 * 1024 * 1024)))
ALLOWED_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm"}

app = FastAPI(title="Doble Translate Pro API", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict this before public deployment.
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# Prototype-only in-memory registry; jobs disappear when the server restarts.
jobs: dict[str, dict] = {}


@app.get("/health")
def health():
    return {"ok": True, "service": "duble-translate-pro-api", "ai_pipeline": "not_connected"}


@app.post("/api/jobs")
async def create_job(
    video: UploadFile = File(...),
    source_language: str = Form("auto"),
    target_language: str = Form("fa"),
):
    suffix = Path(video.filename or "").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(415, "فرمت ویدیو پشتیبانی نمی‌شود. MP4، MOV، MKV یا WEBM انتخاب کنید.")

    job_id = str(uuid4())
    destination = UPLOAD_DIR / f"{job_id}{suffix}"
    total = 0
    try:
        with destination.open("wb") as out:
            while True:
                chunk = await video.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_BYTES:
                    raise HTTPException(413, "حجم ویدیو بیش از حد مجاز است.")
                out.write(chunk)
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    finally:
        await video.close()

    jobs[job_id] = {
        "id": job_id,
        "filename": Path(video.filename or "video").name,
        "size_bytes": total,
        "source_language": source_language,
        "target_language": target_language,
        "status": "uploaded",
        "message": "ویدیو دریافت شد؛ موتور تشخیص گفتار و دوبله هنوز متصل نیست.",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    return jobs[job_id]


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(404, "پروژه پیدا نشد یا سرور از زمان ساخت آن راه‌اندازی مجدد شده است.")
    return job
