FROM python:3.12-slim-bookworm AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /srv

FROM base AS analytics
COPY analytics/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY analytics/ .
CMD ["python", "schedule_jobs.py"]

FROM base AS service
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ app/
COPY model/ridge.json model/ridge.json
CMD ["uvicorn", "app.api:app", "--host", "0.0.0.0", "--port", "8000"]
