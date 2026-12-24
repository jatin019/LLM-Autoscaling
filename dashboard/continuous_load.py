#!/usr/bin/env python3
"""
Realistic Random Load Generator
Simulates unpredictable production-like spikes
for KEDA (queue) + HPA (CPU) autoscaling testing.
"""

import requests
import time
import random
import threading
from datetime import datetime


class RandomLoadGenerator:
    def __init__(self, api_url="http://127.0.0.1:9000"):
        self.api_url = api_url.rstrip("/")
        self.running = True
        self.stats = {"cpu": 0, "queue": 0, "errors": 0, "start": time.time()}

    def log(self, msg):
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)

    # ---------------- REQUESTS ----------------
    def send_cpu_request(self, intensity=1.0):
        """Simulate CPU-heavy endpoint (HPA trigger)."""
        ms = int(random.uniform(400, 1200) * intensity)
        try:
            r = requests.get(f"{self.api_url}/cpu", params={"ms": ms}, timeout=5)
            if r.status_code == 200:
                self.stats["cpu"] += 1
                return True
        except Exception:
            self.stats["errors"] += 1
        return False

    def send_queue_request(self):
        """Simulate queue request (KEDA trigger)."""
        qid = random.randint(1000, 9999)
        try:
            r = requests.get(f"{self.api_url}/infer", params={"query": f"load_{qid}"}, timeout=5)
            if r.status_code == 200:
                self.stats["queue"] += 1
                return True
        except Exception:
            self.stats["errors"] += 1
        return False

    # ---------------- RANDOM TRAFFIC ----------------
    def cpu_worker(self):
        self.log("🔥 CPU worker started")
        while self.running:
            # Random burstiness (exponential)
            if random.random() < 0.5:
                intensity = random.uniform(1.0, 3.0)
                burst = random.randint(5, 15)
                self.log(f"⚡ CPU burst: intensity={intensity:.1f} for {burst}s")
                for _ in range(burst):
                    self.send_cpu_request(intensity)
                    time.sleep(random.uniform(0.1, 0.5))
            else:
                # quiet phase
                time.sleep(random.uniform(1.0, 3.0))

    def queue_worker(self):
        self.log("🚀 Queue worker started")
        while self.running:
            # Random chance of queue flood
            if random.random() < 0.4:
                burst = random.randint(10, 30)
                self.log(f"📦 Queue spike: {burst} requests")
                for _ in range(burst):
                    self.send_queue_request()
                    time.sleep(random.uniform(0.05, 0.2))
            else:
                # mild background queue
                if random.random() < 0.6:
                    self.send_queue_request()
                time.sleep(random.uniform(0.4, 1.0))

    # ---------------- STATS REPORTER ----------------
    def stats_reporter(self):
        while self.running:
            time.sleep(10)
            elapsed = time.time() - self.stats["start"]
            total = self.stats["cpu"] + self.stats["queue"]
            rate = total / elapsed if elapsed > 0 else 0
            self.log(
                f"📊 CPU req: {self.stats['cpu']} | Queue req: {self.stats['queue']} "
                f"| Errors: {self.stats['errors']} | Rate: {rate:.1f} req/s"
            )

    # ---------------- RUN ----------------
    def run(self):
        self.log(f"🎯 Starting random load generator on {self.api_url}")
        try:
            r = requests.get(f"{self.api_url}/stats", timeout=3)
            self.log(f"✅ API reachable (status {r.status_code})")
        except Exception as e:
            self.log(f"⚠️ Warning: API not reachable yet ({e})")

        threads = [
            threading.Thread(target=self.cpu_worker, daemon=True),
            threading.Thread(target=self.queue_worker, daemon=True),
            threading.Thread(target=self.stats_reporter, daemon=True),
        ]
        for t in threads:
            t.start()

        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            self.running = False
            self.log("👋 Stopping load generator...")
            time.sleep(2)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Random Traffic Load Generator")
    parser.add_argument("--url", default="http://127.0.0.1:9000", help="Target API URL")
    args = parser.parse_args()

    RandomLoadGenerator(api_url=args.url).run()
