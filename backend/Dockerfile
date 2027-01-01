FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    ASR_MODEL=tiny \
    ASR_DEVICE=cpu \
    ASR_COMPUTE_TYPE=int8

RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY backend/requirements.txt /app/requirements.txt
COPY backend/requirements-asr.txt /app/requirements-asr.txt
RUN pip install --no-cache-dir -r requirements-asr.txt

COPY backend/app /app/app
EXPOSE 10000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-10000}"]
