import csv, time, requests, subprocess, json, os

API = os.getenv("API", "http://127.0.0.1:9000")

def get_stats():
    try:
        r = requests.get(f"{API}/stats", timeout=2)
        return r.json()
    except Exception:
        return {}

def get_worker_replicas():
    try:
        out = subprocess.check_output(["kubectl","get","deploy","llm-worker","-o","json"]).decode()
        j = json.loads(out)
        desired = j["spec"]["replicas"]
        available = j["status"].get("availableReplicas", 0)
        ready = j["status"].get("readyReplicas", 0)
        return desired, available, ready
    except Exception:
        return 0,0,0

with open("analysis_results.csv","w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["t","queue_len","enqueued","processed","lat_sum_ms","lat_count","desired","available","ready"])
    while True:
        s = get_stats()
        desired, available, ready = get_worker_replicas()
        w.writerow([int(time.time()),
                    s.get("queue_length","0"),
                    s.get("enqueued","0"),
                    s.get("processed","0"),
                    s.get("lat_sum_ms","0"),
                    s.get("lat_count","0"),
                    desired, available, ready])
        f.flush()
        time.sleep(2)
