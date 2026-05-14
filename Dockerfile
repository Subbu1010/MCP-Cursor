# syntax=docker/dockerfile:1
FROM python:3.12-slim AS runtime
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1
WORKDIR /app
RUN useradd --create-home --uid 1001 appuser
COPY pyproject.toml README.md ./
COPY src ./src
COPY metadata ./metadata
COPY policies ./policies
RUN pip install --upgrade pip setuptools wheel && pip install --no-cache-dir .
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/live')" || exit 1
CMD ["uvicorn", "mortgage_platform.main:app", "--host", "0.0.0.0", "--port", "8000"]
