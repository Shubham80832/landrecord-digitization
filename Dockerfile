# API image: Python service with Tesseract OCR (English and Hindi language packs).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update \
 && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng tesseract-ocr-hin \
 && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --uid 10001 landrecord
WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install ".[ocr]"

COPY data/master ./data/master
RUN mkdir -p /app/data/raw /app/data/outbox && chown -R landrecord:landrecord /app/data

USER landrecord
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=4).status==200 else 1)"

CMD ["uvicorn", "landrecord.api.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--workers", "2"]
