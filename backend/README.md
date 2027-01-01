# Backend API prototype

## Run the API
Python 3.10+ and FFmpeg are recommended.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

To enable local speech-to-text, install the optional ASR dependencies:

```bash
pip install -r requirements-asr.txt
```

The first transcription may download the selected Whisper model. Set `ASR_MODEL`, `ASR_DEVICE`, and `ASR_COMPUTE_TYPE` in the server environment to tune it. Default: small / cpu / int8. Model files and runtime memory can be substantial; test on the target host before use.

Open `http://127.0.0.1:8000/docs` to inspect the API.

## Endpoints
- `GET /health`: API and optional ASR dependency status.
- `POST /api/jobs`: upload MP4/MOV/MKV/WEBM with `source_language` and `target_language`.
- `POST /api/jobs/{job_id}/transcribe`: extract audio with FFmpeg and run Faster-Whisper.
- `GET /api/jobs/{job_id}/transcript`: retrieve recognized text and timestamped segments.
- `GET /api/jobs/{job_id}`: inspect the job record.

## Speech recognition limitations
- Recognition is performed on the server, not in the browser or automatically offline on the user's phone.
- The API needs FFmpeg plus the optional Faster-Whisper package and a downloaded model.
- The current implementation is synchronous and stores job state in memory. Long videos can block a worker; use a durable database and background queue for production.
- Recognition quality depends on audio quality, accents, noise, and model size. Speaker diarization is not implemented.
- This stage only transcribes speech. Translation, voice synthesis, music separation, dialogue synchronization, and final video rendering are not implemented.

## Production work still required
Authentication, authorization, persistent storage, background workers, upload scanning, rate limiting, strict CORS, cleanup/retention policy, and monitoring.
