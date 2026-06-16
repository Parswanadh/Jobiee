FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install --no-cache-dir ruff pytest
RUN playwright install chromium 2>/dev/null || true

COPY . .

CMD ["python", "-m", "core.cli", "--dry-run"]
