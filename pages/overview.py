
import streamlit as st
import plotly.express as px
from datetime import date

from utils.database import get_connection
from utils.filters import build_filters
from utils.queries import (
    get_boroughs,
    get_zones,
    get_overview_kpis,
    get_monthly_summary
)

st.set_page_config(
    page_title="FleetSense Overview",
    page_icon="🚕",
    layout="wide"
)

st.title("🚕 FleetSense")
st.caption("NYC Yellow Taxi Analytics | 2024")

con = get_connection()

# Sidebar filters
st.sidebar.header("Dashboard Filters")

start_date, end_date = st.sidebar.date_input(
    "Pickup Date Range",
    value=(date(2024, 1, 1), date(2024, 12, 31)),
    min_value=date(2024, 1, 1),
    max_value=date(2024, 12, 31),
    key="overview_dates"
)

boroughs = get_boroughs(con)

borough = st.sidebar.selectbox(
    "Select Borough",
    ["All Boroughs"] + boroughs,
    key="overview_borough"
)

zones = get_zones(con, borough)

zone = st.sidebar.selectbox(
    "Select Pickup Zone",
    ["All Zones"] + zones,
    key="overview_zone"
)

# Apply filters
where_clause, params = build_filters(
    start_date,
    end_date,
    borough,
    zone
)

# KPI metrics
kpis = get_overview_kpis(
    con,
    where_clause,
    params
)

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

# Monthly analysis
monthly = get_monthly_summary(
    con,
    where_clause,
    params
)

col1, col2 = st.columns(2)

with col1:

    st.subheader("Monthly Revenue Trend")

    fig1 = px.line(
        monthly,
        x="source_month",
        y="total_revenue",
        markers=True
    )

    st.plotly_chart(
        fig1,
        use_container_width=True
    )

with col2:

    st.subheader("Monthly Trip Demand")

    fig2 = px.bar(
        monthly,
        x="source_month",
        y="total_trips"
    )

    st.plotly_chart(
        fig2,
        use_container_width=True
    )

con.close()
