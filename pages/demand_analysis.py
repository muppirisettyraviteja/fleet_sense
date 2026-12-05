
import streamlit as st
import duckdb
import pandas as pd
import plotly.express as px
from datetime import date

st.set_page_config(
    page_title="Demand Analysis",
    page_icon="📊",
    layout="wide"
)

con = duckdb.connect(
    r"C:\Users\Ravi teja\Innomatics\fleet_sense\fleetsense.duckdb",
    read_only=True
)

st.title("📊 Demand Analysis")
st.caption("NYC Yellow Taxi | Trip Demand Patterns – 2024")

# ---------------- FILTERS ----------------

st.sidebar.header("Demand Filters")

start_date, end_date = st.sidebar.date_input(
    "Pickup Date Range",
    value=(date(2024, 1, 1), date(2024, 12, 31)),
    min_value=date(2024, 1, 1),
    max_value=date(2024, 12, 31),
    key="demand_dates"
)

boroughs = con.execute("""
    SELECT DISTINCT Borough
    FROM dim_zones
    ORDER BY Borough
""").fetchdf()["Borough"].tolist()

borough = st.sidebar.selectbox(
    "Select Borough",
    ["All Boroughs"] + boroughs,
    key="demand_borough"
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

# ---------------- HOURLY DEMAND ----------------

hourly = con.execute(f"""
    SELECT
        EXTRACT(HOUR FROM f.tpep_pickup_datetime) AS pickup_hour,
        COUNT(*) AS total_trips,
        ROUND(AVG(f.total_amount), 2) AS avg_trip_amount
    FROM fact_trips f
    JOIN dim_zones z
        ON f.PULocationID = z.LocationID
    WHERE {where_clause}
    GROUP BY pickup_hour
    ORDER BY pickup_hour
""", params).fetchdf()

st.subheader("Hourly Taxi Demand")

fig1 = px.line(
    hourly,
    x="pickup_hour",
    y="total_trips",
    markers=True,
    title="Trips by Hour of the Day"
)

fig1.update_layout(
    xaxis_title="Hour (0–23)",
    yaxis_title="Number of Trips",
    xaxis=dict(dtick=1)
)

st.plotly_chart(fig1, use_container_width=True)

# ---------------- DAILY DEMAND ----------------

daily = con.execute(f"""
    SELECT
        DAYOFWEEK(f.tpep_pickup_datetime) AS day_number,
        DAYNAME(f.tpep_pickup_datetime) AS day_name,
        COUNT(*) AS total_trips,
        ROUND(SUM(f.total_amount), 2) AS total_revenue
    FROM fact_trips f
    JOIN dim_zones z
        ON f.PULocationID = z.LocationID
    WHERE {where_clause}
    GROUP BY day_number, day_name
    ORDER BY day_number
""", params).fetchdf()

st.subheader("Daily Taxi Demand")

fig2 = px.bar(
    daily,
    x="day_name",
    y="total_trips",
    text_auto=".3s",
    title="Trips by Day of the Week"
)

fig2.update_layout(
    xaxis_title="Day",
    yaxis_title="Number of Trips"
)

st.plotly_chart(fig2, use_container_width=True)

# ---------------- MONTHLY DEMAND ----------------

monthly = con.execute(f"""
    SELECT
        f.source_month,
        COUNT(*) AS total_trips,
        ROUND(SUM(f.total_amount), 2) AS total_revenue
    FROM fact_trips f
    JOIN dim_zones z
        ON f.PULocationID = z.LocationID
    WHERE {where_clause}
    GROUP BY f.source_month
    ORDER BY f.source_month
""", params).fetchdf()

st.subheader("Monthly Taxi Demand")

fig3 = px.bar(
    monthly,
    x="source_month",
    y="total_trips",
    text_auto=".3s",
    title="Monthly Trip Volume"
)

fig3.update_layout(
    xaxis_title="Month",
    yaxis_title="Number of Trips"
)

st.plotly_chart(fig3, use_container_width=True)

# ---------------- TRIP DURATION ----------------

duration = con.execute(f"""
    SELECT
        EXTRACT(HOUR FROM f.tpep_pickup_datetime) AS pickup_hour,
        ROUND(
            AVG(
                EPOCH(
                    f.tpep_dropoff_datetime -
                    f.tpep_pickup_datetime
                ) / 60
            ), 2
        ) AS avg_duration
    FROM fact_trips f
    JOIN dim_zones z
        ON f.PULocationID = z.LocationID
    WHERE {where_clause}
      AND f.tpep_dropoff_datetime > f.tpep_pickup_datetime
    GROUP BY pickup_hour
    ORDER BY pickup_hour
""", params).fetchdf()

st.subheader("Average Trip Duration by Hour")

fig4 = px.line(
    duration,
    x="pickup_hour",
    y="avg_duration",
    markers=True,
    title="Average Trip Duration (Minutes)"
)

fig4.update_layout(
    xaxis_title="Pickup Hour",
    yaxis_title="Duration (Minutes)",
    xaxis=dict(dtick=1)
)

st.plotly_chart(fig4, use_container_width=True)

# ---------------- DATA TABLE ----------------

st.subheader("Daily Demand Summary")

st.dataframe(
    daily,
    use_container_width=True,
    hide_index=True
)

con.close()
