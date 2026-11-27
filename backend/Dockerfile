FROM python:3.12-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app/backend/src

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY backend/pyproject.toml /app/backend/
RUN pip install --no-cache-dir \
    fastapi uvicorn[standard] pydantic pydantic-settings \
    sqlalchemy psycopg[binary] aiosqlite pandas numpy \
    scikit-learn lightgbm joblib sse-starlette greenlet

COPY backend/src /app/backend/src
COPY backend/tests /app/backend/tests
COPY data /app/data
COPY models /app/models
COPY reports /app/reports

EXPOSE 8000

CMD ["uvicorn", "mg_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
