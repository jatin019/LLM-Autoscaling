# api/Dockerfile
FROM python:3.10-slim

RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy main.py directly to /app (not /app/api)
COPY main.py .

# Environment variables
ENV ROLE=api
ENV REDIS_HOST=redis
ENV REDIS_PORT=6379
ENV REDIS_DB=0
ENV QUEUE_KEY=requests
ENV METRICS_KEY=metrics
ENV SLEEP_FAST_MIN=0.5
ENV SLEEP_FAST_MAX=2.0
ENV SLEEP_SLOW_MIN=2.0
ENV SLEEP_SLOW_MAX=4.0

EXPOSE 8000

# Run uvicorn pointing to main:app (not api.main:app)
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]