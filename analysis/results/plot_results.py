import pandas as pd
import matplotlib.pyplot as plt

df = pd.read_csv("analysis_results.csv")
df["t"] = pd.to_datetime(df["t"], unit="s")
for col in ["queue_len","enqueued","processed","lat_sum_ms","lat_count","desired","available","ready"]:
    df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

df["avg_latency_ms"] = (df["lat_sum_ms"] / df["lat_count"]).replace([float("inf")], 0).fillna(0)

plt.figure()
plt.plot(df["t"], df["queue_len"])
plt.title("Queue Length over Time")
plt.xlabel("time"); plt.ylabel("queue length")
plt.tight_layout()
plt.savefig("plot_queue_length.png")

plt.figure()
plt.plot(df["t"], df["ready"], label="ready")
plt.plot(df["t"], df["desired"], label="desired")
plt.title("Worker Replicas over Time")
plt.xlabel("time"); plt.ylabel("replicas")
plt.legend()
plt.tight_layout()
plt.savefig("plot_replicas.png")

plt.figure()
plt.plot(df["t"], df["avg_latency_ms"])
plt.title("Average Processing Latency (ms)")
plt.xlabel("time"); plt.ylabel("avg latency (ms)")
plt.tight_layout()
plt.savefig("plot_latency.png")

print("Saved: plot_queue_length.png, plot_replicas.png, plot_latency.png")
