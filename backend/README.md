# Backend API prototype

## Run locally
Python 3.10+ is recommended.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` to inspect the API.

## Endpoints
- `GET /health`: API health and explicit AI pipeline status.
- `POST /api/jobs`: upload MP4/MOV/MKV/WEBM with `source_language` and `target_language`.
- `GET /api/jobs/{job_id}`: inspect the in-memory upload record.

## Important limitations
This is only an upload/job API foundation. It does not extract audio, recognize speech, translate text, synthesize voices, separate music, synchronize dialogue, or render a final video. Job records are in memory and disappear after a server restart. CORS is permissive for local prototyping and must be restricted before deployment. Add authentication, persistent storage, malware scanning, rate limits, and background workers before production use.
