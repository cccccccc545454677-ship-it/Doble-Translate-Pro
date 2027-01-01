"""Upload and optional local speech-to-text API.

Speech recognition requires the optional faster-whisper dependency and FFmpeg.
No translation, voice synthesis, speaker cloning, or final video rendering is
implemented in this module.
"""
from pathlib import Path
from tempfile import gettempdir
from uuid import uuid4
from datetime import datetime, timezone
import json
import os
import subprocess

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", str(Path(gettempdir()) / "duble-translate-uploads")))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MAX_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(500 * 1024 * 1024)))
ALLOWED_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm"}
ASR_MODEL = os.getenv("ASR_MODEL", "small")
ASR_DEVICE = os.getenv("ASR_DEVICE", "cpu")
ASR_COMPUTE_TYPE = os.getenv("ASR_COMPUTE_TYPE", "int8")
FFMPEG = os.getenv("FFMPEG_PATH", "ffmpeg")

app = FastAPI(title="Doble Translate Pro API", version="0.3.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict this before public deployment.
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {
        "service": "Doble Translate Pro API",
        "status": "live",
        "health": "/health",
        "api_docs": "/docs",
        "available_endpoints": [
            "POST /api/jobs",
            "POST /api/jobs/{job_id}/transcribe",
            "GET /api/jobs/{job_id}",
            "GET /api/jobs/{job_id}/transcript",
        ],
    }


jobs: dict[str, dict] = {}
job_files: dict[str, Path] = {}
transcripts: dict[str, dict] = {}
_whisper_model = None


@app.get("/health")
def health():
    try:
        import faster_whisper  # noqa: F401
        asr_installed = True
    except ImportError:
        asr_installed = False
    return {
        "ok": True,
        "service": "duble-translate-pro-api",
        "speech_recognition": "available" if asr_installed else "optional_dependency_missing",
        "asr_model": ASR_MODEL,
        "translation": "not_connected",
        "dubbing": "not_connected",
    }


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
        "message": "ویدیو دریافت شد.",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    job_files[job_id] = destination
    return jobs[job_id]


def _get_model():
    global _whisper_model
    if _whisper_model is None:
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise RuntimeError("برای فعال‌کردن تشخیص گفتار، requirements-asr.txt را نصب کنید.") from exc
        _whisper_model = WhisperModel(
            ASR_MODEL, device=ASR_DEVICE, compute_type=ASR_COMPUTE_TYPE
        )
    return _whisper_model


def _transcribe(job_id: str, language: str):
    source = job_files[job_id]
    audio_path = UPLOAD_DIR / f"{job_id}.wav"
    try:
        subprocess.run(
            [FFMPEG, "-y", "-i", str(source), "-vn", "-ac", "1", "-ar", "16000",
             "-c:a", "pcm_s16le", str(audio_path)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=900
        )
    except FileNotFoundError as exc:
        raise RuntimeError("FFmpeg روی سرور نصب نیست.") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("استخراج صدای ویدیو بیش از زمان مجاز طول کشید.") from exc
    except subprocess.CalledProcessError as exc:
        detail = exc.stderr.decode("utf-8", "ignore")[-1200:] if exc.stderr else ""
        raise RuntimeError("استخراج صدا ناموفق بود: " + detail) from exc

    try:
        model = _get_model()
        kwargs = {"vad_filter": True, "beam_size": 5}
        if language and language != "auto":
            kwargs["language"] = language
        segments, info = model.transcribe(str(audio_path), **kwargs)
        rows = [
            {"start": round(s.start, 3), "end": round(s.end, 3),
             "text": s.text.strip()}
            for s in segments
        ]
        result = {
            "job_id": job_id,
            "detected_language": info.language,
            "language_probability": round(float(info.language_probability), 4),
            "segments": rows,
            "text": " ".join(row["text"] for row in rows).strip(),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        transcript_path = UPLOAD_DIR / f"{job_id}.transcript.json"
        transcript_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        transcripts[job_id] = result
        jobs[job_id]["status"] = "transcribed"
        jobs[job_id]["message"] = "متن گفتار با زمان‌بندی آماده شد؛ ترجمه و دوبله هنوز متصل نیست."
        return result
    finally:
        audio_path.unlink(missing_ok=True)


@app.post("/api/jobs/{job_id}/transcribe")
async def transcribe_job(job_id: str):
    if job_id not in jobs:
        raise HTTPException(404, "پروژه پیدا نشد.")
    if job_id not in job_files or not job_files[job_id].exists():
        raise HTTPException(410, "فایل ویدیو روی سرور موجود نیست.")
    language = jobs[job_id]["source_language"]
    try:
        return await run_in_threadpool(_transcribe, job_id, language)
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc


@app.get("/api/jobs/{job_id}/transcript")
def get_transcript(job_id: str):
    if job_id not in jobs:
        raise HTTPException(404, "پروژه پیدا نشد.")
    result = transcripts.get(job_id)
    if not result:
        raise HTTPException(409, "هنوز متن گفتار برای این پروژه ساخته نشده است.")
    return result


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(404, "پروژه پیدا نشد یا سرور از زمان ساخت آن راه‌اندازی مجدد شده است.")
    return job
