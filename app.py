
import streamlit as st
import duckdb
import pandas as pd
import plotly.express as px
from datetime import date

st.set_page_config(
    page_title="FleetSense Analytics",
    page_icon="🚕",
    layout="wide"
)

con = duckdb.connect(
    r"C:\Users\Ravi teja\Innomatics\fleet_sense\fleetsense.duckdb",
    read_only=True
)

st.title("🚕 FleetSense")
st.caption("NYC Yellow Taxi Analytics | 2024")

# ---------------- GLOBAL FILTERS ----------------

st.sidebar.header("Dashboard Filters")

start_date, end_date = st.sidebar.date_input(
    "Pickup Date Range",
    value=(date(2024, 1, 1), date(2024, 12, 31)),
    min_value=date(2024, 1, 1),
    max_value=date(2024, 12, 31)
)

boroughs = con.execute("""
    SELECT DISTINCT Borough
    FROM dim_zones
    ORDER BY Borough
""").fetchdf()["Borough"].tolist()

selected_borough = st.sidebar.selectbox(
    "Select Borough",
    ["All Boroughs"] + boroughs
)

if selected_borough == "All Boroughs":
    zones = con.execute("""
        SELECT DISTINCT Zone
        FROM dim_zones
        ORDER BY Zone
    """).fetchdf()["Zone"].tolist()
else:
    zones = con.execute("""
        SELECT DISTINCT Zone
        FROM dim_zones
        WHERE Borough = ?
        ORDER BY Zone
    """, [selected_borough]).fetchdf()["Zone"].tolist()

selected_zone = st.sidebar.selectbox(
    "Select Pickup Zone",
    ["All Zones"] + zones
)

# ---------------- FILTER CONDITIONS ----------------

conditions = [
    "f.source_month = STRFTIME(f.tpep_pickup_datetime, '%Y-%m')",
    "CAST(f.tpep_pickup_datetime AS DATE) BETWEEN ? AND ?"
]

params = [start_date, end_date]

if selected_borough != "All Boroughs":
    conditions.append("z.Borough = ?")
    params.append(selected_borough)

if selected_zone != "All Zones":
    conditions.append("z.Zone = ?")
    params.append(selected_zone)

where_clause = " AND ".join(conditions)

# ---------------- KPI METRICS ----------------

kpis = con.execute(f"""
    SELECT
        COUNT(*) AS total_trips,
        SUM(f.total_amount) AS total_revenue,
        AVG(f.total_amount) AS avg_fare,
        SUM(f.tip_amount) AS total_tips
    FROM fact_trips f
    JOIN dim_zones z
        ON f.PULocationID = z.LocationID
    WHERE {where_clause}
""", params).fetchdf()

st.subheader("Business Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Trips",
    f"{kpis.iloc[0, 0] / 1_000_000:.2f}M"
)

col2.metric(
    "Total Revenue",
    f"${kpis.iloc[0, 1] / 1_000_000_000:.2f}B"
)

col3.metric(
    "Average Trip Amount",
    f"${kpis.iloc[0, 2]:.2f}"
)

col4.metric(
    "Total Tips",
    f"${kpis.iloc[0, 3] / 1_000_000:.2f}M"
)

st.divider()

# ---------------- MONTHLY ANALYSIS ----------------

monthly = con.execute(f"""
    SELECT
        f.source_month,
        COUNT(*) AS total_trips,
        SUM(f.total_amount) AS total_revenue
    FROM fact_trips f
    JOIN dim_zones z
        ON f.PULocationID = z.LocationID
    WHERE {where_clause}
    GROUP BY f.source_month
    ORDER BY f.source_month
""", params).fetchdf()

col1, col2 = st.columns(2)

with col1:
    st.subheader("Monthly Revenue Trend")

    fig = px.line(
        monthly,
        x="source_month",
        y="total_revenue",
        markers=True,
        title="Monthly Revenue"
    )

    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.subheader("Monthly Trip Demand")

    fig2 = px.bar(
        monthly,
        x="source_month",
        y="total_trips",
        title="Monthly Trips"
    )

    st.plotly_chart(fig2, use_container_width=True)

con.close()
