# dashboard/streamlit_app.py — Enhanced Real-time Monitoring Dashboard
import os, time, json, subprocess
from datetime import datetime
import requests
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import streamlit as st

# ===================== CONFIG =====================
API_URL        = os.getenv("API_URL", "http://127.0.0.1:9000")
API_DEPLOY     = os.getenv("API_DEPLOY", "llm-api")
WORKER_DEPLOY  = os.getenv("WORKER_DEPLOY", "llm-worker")
API_HPA        = os.getenv("API_HPA", "llm-api-hpa")

# IMPORTANT: make dashboard thresholds match autoscaler thresholds
QUEUE_TARGET   = int(os.getenv("QUEUE_TARGET", "100"))  # 100 items = 100% util
LATENCY_SLA_MS = int(os.getenv("LATENCY_SLA_MS", "2000"))

# Set matplotlib style for better looking graphs
try:
    plt.style.use('seaborn-v0_8-darkgrid')
except:
    try:
        plt.style.use('seaborn-darkgrid')
    except:
        plt.style.use('default')
        plt.rcParams['figure.facecolor'] = 'white'
        plt.rcParams['axes.grid'] = True
        plt.rcParams['grid.alpha'] = 0.3

st.set_page_config(page_title="LLM Autoscaling Dashboard", layout="wide", page_icon="🤖")

# ===================== HELPERS =====================
def safe_int(x, d=0):
    try: return int(x)
    except: return d

def safe_float(x, d=0.0):
    try: return float(x)
    except: return d

def sh_json(cmd):
    try:
        out = subprocess.check_output(cmd, stderr=subprocess.STDOUT).decode()
        return json.loads(out)
    except:
        return {}

def get_stats():
    try:
        r = requests.get(f"{API_URL}/stats", timeout=2)
        r.raise_for_status()
        return r.json()
    except:
        return {}

def hpa_cpu_percent(hpa_name):
    j = sh_json(["kubectl","get","hpa",hpa_name,"-o","json"])
    try:
        for m in j.get("status",{}).get("currentMetrics",[]):
            if m.get("resource",{}).get("name") == "cpu":
                val = int(m["resource"]["current"]["averageUtilization"])
                return min(max(val, 0), 100)
    except:
        pass
    return 0

def deploy_replicas(dep_name):
    j = sh_json(["kubectl","get","deploy",dep_name,"-o","json"])
    desired = safe_int(j.get("spec",{}).get("replicas", 0))
    ready   = safe_int(j.get("status",{}).get("readyReplicas", 0))
    return desired, ready

# ===================== SIDEBAR =====================
st.sidebar.header("⚙️ Dashboard Settings")
st.sidebar.markdown("---")

interval = st.sidebar.slider("Auto-refresh interval (seconds)", 1, 10, 2, help="How often to update metrics")
window_points = st.sidebar.slider("Data points to keep", 30, 500, 180, help="Rolling window size for time-series data")
show_hybrid = st.sidebar.checkbox("Show Hybrid Load charts", value=True)
show_stats = st.sidebar.checkbox("Show Statistics Summary", value=True)
auto_refresh = st.sidebar.toggle("Auto-refresh", True)

st.sidebar.markdown("---")
st.sidebar.markdown("### System Status")

# Check API connection (will be used later)
api_connected = False
try:
    test_stats = get_stats()
    api_connected = True
    st.sidebar.success("✅ API Connected")
except Exception as e:
    st.sidebar.error("❌ API Disconnected")
    st.sidebar.caption(f"Error: {str(e)[:50]}")

if st.sidebar.button("🔄 Clear Data", help="Clear all collected metrics"):
    st.session_state.clear()
    st.rerun()

st.sidebar.markdown("---")
current_time_display = datetime.now()
st.sidebar.markdown(f"**Current Time:** {current_time_display.strftime('%H:%M:%S')}")
data_points_count = len(st.session_state.get('df', pd.DataFrame()))
st.sidebar.markdown(f"**Data Points:** {data_points_count}")

# ===================== SESSION TIMESERIES =====================
cols = [
    "timestamp", "cpu", "api_ready", "api_desired",
    "queue_len", "wrk_ready", "wrk_desired",
    "queue_util", "hybrid", "predicted",
    "latency", "sla_latency", "sla_queue", "cost"
]

if "df" not in st.session_state:
    st.session_state.df = pd.DataFrame(columns=cols)
    st.session_state.start_time = datetime.now()

# ===================== SAMPLE LIVE METRICS =====================
stats = get_stats() if api_connected else {}
cpu_util = hpa_cpu_percent(API_HPA)
api_des, api_ready = deploy_replicas(API_DEPLOY)
wrk_des, wrk_ready = deploy_replicas(WORKER_DEPLOY)

queue_len  = safe_int(stats.get("queue_length", 0))
enqueued   = safe_int(stats.get("enqueued", 0))
processed  = safe_int(stats.get("processed", 0))
lat_sum    = safe_float(stats.get("lat_sum_ms", 0))
lat_cnt    = safe_int(stats.get("lat_count", 0))
errors     = safe_int(stats.get("errors", 0))
avg_latency = (lat_sum / lat_cnt) if lat_cnt > 0 else 0.0

# Queue utilization calculation
if queue_len < 50:
    queue_util = (queue_len / 50) * 100
elif queue_len < 200:
    queue_util = (queue_len / 200) * 100
else:
    queue_util = 100

hybrid_load = 0.6 * cpu_util + 0.4 * queue_util
sla_latency = 1 if avg_latency < LATENCY_SLA_MS else 0
sla_queue   = 1 if queue_len   < QUEUE_TARGET     else 0
cost        = api_ready * 0.08 + wrk_ready * 0.05

# Get current timestamp
current_time = datetime.now()

# Rolling prediction
df_prev = st.session_state.df
predicted = hybrid_load if df_prev.empty else df_prev["hybrid"].rolling(5, min_periods=1).mean().iloc[-1]

row = {
    "timestamp": current_time,
    "cpu": cpu_util,
    "api_ready": api_ready, "api_desired": api_des,
    "queue_len": queue_len, "wrk_ready": wrk_ready, "wrk_desired": wrk_des,
    "queue_util": queue_util,
    "hybrid": hybrid_load, "predicted": predicted,
    "latency": avg_latency,
    "sla_latency": sla_latency, "sla_queue": sla_queue,
    "cost": cost
}

st.session_state.df = pd.concat([df_prev, pd.DataFrame([row])], ignore_index=True).tail(window_points)
df = st.session_state.df.reset_index(drop=True)

# Convert timestamp to datetime if needed
if not df.empty and "timestamp" in df.columns and len(df) > 0:
    try:
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        # Ensure CPU and other numeric columns are numeric
        numeric_cols = ["cpu", "api_ready", "api_desired", "queue_len", "wrk_ready", "wrk_desired", 
                       "queue_util", "hybrid", "predicted", "latency", "sla_latency", "sla_queue", "cost"]
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
        # Calculate relative time (seconds since start) if we have data
        if len(df) > 0:
            df["relative_time"] = (df["timestamp"] - df["timestamp"].iloc[0]).dt.total_seconds()
    except Exception as e:
        st.warning(f"⚠️ Error processing timestamps: {str(e)}")

# ===================== HEADER =====================
st.title("🤖 LLM Inference Autoscaling Dashboard")
st.markdown("### Hybrid CPU and Queue-based Autoscaling System")
st.caption(f"**Monitoring:** HPA (CPU-based) + KEDA (Queue-based) | "
           f"**Last Update:** {current_time.strftime('%Y-%m-%d %H:%M:%S')} | "
           f"**Queue Target:** {QUEUE_TARGET} items | **Latency SLA:** <{LATENCY_SLA_MS}ms")

st.markdown("---")

# ===================== KPIs =====================
st.subheader("📊 Key Performance Indicators")
k1, k2, k3, k4, k5 = st.columns(5)

with k1:
    st.metric(
        label="CPU Utilization",
        value=f"{cpu_util:.1f}%",
        delta=f"Target: 40%",
        help="CPU utilization as % of requested CPU (HPA target: 40%)"
    )

with k2:
    st.metric(
        label="Queue Utilization",
        value=f"{queue_util:.1f}%",
        delta=f"Length: {queue_len}",
        help=f"Queue utilization (Target: {QUEUE_TARGET} items)"
    )

with k3:
    st.metric(
        label="Hybrid Load Index",
        value=f"{hybrid_load:.1f}%",
        delta="0.6×CPU + 0.4×Queue",
        help="Combined load metric (60% CPU + 40% Queue)"
    )

with k4:
    st.metric(
        label="Avg Latency",
        value=f"{avg_latency:.0f} ms",
        delta=f"SLA: <{LATENCY_SLA_MS}ms",
        delta_color="normal" if avg_latency < LATENCY_SLA_MS else "inverse",
        help="Average processing latency"
    )

with k5:
    st.metric(
        label="Total Cost",
        value=f"₹{cost:.2f}/min",
        delta=f"API: {api_ready} pods, Workers: {wrk_ready} pods",
        help="Current cost per minute"
    )

st.markdown("---")

# ===================== REPLICA STATUS =====================
st.subheader("🔧 System Status")
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown("#### API Pods")
    st.markdown(f"**Ready:** {api_ready} / **Desired:** {api_des}")
    st.progress(api_ready / max(api_des, 1))

with col2:
    st.markdown("#### Worker Pods")
    st.markdown(f"**Ready:** {wrk_ready} / **Desired:** {wrk_des}")
    st.progress(wrk_ready / max(wrk_des, 1))

with col3:
    st.markdown("#### Queue Status")
    st.markdown(f"**Length:** {queue_len} items")
    st.progress(min(queue_len / QUEUE_TARGET, 1.0))

with col4:
    st.markdown("#### Processing Stats")
    pending = max(0, enqueued - processed)
    completion_pct = (processed / enqueued * 100) if enqueued > 0 else 0
    
    st.metric("Total Enqueued", f"{enqueued:,}")
    st.metric("Total Processed", f"{processed:,}", 
              delta=f"{completion_pct:.1f}% complete" if enqueued > 0 else None)
    st.metric("Pending Items", f"{pending:,}")
    if errors > 0:
        st.markdown(f"⚠️ **Errors:** {errors:,}")

st.markdown("---")

# ===================== CHART 1: CPU vs API Pods =====================
st.subheader("📈 Chart 1: HPA Autoscaling - CPU Utilization vs API Pods")

if not df.empty and "timestamp" in df.columns:
    fig1, ax1 = plt.subplots(figsize=(12, 5))
    
    # Ensure data is properly formatted
    df_plot = df.copy()
    df_plot["timestamp"] = pd.to_datetime(df_plot["timestamp"])
    df_plot["cpu"] = pd.to_numeric(df_plot["cpu"], errors='coerce').fillna(0)
    
    # Plot CPU utilization
    ax1.plot(df_plot["timestamp"], df_plot["cpu"], label="CPU Utilization (%)", 
             color="#2E86AB", linewidth=2.5, marker='o', markersize=3)
    ax1.axhline(y=40, color='r', linestyle='--', alpha=0.7, label='HPA Target (40%)')
    # Use numeric values for fill_between to avoid type issues
    ax1.fill_between(df_plot["timestamp"], 0, df_plot["cpu"].values, alpha=0.3, color="#2E86AB")
    ax1.set_ylabel("CPU Utilization (%)", fontsize=11, fontweight='bold')
    ax1.set_xlabel("Time", fontsize=11, fontweight='bold')
    ax1.set_title("HPA: CPU Utilization Over Time", fontsize=13, fontweight='bold', pad=15)
    ax1.grid(True, alpha=0.3, linestyle='--')
    ax1.legend(loc="upper left", fontsize=10)
    cpu_max = df_plot["cpu"].max() if not df_plot["cpu"].empty else 50
    ax1.set_ylim(0, max(cpu_max * 1.1, 50))
    
    # Format x-axis to show time
    ax1.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    plt.xticks(rotation=45)
    
    # Second y-axis for API pods
    df_plot["api_ready"] = pd.to_numeric(df_plot["api_ready"], errors='coerce').fillna(0)
    ax2 = ax1.twinx()
    ax2.plot(df_plot["timestamp"], df_plot["api_ready"], "--", label="API Pods (Ready)", color="#A23B72", linewidth=2.5, marker='s', markersize=4)
    ax2.set_ylabel("API Pods (Replicas)", fontsize=11, fontweight='bold', color="#A23B72")
    ax2.tick_params(axis='y', labelcolor="#A23B72")
    ax2.legend(loc="upper right", fontsize=10)
    api_max = df_plot["api_ready"].max() if not df_plot["api_ready"].empty else 2
    ax2.set_ylim(0, max(api_max * 1.2, 2))
    
    plt.tight_layout()
    
    # Annotate scale events
    d_api = df_plot["api_ready"].diff().fillna(0)
    for i, (idx, delta) in enumerate(zip(df_plot.index, d_api)):
        if delta != 0:
            ax1.axvline(x=df_plot.loc[idx, "timestamp"], color='gray', linestyle=':', alpha=0.5, linewidth=1)
            cpu_val = df_plot.loc[idx, "cpu"]
            ax1.text(df_plot.loc[idx, "timestamp"], cpu_val * 1.05,
                    f"{'▲' if delta>0 else '▼'} {int(delta)} pod{'s' if abs(delta)>1 else ''}", 
                    ha="center", fontsize=9, bbox=dict(boxstyle='round,pad=0.3', facecolor='yellow', alpha=0.7))
    
    st.pyplot(fig1)
    plt.close(fig1)
    
    st.info("💡 **HPA Behavior:** When CPU utilization exceeds 40%, HPA scales up API pods. "
            "As load distributes across more pods, CPU decreases. After stabilization, HPA scales down.")
else:
    st.warning("⏳ Collecting data... Please wait for metrics to be available.")

st.markdown("---")

# ===================== CHART 2: Queue vs Worker Pods =====================
st.subheader("📈 Chart 2: KEDA Autoscaling - Queue Length vs Worker Pods")

if not df.empty and "timestamp" in df.columns:
    fig2, axq = plt.subplots(figsize=(12, 5))
    
    # Ensure data is properly formatted
    df_plot2 = df.copy()
    df_plot2["timestamp"] = pd.to_datetime(df_plot2["timestamp"])
    df_plot2["queue_len"] = pd.to_numeric(df_plot2["queue_len"], errors='coerce').fillna(0)
    
    # Plot queue length
    axq.plot(df_plot2["timestamp"], df_plot2["queue_len"], label="Queue Length (items)", 
             color="#F18F01", linewidth=2.5, marker='o', markersize=3)
    # Use numeric values for fill_between
    axq.fill_between(df_plot2["timestamp"], 0, df_plot2["queue_len"].values, alpha=0.3, color="#F18F01")
    axq.set_ylabel("Queue Length (items)", fontsize=11, fontweight='bold')
    axq.set_xlabel("Time", fontsize=11, fontweight='bold')
    axq.set_title("KEDA: Queue Length Over Time", fontsize=13, fontweight='bold', pad=15)
    axq.grid(True, alpha=0.3, linestyle='--')
    axq.legend(loc="upper left", fontsize=10)
    
    # Format x-axis
    axq.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
    plt.xticks(rotation=45)
    
    # Second y-axis for worker pods
    df_plot2["wrk_ready"] = pd.to_numeric(df_plot2["wrk_ready"], errors='coerce').fillna(0)
    axw = axq.twinx()
    axw.plot(df_plot2["timestamp"], df_plot2["wrk_ready"], "--", label="Worker Pods (Ready)", 
             color="#C73E1D", linewidth=2.5, marker='s', markersize=4)
    axw.set_ylabel("Worker Pods (Replicas)", fontsize=11, fontweight='bold', color="#C73E1D")
    axw.tick_params(axis='y', labelcolor="#C73E1D")
    axw.legend(loc="upper right", fontsize=10)
    wrk_max = df_plot2["wrk_ready"].max() if not df_plot2["wrk_ready"].empty else 2
    axw.set_ylim(0, max(wrk_max * 1.2, 2))
    
    plt.tight_layout()
    
    # Annotate scale events
    d_wrk = df_plot2["wrk_ready"].diff().fillna(0)
    for i, (idx, delta) in enumerate(zip(df_plot2.index, d_wrk)):
        if delta != 0:
            axq.axvline(x=df_plot2.loc[idx, "timestamp"], color='purple', linestyle=':', alpha=0.5, linewidth=1)
            queue_val = df_plot2.loc[idx, "queue_len"]
            axq.text(df_plot2.loc[idx, "timestamp"], queue_val * 1.05,
                    f"{'▲' if delta>0 else '▼'} {int(delta)} worker{'s' if abs(delta)>1 else ''}", 
                    ha="center", fontsize=9, bbox=dict(boxstyle='round,pad=0.3', facecolor='lightblue', alpha=0.7))
    
    st.pyplot(fig2)
    plt.close(fig2)
    
    st.info(f"💡 **KEDA Behavior:** When queue length exceeds {QUEUE_TARGET} items, KEDA scales up worker pods. "
            "As workers process the backlog, queue decreases. After cooldown period, KEDA scales down.")
else:
    st.warning("⏳ Collecting data... Please wait for metrics to be available.")

st.markdown("---")

# ===================== CHART 3: Hybrid Load Index =====================
if show_hybrid:
    st.subheader("📈 Chart 3: Hybrid Load Index Analysis")
    
    if not df.empty and "timestamp" in df.columns:
        col_a, col_b = st.columns(2)
        
        # Ensure data is properly formatted
        df_plot_hybrid = df.copy()
        df_plot_hybrid["timestamp"] = pd.to_datetime(df_plot_hybrid["timestamp"])
        for col in ["cpu", "queue_util", "hybrid"]:
            df_plot_hybrid[col] = pd.to_numeric(df_plot_hybrid[col], errors='coerce').fillna(0)
        
        with col_a:
            st.markdown("#### Hybrid Load Components")
            fig3, ax3 = plt.subplots(figsize=(10, 5))
            
            ax3.plot(df_plot_hybrid["timestamp"], df_plot_hybrid["cpu"], label="CPU Utilization (%)", 
                     color="#2E86AB", linewidth=2, alpha=0.8)
            ax3.plot(df_plot_hybrid["timestamp"], df_plot_hybrid["queue_util"], label="Queue Utilization (%)", 
                     color="#F18F01", linewidth=2, alpha=0.8)
            ax3.plot(df_plot_hybrid["timestamp"], df_plot_hybrid["hybrid"], label="Hybrid Load Index", 
                     color="#A23B72", linewidth=3, marker='o', markersize=4)
            
            ax3.set_ylabel("Utilization / Load (%)", fontsize=11, fontweight='bold')
            ax3.set_xlabel("Time", fontsize=11, fontweight='bold')
            ax3.set_title("Hybrid Load Index: 60% CPU + 40% Queue", fontsize=12, fontweight='bold', pad=15)
            ax3.grid(True, alpha=0.3, linestyle='--')
            ax3.legend(loc="best", fontsize=10)
            ax3.set_ylim(0, 100)
            
            ax3.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
            plt.xticks(rotation=45)
            plt.tight_layout()
            
            st.pyplot(fig3)
            plt.close(fig3)
        
        with col_b:
            st.markdown("#### Hybrid Load Prediction")
            fig4, ax4 = plt.subplots(figsize=(10, 5))
            
            df_plot_hybrid["predicted"] = pd.to_numeric(df_plot_hybrid["predicted"], errors='coerce').fillna(0)
            ax4.plot(df_plot_hybrid["timestamp"], df_plot_hybrid["hybrid"], label="Actual Hybrid Load", 
                     color="#A23B72", linewidth=2.5, marker='o', markersize=3)
            ax4.plot(df_plot_hybrid["timestamp"], df_plot_hybrid["predicted"], "--", label="Predicted (5-pt rolling avg)", 
                     color="#6A994E", linewidth=2.5, marker='s', markersize=3, alpha=0.8)
            
            ax4.set_ylabel("Hybrid Load Index (%)", fontsize=11, fontweight='bold')
            ax4.set_xlabel("Time", fontsize=11, fontweight='bold')
            ax4.set_title("Actual vs Predicted Hybrid Load", fontsize=12, fontweight='bold', pad=15)
            ax4.grid(True, alpha=0.3, linestyle='--')
            ax4.legend(loc="best", fontsize=10)
            ax4.set_ylim(0, 100)
            
            ax4.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
            plt.xticks(rotation=45)
            plt.tight_layout()
            
            st.pyplot(fig4)
            plt.close(fig4)
        
        st.info("💡 **Hybrid Load Index:** Combines CPU (60%) and Queue (40%) utilization to provide a unified "
                "view of system load. Prediction uses a 5-point rolling average of historical values.")
    
    st.markdown("---")

# ===================== CHART 4: SLA Compliance =====================
st.subheader("📊 Chart 4: SLA Compliance Metrics")

if not df.empty:
    col_sla1, col_sla2 = st.columns(2)
    
    with col_sla1:
        sla_latency_pct = df["sla_latency"].mean() * 100.0
        sla_queue_pct   = df["sla_queue"].mean() * 100.0
        
        fig5, ax5 = plt.subplots(figsize=(8, 5))
        bars = ax5.bar(["Latency SLA", "Queue SLA"], 
                      [sla_latency_pct, sla_queue_pct],
                      color=["#6A994E" if sla_latency_pct >= 95 else "#D62828",
                             "#6A994E" if sla_queue_pct >= 95 else "#D62828"],
                      alpha=0.8, edgecolor='black', linewidth=1.5)
        ax5.set_ylabel("Compliance (%)", fontsize=11, fontweight='bold')
        ax5.set_title("SLA Compliance Metrics", fontsize=12, fontweight='bold', pad=15)
        ax5.set_ylim(0, 100)
        ax5.axhline(y=95, color='orange', linestyle='--', alpha=0.7, label='Target: 95%')
        ax5.grid(True, alpha=0.3, axis='y', linestyle='--')
        ax5.legend(fontsize=10)
        
        # Add value labels on bars
        for bar in bars:
            height = bar.get_height()
            ax5.text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.1f}%', ha='center', va='bottom', fontsize=11, fontweight='bold')
        
        plt.tight_layout()
        st.pyplot(fig5)
        plt.close(fig5)
    
    with col_sla2:
        st.markdown("#### SLA Details")
        st.markdown(f"**Latency SLA:** < {LATENCY_SLA_MS}ms")
        st.markdown(f"- Compliance: **{sla_latency_pct:.1f}%**")
        st.markdown(f"- Current Avg: **{avg_latency:.0f}ms**")
        st.markdown(f"- Status: {'✅ Pass' if avg_latency < LATENCY_SLA_MS else '❌ Fail'}")
        
        st.markdown(f"**Queue SLA:** < {QUEUE_TARGET} items")
        st.markdown(f"- Compliance: **{sla_queue_pct:.1f}%**")
        st.markdown(f"- Current Length: **{queue_len} items**")
        st.markdown(f"- Status: {'✅ Pass' if queue_len < QUEUE_TARGET else '❌ Fail'}")

st.markdown("---")

# ===================== CHART 5: Cost Analysis =====================
st.subheader("💰 Chart 5: Cost Analysis")

if not df.empty and "timestamp" in df.columns:
    col_cost1, col_cost2 = st.columns(2)
    
    with col_cost1:
        fig6, ax6 = plt.subplots(figsize=(10, 5))
        
        # Ensure data is properly formatted
        df_plot_cost = df.copy()
        df_plot_cost["timestamp"] = pd.to_datetime(df_plot_cost["timestamp"])
        df_plot_cost["cost"] = pd.to_numeric(df_plot_cost["cost"], errors='coerce').fillna(0)
        
        ax6.plot(df_plot_cost["timestamp"], df_plot_cost["cost"], label="Total Cost (₹/min)", 
                 color="#C73E1D", linewidth=2.5, marker='o', markersize=3)
        ax6.fill_between(df_plot_cost["timestamp"], 0, df_plot_cost["cost"].values, alpha=0.3, color="#C73E1D")
        ax6.set_ylabel("Cost (₹/min)", fontsize=11, fontweight='bold')
        ax6.set_xlabel("Time", fontsize=11, fontweight='bold')
        ax6.set_title("Cost Over Time", fontsize=12, fontweight='bold', pad=15)
        ax6.grid(True, alpha=0.3, linestyle='--')
        ax6.legend(loc="best", fontsize=10)
        
        ax6.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
        plt.xticks(rotation=45)
        plt.tight_layout()
        
        st.pyplot(fig6)
        plt.close(fig6)
    
    with col_cost2:
        api_cost = df["api_ready"].iloc[-1] * 0.08
        wrk_cost = df["wrk_ready"].iloc[-1] * 0.05
        total_cost = api_cost + wrk_cost
        
        fig7, ax7 = plt.subplots(figsize=(8, 5))
        ax7.pie([api_cost, wrk_cost], 
                labels=["API Pods", "Worker Pods"],
                autopct='%1.1f%%',
                startangle=90,
                colors=["#2E86AB", "#F18F01"],
                explode=(0.05, 0.05),
                shadow=True,
                textprops={'fontsize': 11, 'fontweight': 'bold'})
        ax7.set_title(f"Cost Breakdown\nTotal: ₹{total_cost:.2f}/min", 
                     fontsize=12, fontweight='bold', pad=15)
        
        plt.tight_layout()
        st.pyplot(fig7)
        plt.close(fig7)
        
        st.markdown("#### Current Cost Breakdown")
        st.markdown(f"- **API Pods:** ₹{api_cost:.2f}/min ({api_ready} pods × ₹0.08)")
        st.markdown(f"- **Worker Pods:** ₹{wrk_cost:.2f}/min ({wrk_ready} pods × ₹0.05)")
        st.markdown(f"- **Total:** ₹{total_cost:.2f}/min")

st.markdown("---")

# ===================== CORRELATION ANALYSIS =====================
st.subheader("🔗 Correlation Analysis")

if not df.empty and len(df) > 10:
    # Select numeric columns for correlation (only those that exist in dataframe)
    corr_cols = ["cpu", "api_ready", "queue_len", "wrk_ready", "queue_util", 
                 "hybrid", "latency", "cost"]
    available_cols = [col for col in corr_cols if col in df.columns]
    
    if len(available_cols) > 1:
        df_corr = df[available_cols].copy()
        
        # Ensure all columns are numeric
        for col in available_cols:
            df_corr[col] = pd.to_numeric(df_corr[col], errors='coerce').fillna(0)
        
        # Calculate correlation matrix
        corr_matrix = df_corr.corr()
    else:
        corr_matrix = None
        available_cols = []
    
    if corr_matrix is not None and len(corr_matrix) > 0:
        col_corr1, col_corr2 = st.columns(2)
        
        with col_corr1:
            st.markdown("#### Correlation Matrix Heatmap")
            fig_corr, ax_corr = plt.subplots(figsize=(10, 8))
            
            # Create heatmap
            im = ax_corr.imshow(corr_matrix, cmap='coolwarm', aspect='auto', vmin=-1, vmax=1)
            ax_corr.set_xticks(range(len(corr_matrix.columns)))
            ax_corr.set_yticks(range(len(corr_matrix.columns)))
            ax_corr.set_xticklabels(corr_matrix.columns, rotation=45, ha='right')
            ax_corr.set_yticklabels(corr_matrix.columns)
            ax_corr.set_title("Correlation Matrix", fontsize=13, fontweight='bold', pad=15)
            
            # Add correlation values to heatmap
            for i in range(len(corr_matrix.columns)):
                for j in range(len(corr_matrix.columns)):
                    text = ax_corr.text(j, i, f'{corr_matrix.iloc[i, j]:.2f}',
                                       ha="center", va="center", color="black", fontsize=9, fontweight='bold')
            
            # Add colorbar
            cbar = plt.colorbar(im, ax=ax_corr)
            cbar.set_label('Correlation Coefficient', rotation=270, labelpad=20)
            
            plt.tight_layout()
            st.pyplot(fig_corr)
            plt.close(fig_corr)
        
        with col_corr2:
            st.markdown("#### Key Correlations")
            
            # Find strong correlations
            strong_corr_pairs = []
            for i in range(len(corr_matrix.columns)):
                for j in range(i+1, len(corr_matrix.columns)):
                    corr_val = corr_matrix.iloc[i, j]
                    if abs(corr_val) > 0.5:  # Strong correlation threshold
                        strong_corr_pairs.append({
                            'var1': corr_matrix.columns[i],
                            'var2': corr_matrix.columns[j],
                            'corr': corr_val
                        })
            
            # Sort by absolute correlation value
            strong_corr_pairs.sort(key=lambda x: abs(x['corr']), reverse=True)
            
            if strong_corr_pairs:
                st.markdown("**Strong Correlations (|r| > 0.5):**")
                for pair in strong_corr_pairs[:6]:  # Show top 6
                    corr_val = pair['corr']
                    corr_type = "Positive" if corr_val > 0 else "Negative"
                    strength = "Strong" if abs(corr_val) > 0.7 else "Moderate"
                    st.markdown(f"- **{pair['var1']}** ↔ **{pair['var2']}**")
                    st.markdown(f"  *{strength} {corr_type} Correlation: r = {corr_val:.3f}*")
            else:
                st.info("No strong correlations found (|r| > 0.5)")
            
            st.markdown("---")
            st.markdown("#### Correlation Insights")
            st.markdown("• **CPU ↔ API Pods:** Expected negative correlation (more pods = lower CPU per pod)")
            st.markdown("• **Queue ↔ Worker Pods:** Expected negative correlation (more workers = faster queue drain)")
            st.markdown("• **Hybrid Load ↔ Cost:** Expected positive correlation (higher load = more resources = higher cost)")
            st.markdown("• **Queue ↔ Latency:** Expected positive correlation (longer queue = higher latency)")
    
        st.markdown("---")
        
        # Scatter plots for key correlations
        st.markdown("#### Correlation Scatter Plots")
        scatter_col1, scatter_col2 = st.columns(2)
        
        with scatter_col1:
            if "cpu" in df.columns and "api_ready" in df.columns:
                st.markdown("##### CPU Utilization vs API Pods")
                fig_scat1, ax_scat1 = plt.subplots(figsize=(8, 5))
                ax_scat1.scatter(df["cpu"], df["api_ready"], alpha=0.6, color="#2E86AB", s=50)
                ax_scat1.set_xlabel("CPU Utilization (%)", fontsize=11, fontweight='bold')
                ax_scat1.set_ylabel("API Pods", fontsize=11, fontweight='bold')
                ax_scat1.set_title("CPU vs API Pods Correlation", fontsize=12, fontweight='bold')
                ax_scat1.grid(True, alpha=0.3, linestyle='--')
                # Calculate and display correlation
                try:
                    corr_cpu_api = df["cpu"].corr(df["api_ready"])
                    if pd.notna(corr_cpu_api):
                        ax_scat1.text(0.05, 0.95, f'r = {corr_cpu_api:.3f}', transform=ax_scat1.transAxes,
                                     fontsize=12, fontweight='bold', verticalalignment='top',
                                     bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
                except:
                    pass
                plt.tight_layout()
                st.pyplot(fig_scat1)
                plt.close(fig_scat1)
        
        with scatter_col2:
            if "queue_len" in df.columns and "wrk_ready" in df.columns:
                st.markdown("##### Queue Length vs Worker Pods")
                fig_scat2, ax_scat2 = plt.subplots(figsize=(8, 5))
                ax_scat2.scatter(df["queue_len"], df["wrk_ready"], alpha=0.6, color="#F18F01", s=50)
                ax_scat2.set_xlabel("Queue Length (items)", fontsize=11, fontweight='bold')
                ax_scat2.set_ylabel("Worker Pods", fontsize=11, fontweight='bold')
                ax_scat2.set_title("Queue vs Worker Pods Correlation", fontsize=12, fontweight='bold')
                ax_scat2.grid(True, alpha=0.3, linestyle='--')
                # Calculate and display correlation
                try:
                    corr_queue_worker = df["queue_len"].corr(df["wrk_ready"])
                    if pd.notna(corr_queue_worker):
                        ax_scat2.text(0.05, 0.95, f'r = {corr_queue_worker:.3f}', transform=ax_scat2.transAxes,
                                     fontsize=12, fontweight='bold', verticalalignment='top',
                                     bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
                except:
                    pass
                plt.tight_layout()
                st.pyplot(fig_scat2)
                plt.close(fig_scat2)
        
        scatter_col3, scatter_col4 = st.columns(2)
        
        with scatter_col3:
            if "hybrid" in df.columns and "cost" in df.columns:
                st.markdown("##### Hybrid Load vs Cost")
                fig_scat3, ax_scat3 = plt.subplots(figsize=(8, 5))
                ax_scat3.scatter(df["hybrid"], df["cost"], alpha=0.6, color="#A23B72", s=50)
                ax_scat3.set_xlabel("Hybrid Load Index (%)", fontsize=11, fontweight='bold')
                ax_scat3.set_ylabel("Cost (₹/min)", fontsize=11, fontweight='bold')
                ax_scat3.set_title("Hybrid Load vs Cost Correlation", fontsize=12, fontweight='bold')
                ax_scat3.grid(True, alpha=0.3, linestyle='--')
                # Calculate and display correlation
                try:
                    corr_hybrid_cost = df["hybrid"].corr(df["cost"])
                    if pd.notna(corr_hybrid_cost):
                        ax_scat3.text(0.05, 0.95, f'r = {corr_hybrid_cost:.3f}', transform=ax_scat3.transAxes,
                                     fontsize=12, fontweight='bold', verticalalignment='top',
                                     bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
                except:
                    pass
                plt.tight_layout()
                st.pyplot(fig_scat3)
                plt.close(fig_scat3)
        
        with scatter_col4:
            if "queue_len" in df.columns and "latency" in df.columns:
                st.markdown("##### Queue Length vs Latency")
                if df["latency"].sum() > 0:  # Only show if we have latency data
                    fig_scat4, ax_scat4 = plt.subplots(figsize=(8, 5))
                    ax_scat4.scatter(df["queue_len"], df["latency"], alpha=0.6, color="#C73E1D", s=50)
                    ax_scat4.set_xlabel("Queue Length (items)", fontsize=11, fontweight='bold')
                    ax_scat4.set_ylabel("Latency (ms)", fontsize=11, fontweight='bold')
                    ax_scat4.set_title("Queue vs Latency Correlation", fontsize=12, fontweight='bold')
                    ax_scat4.grid(True, alpha=0.3, linestyle='--')
                    # Calculate and display correlation
                    try:
                        corr_queue_latency = df["queue_len"].corr(df["latency"])
                        if pd.notna(corr_queue_latency):
                            ax_scat4.text(0.05, 0.95, f'r = {corr_queue_latency:.3f}', transform=ax_scat4.transAxes,
                                         fontsize=12, fontweight='bold', verticalalignment='top',
                                         bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
                    except:
                        pass
                    plt.tight_layout()
                    st.pyplot(fig_scat4)
                    plt.close(fig_scat4)
                else:
                    st.info("Insufficient latency data for correlation analysis")
        
        st.info("💡 **Correlation Analysis:** Shows relationships between different metrics. "
                "Strong positive correlations (r > 0.7) indicate metrics that increase together. "
                "Strong negative correlations (r < -0.7) indicate inverse relationships.")
    else:
        st.warning("⏳ Insufficient data for correlation analysis. Need at least 2 numeric columns.")
else:
    st.warning("⏳ Need at least 10 data points for correlation analysis. Please wait for more data.")

st.markdown("---")

# ===================== STATISTICS SUMMARY =====================
if show_stats and not df.empty:
    st.subheader("📋 Statistics Summary")
    
    col_stat1, col_stat2, col_stat3, col_stat4 = st.columns(4)
    
    with col_stat1:
        st.markdown("#### CPU Statistics")
        if not df['cpu'].empty:
            st.metric("Mean", f"{df['cpu'].mean():.1f}%")
            st.metric("Max", f"{df['cpu'].max():.1f}%")
            st.metric("Min", f"{df['cpu'].min():.1f}%")
        else:
            st.info("No data yet")
    
    with col_stat2:
        st.markdown("#### Queue Statistics")
        if not df['queue_len'].empty:
            st.metric("Mean Length", f"{df['queue_len'].mean():.1f}")
            st.metric("Max Length", f"{int(df['queue_len'].max())}")
            st.metric("Min Length", f"{int(df['queue_len'].min())}")
        else:
            st.info("No data yet")
    
    with col_stat3:
        st.markdown("#### Latency Statistics")
        if not df['latency'].empty and df['latency'].sum() > 0:
            st.metric("Mean Latency", f"{df['latency'].mean():.0f}ms")
            st.metric("Max Latency", f"{df['latency'].max():.0f}ms")
            st.metric("Min Latency", f"{df['latency'].min():.0f}ms")
        else:
            st.info("No data yet")
    
    with col_stat4:
        st.markdown("#### Pod Statistics")
        if not df['api_ready'].empty:
            st.metric("Avg API Pods", f"{df['api_ready'].mean():.1f}")
            st.metric("Avg Worker Pods", f"{df['wrk_ready'].mean():.1f}")
            st.metric("Max API Pods", f"{int(df['api_ready'].max())}")
        else:
            st.info("No data yet")

st.markdown("---")

# ===================== FOOTER =====================
st.markdown("---")
st.caption(f"**Dashboard Version:** 2.0 | **Last Updated:** {current_time.strftime('%Y-%m-%d %H:%M:%S')} | "
           f"**Data Points:** {len(df)} | **Monitoring Interval:** {interval}s")

# ===================== REFRESH =====================
if auto_refresh:
    time.sleep(interval)
    st.rerun()
