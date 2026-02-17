import streamlit as st
import requests
import pandas as pd
import time

API_URL = "http://localhost:8000"

st.set_page_config(layout="wide")
st.title("🚀 AutoPilot AI - Autonomous Incident Prevention Dashboard")

# Auto refresh
placeholder = st.empty()

while True:
    try:
        metrics = requests.get(f"{API_URL}/metrics").json()
        alerts = requests.get(f"{API_URL}/alerts").json()
        stats = requests.get(f"{API_URL}/incidents/stats").json()

        with placeholder.container():

            col1, col2, col3, col4 = st.columns(4)

            col1.metric("CPU %", metrics["cpu_percent"][-1] if metrics["cpu_percent"] else 0)
            col2.metric("Memory %", metrics["memory_percent"][-1] if metrics["memory_percent"] else 0)
            col3.metric("Latency (ms)", metrics["latency_ms"][-1] if metrics["latency_ms"] else 0)
            col4.metric("Error Rate", metrics["error_rate"][-1] if metrics["error_rate"] else 0)

            st.markdown("---")

            st.subheader("📊 Live Metrics")

            df = pd.DataFrame({
                "CPU": metrics["cpu_percent"],
                "Memory": metrics["memory_percent"],
                "Latency": metrics["latency_ms"],
                "Error Rate": metrics["error_rate"],
            })

            st.line_chart(df)

            st.markdown("---")

            st.subheader("🚨 Recent Alerts")

            if alerts["alerts"]:
                for alert in alerts["alerts"][-5:][::-1]:
                    st.error(
                        f"{alert['anomaly_type']} | "
                        f"Severity: {alert['severity']} | "
                        f"Action: {alert['action_taken']}"
                    )
            else:
                st.success("No active alerts")

            st.markdown("---")

            st.subheader("📈 Learning Statistics")

            st.write(f"Total Incidents: {stats['statistics']['total_incidents']}")
            st.write(f"Resolution Rate: {stats['statistics']['resolution_rate']:.2f}")
            st.write(f"Average Effectiveness: {stats['statistics']['avg_effectiveness']:.2f}")

    except Exception as e:
        st.error("Backend not reachable")

    time.sleep(2)
