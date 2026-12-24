import os, time, json, random, asyncio, uuid
from typing import Dict, Any

from fastapi import FastAPI
from fastapi.responses import JSONResponse
import redis.asyncio as redis 
import math

ROLE = os.getenv("ROLE", "api")  
REDIS_URL  = os.getenv("REDIS_URL")
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB = int(os.getenv("REDIS_DB", "0"))
QUEUE_KEY = os.getenv("QUEUE_KEY", "requests")
METRICS_KEY = os.getenv("METRICS_KEY", "metrics")  
SLEEP_FAST_MIN = float(os.getenv("SLEEP_FAST_MIN", "0.5"))
SLEEP_FAST_MAX = float(os.getenv("SLEEP_FAST_MAX", "2.0"))
SLEEP_SLOW_MIN = float(os.getenv("SLEEP_SLOW_MIN", "2.0"))
SLEEP_SLOW_MAX = float(os.getenv("SLEEP_SLOW_MAX", "4.0"))

app = FastAPI(title="LLM Autoscaling Demo (KEDA + Redis)")
r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=REDIS_DB, decode_responses=True)

def now_ms() -> int:
    return int(time.time() * 1000)

# ========== COMMON ENDPOINTS (BOTH API & WORKER) ==========
@app.get("/")
def root():
    return {"message": "Service is up", "role": ROLE}

@app.get("/health")
def health():
    return {"status": "ok", "role": ROLE}

@app.get("/stats")
async def stats():
    """Return basic metrics stored in Redis hash + queue length."""
    h = await r.hgetall(METRICS_KEY)
    qlen = await r.llen(QUEUE_KEY)
    h["queue_length"] = str(qlen)
    return h

@app.get("/cpu")
def cpu(ms: int = 500):
    """
    Busy-loop the CPU for ~ms milliseconds (for HPA demo).
    """
    end = time.time() + (ms / 1000.0)
    x = 0.0001
    while time.time() < end:
        # some pointless math to keep CPU busy
        x = math.sqrt(x * x + 1.000001)
    return {"burn_ms": ms, "role": ROLE}

# ========== API MODE ENDPOINTS ==========
if ROLE == "api":
    @app.get("/infer")
    async def infer(query: str):
        """Enqueue a job and return job_id immediately (202 style)."""
        job_id = str(uuid.uuid4())
        payload = {"id": job_id, "query": query, "enqueued_at": now_ms()}
        await r.lpush(QUEUE_KEY, json.dumps(payload))
        await r.hincrby(METRICS_KEY, "enqueued", 1)
        return JSONResponse({"status": "queued", "job_id": job_id})

# ========== WORKER MODE ==========
if ROLE == "worker":
    @app.on_event("startup")
    async def start_worker():
        asyncio.create_task(worker_loop())

    async def process_job(job: Dict[str, Any]):
        # simulate LLM inference on "GPU" (fast lane) with sleep
        latency = random.uniform(SLEEP_FAST_MIN, SLEEP_FAST_MAX)
        await asyncio.sleep(latency)
        await r.hincrby(METRICS_KEY, "processed", 1)
        await r.hincrbyfloat(METRICS_KEY, "lat_sum_ms", latency * 1000)
        await r.hincrby(METRICS_KEY, "lat_count", 1)

    async def worker_loop():
        # Blocking pop from the right; producers lpush on the left
        while True:
            try:
                item = await r.brpop(QUEUE_KEY, timeout=5)
                if item is None:
                    continue
                _, raw = item
                job = json.loads(raw)
                await process_job(job)
            except Exception:
                await r.hincrby(METRICS_KEY, "errors", 1)
                await asyncio.sleep(0.5)