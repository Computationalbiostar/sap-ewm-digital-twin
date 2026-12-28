import os
import requests
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="SAP EWM Digital Twin", layout="wide")
st.title("Enterprise Warehouse Digital Twin & Pareto Optimizer")
st.caption("LightGBM Demand Forecasting • SimPy Priority & Breakdown Engine • Optuna NSGA-II • FastAPI Microservice")

# Sidebar Controls
with st.sidebar:
    st.header("1. Demand Forecast (LightGBM)")
    dow = st.selectbox("Day of Week", options=list(range(7)), format_func=lambda x: ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"][x])
    promo = st.slider("Promo Multiplier", 0.8, 2.0, 1.0, 0.1)

    st.header("2. Resource Group (SAP EWM)")
    num_pickers = st.slider("Pickers", 1, 15, 5)
    num_pack_stations = st.slider("Packing Stations", 1, 12, 3)
    vip_ratio = st.slider("VIP Express Order Share", 0.0, 0.5, 0.2, 0.05)

    st.header("3. SLA & Reliability")
    sla_limit = st.slider("SLA Limit (mins)", 10, 40, 20)
    mtbf = st.slider("Station MTBF (mins)", 60, 480, 180)
    mttr = st.slider("Station MTTR (mins)", 5, 45, 15)

# Fetch Forecast
forecast_resp = requests.post(f"{API_URL}/api/v1/forecast", json={
    "day_of_week": dow, "promo_multiplier": promo, "shift_hours": 8
}).json()
hourly_demand = forecast_resp["hourly_demand"]

sim_payload = {
    "shift_hours": 8,
    "hourly_demand": hourly_demand,
    "vip_order_ratio": vip_ratio,
    "resources": {"num_pickers": num_pickers, "num_pack_stations": num_pack_stations},
    "sla_limit_mins": sla_limit,
    "mtbf_mins": mtbf,
    "mttr_mins": mttr,
}

tab1, tab2 = st.tabs(["Digital Twin Simulation", "NSGA-II Pareto Optimization"])

with tab1:
    sim_res = requests.post(f"{API_URL}/api/v1/simulate", json=sim_payload).json()

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Completed Orders", sim_res["completed_orders"])
    c2.metric("P99 Lead Time", f"{sim_res['p99_lead_time_mins']} min")
    c3.metric("SLA Breach Rate", f"{sim_res['sla_breach_rate_pct']}%")
    c4.metric("Station Breakdowns", f"{sim_res['breakdown_count']} ({sim_res['total_downtime_mins']}m)")
    c5.metric("Total Shift Cost", f"€{sim_res['total_cost_eur']:,.2f}")

    col_left, col_right = st.columns(2)
    with col_left:
        fig_demand = px.bar(
            x=[f"{8+i:02d}:00" for i in range(len(hourly_demand))],
            y=hourly_demand,
            labels={"x": "Shift Hour", "y": "Predicted Orders"},
            title="LightGBM Forecasted Hourly Demand",
        )
        st.plotly_chart(fig_demand, use_container_width=True)

    with col_right:
        fig_dist = go.Figure()
        fig_dist.add_trace(go.Histogram(x=sim_res["std_lead_times"], name="Standard Orders", opacity=0.7))
        fig_dist.add_trace(go.Histogram(x=sim_res["vip_lead_times"], name="VIP Priority Orders", opacity=0.75))
        fig_dist.add_vline(x=sla_limit, line_dash="dash", line_color="red", annotation_text="SLA Limit")
        fig_dist.update_layout(barmode="overlay", title="Lead Time Distribution (VIP vs. Standard)", xaxis_title="Minutes")
        st.plotly_chart(fig_dist, use_container_width=True)

with tab2:
    n_trials = st.slider("Optuna NSGA-II Trials", 15, 80, 30)
    if st.button("Compute Cost vs. SLA Pareto Frontier", type="primary"):
        with st.spinner("Running multi-objective NSGA-II optimization..."):
            opt_res = requests.post(f"{API_URL}/api/v1/optimize", json={
                "base_config": sim_payload, "n_trials": n_trials
            }).json()

        df_pareto = pd.DataFrame(opt_res["pareto_frontier"])
        fig_pareto = px.scatter(
            df_pareto,
            x="total_cost_eur",
            y="p99_lead_time_mins",
            hover_data=["num_pickers", "num_pack_stations"],
            title="Pareto Frontier: Total Shift Cost vs. P99 Lead Time",
            labels={"total_cost_eur": "Total Shift Cost (EUR)", "p99_lead_time_mins": "P99 Lead Time (mins)"},
        )
        fig_pareto.update_traces(marker=dict(size=12))
        st.plotly_chart(fig_pareto, use_container_width=True)
        st.dataframe(df_pareto, use_container_width=True)