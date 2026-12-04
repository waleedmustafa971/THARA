FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONUTF8=1 \
    THARA_DATA_DIR=/data THARA_DUCKDB_PATH=/data/thara.duckdb
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 git && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt "psycopg[binary]>=3.2"
COPY thara ./thara
COPY tests ./tests
COPY pytest.ini .
RUN useradd -m thara && mkdir -p /data && chown thara /data
USER thara
VOLUME ["/data"]
EXPOSE 8000
CMD ["uvicorn", "thara.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
