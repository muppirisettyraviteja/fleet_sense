
import streamlit as st
import duckdb
import pandas as pd
import plotly.express as px
from datetime import date

st.title("📍 Pickup Zone Analysis")
st.caption("Zone-wise trip demand and revenue performance")

con = duckdb.connect(
    r"C:\Users\Ravi teja\Innomatics\fleet_sense\fleetsense.duckdb",
    read_only=True
)

# Filters
st.sidebar.header("Zone Analysis Filters")

start_date, end_date = st.sidebar.date_input(
    "Pickup Date Range",
    value=(date(2024, 1, 1), date(2024, 12, 31)),
    min_value=date(2024, 1, 1),
    max_value=date(2024, 12, 31),
    key="zone_dates"
)

boroughs = con.execute("""
    SELECT DISTINCT Borough
    FROM dim_zones
    ORDER BY Borough
""").fetchdf()["Borough"].tolist()

borough = st.sidebar.selectbox(
    "Select Borough",
    ["All Boroughs"] + boroughs,
    key="zone_borough"
)

conditions = [
    "f.source_month = STRFTIME(f.tpep_pickup_datetime, '%Y-%m')",
    "CAST(f.tpep_pickup_datetime AS DATE) BETWEEN ? AND ?"
]

params = [start_date, end_date]

if borough != "All Boroughs":
    conditions.append("z.Borough = ?")
    params.append(borough)

where_clause = " AND ".join(conditions)

# Zone aggregation
zone_data = con.execute(f"""
    SELECT
        z.Borough,
        z.Zone,
        COUNT(*) AS total_trips,
        ROUND(SUM(f.total_amount), 2) AS total_revenue,
        ROUND(AVG(f.total_amount), 2) AS avg_trip_amount
    FROM fact_trips f
    JOIN dim_zones z
        ON f.PULocationID = z.LocationID
    WHERE {where_clause}
    GROUP BY z.Borough, z.Zone
""", params).fetchdf()

# Top 10 by trips
st.subheader("Top 10 Pickup Zones – Trip Demand")

top_trips = zone_data.nlargest(10, "total_trips")

fig1 = px.bar(
    top_trips.sort_values("total_trips"),
    x="total_trips",
    y="Zone",
    color="Borough",
    orientation="h",
    title="Top 10 Zones by Number of Trips"
)

st.plotly_chart(fig1, use_container_width=True)

# Top 10 by revenue
st.subheader("Top 10 Pickup Zones – Revenue")

top_revenue = zone_data.nlargest(10, "total_revenue")

fig2 = px.bar(
    top_revenue.sort_values("total_revenue"),
    x="total_revenue",
    y="Zone",
    color="Borough",
    orientation="h",
    title="Top 10 Zones by Revenue"
)

st.plotly_chart(fig2, use_container_width=True)

# Borough revenue
st.subheader("Borough-wise Revenue")

borough_data = (
    zone_data.groupby("Borough", as_index=False)
    .agg(
        total_revenue=("total_revenue", "sum"),
        total_trips=("total_trips", "sum")
    )
)

fig3 = px.bar(
    borough_data.sort_values("total_revenue", ascending=False),
    x="Borough",
    y="total_revenue",
    title="Revenue by Borough",
    text_auto=".3s"
)

st.plotly_chart(fig3, use_container_width=True)

# Detailed table
st.subheader("Zone Performance Details")

st.dataframe(
    zone_data.sort_values("total_trips", ascending=False),
    use_container_width=True,
    hide_index=True
)

con.close()
