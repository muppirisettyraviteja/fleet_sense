
import streamlit as st
import duckdb
import pandas as pd
import plotly.express as px
from datetime import date

st.set_page_config(
    page_title="Revenue Analysis",
    page_icon="💰",
    layout="wide"
)

con = duckdb.connect(
    r"C:\Users\Ravi teja\Innomatics\fleet_sense\fleetsense.duckdb",
    read_only=True
)

st.title("💰 Revenue Analysis")
st.caption("NYC Yellow Taxi | Revenue Performance – 2024")

# ---------------- FILTERS ----------------

st.sidebar.header("Revenue Filters")

start_date, end_date = st.sidebar.date_input(
    "Pickup Date Range",
    value=(date(2024, 1, 1), date(2024, 12, 31)),
    min_value=date(2024, 1, 1),
    max_value=date(2024, 12, 31),
    key="revenue_dates"
)

boroughs = con.execute("""
    SELECT DISTINCT Borough
    FROM dim_zones
    ORDER BY Borough
""").fetchdf()["Borough"].tolist()

borough = st.sidebar.selectbox(
    "Select Borough",
    ["All Boroughs"] + boroughs,
    key="revenue_borough"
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

# ---------------- REVENUE KPIs ----------------

kpi = con.execute(f"""
    SELECT
        SUM(f.total_amount) AS total_revenue,
        SUM(f.fare_amount) AS fare_revenue,
        SUM(f.tip_amount) AS tip_revenue,
        SUM(f.tolls_amount) AS toll_revenue
    FROM fact_trips f
    JOIN dim_zones z
        ON f.PULocationID = z.LocationID
    WHERE {where_clause}
""", params).fetchdf()

st.subheader("Revenue Overview")

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Total Revenue",
    f"${kpi.iloc[0, 0] / 1e6:.2f}M"
)

c2.metric(
    "Fare Revenue",
    f"${kpi.iloc[0, 1] / 1e6:.2f}M"
)

c3.metric(
    "Tip Revenue",
    f"${kpi.iloc[0, 2] / 1e6:.2f}M"
)

c4.metric(
    "Toll Revenue",
    f"${kpi.iloc[0, 3] / 1e6:.2f}M"
)

st.divider()

# ---------------- MONTHLY REVENUE ----------------

st.subheader("Monthly Revenue Trend")

monthly = con.execute(f"""
    SELECT
        f.source_month,
        SUM(f.total_amount) AS total_revenue,
        SUM(f.fare_amount) AS fare_revenue,
        SUM(f.tip_amount) AS tip_revenue
    FROM fact_trips f
    JOIN dim_zones z
        ON f.PULocationID = z.LocationID
    WHERE {where_clause}
    GROUP BY f.source_month
    ORDER BY f.source_month
""", params).fetchdf()

fig1 = px.line(
    monthly,
    x="source_month",
    y=["total_revenue", "fare_revenue", "tip_revenue"],
    markers=True,
    title="Monthly Revenue Components"
)

st.plotly_chart(fig1, use_container_width=True)

# ---------------- REVENUE BREAKDOWN ----------------

st.subheader("Revenue Component Breakdown")

components = con.execute(f"""
    SELECT
        SUM(f.fare_amount) AS Fare,
        SUM(f.tip_amount) AS Tips,
        SUM(f.tolls_amount) AS Tolls,
        SUM(f.extra) AS Extra,
        SUM(f.mta_tax) AS MTA_Tax,
        SUM(f.improvement_surcharge) AS Improvement_Surcharge,
        SUM(f.congestion_surcharge) AS Congestion_Surcharge,
        SUM(f.Airport_fee) AS Airport_Fee
    FROM fact_trips f
    JOIN dim_zones z
        ON f.PULocationID = z.LocationID
    WHERE {where_clause}
""", params).fetchdf()

component_data = components.T.reset_index()
component_data.columns = ["Component", "Revenue"]

fig2 = px.bar(
    component_data,
    x="Component",
    y="Revenue",
    title="Revenue by Component",
    text_auto=".3s"
)

st.plotly_chart(fig2, use_container_width=True)

# ---------------- CR-1 ANALYSIS ----------------

st.divider()
st.subheader("CR-1: Revenue With vs Without Charges")

cr1 = con.execute(f"""
    SELECT
        z.Borough,
        z.Zone,

        COUNT(*) AS total_trips,

        ROUND(SUM(f.total_amount), 2)
            AS revenue_with_charges,

        ROUND(SUM(
            f.total_amount
            - COALESCE(f.tolls_amount, 0)
            - COALESCE(f.extra, 0)
            - COALESCE(f.improvement_surcharge, 0)
            - COALESCE(f.congestion_surcharge, 0)
            - COALESCE(f.Airport_fee, 0)
        ), 2) AS revenue_without_charges,

        ROUND(SUM(
            COALESCE(f.tolls_amount, 0)
            + COALESCE(f.extra, 0)
            + COALESCE(f.improvement_surcharge, 0)
            + COALESCE(f.congestion_surcharge, 0)
            + COALESCE(f.Airport_fee, 0)
        ), 2) AS charges_difference

    FROM fact_trips f

    JOIN dim_zones z
        ON f.PULocationID = z.LocationID

    WHERE {where_clause}

    GROUP BY z.Borough, z.Zone

    ORDER BY revenue_with_charges DESC
""", params).fetchdf()

cr1_top = cr1.head(10)

fig3 = px.bar(
    cr1_top.sort_values("revenue_with_charges"),
    x="revenue_with_charges",
    y="Zone",
    color="Borough",
    orientation="h",
    title="Top 10 Zones by Revenue Including Charges"
)

st.plotly_chart(fig3, use_container_width=True)

st.subheader("CR-1 Zone-wise Revenue Details")

st.dataframe(
    cr1,
    use_container_width=True,
    hide_index=True
)

# ---------------- PAYMENT TYPE ----------------

st.divider()
st.subheader("Payment Type Analysis")

payment = con.execute(f"""
    SELECT
        f.payment_type,
        COUNT(*) AS total_trips,
        ROUND(SUM(f.total_amount), 2) AS total_revenue,
        ROUND(AVG(f.total_amount), 2) AS avg_trip_amount,
        ROUND(AVG(f.tip_amount), 2) AS avg_tip
    FROM fact_trips f
    JOIN dim_zones z
        ON f.PULocationID = z.LocationID
    WHERE {where_clause}
    GROUP BY f.payment_type
    ORDER BY total_trips DESC
""", params).fetchdf()

fig4 = px.pie(
    payment,
    names="payment_type",
    values="total_trips",
    title="Trip Distribution by Payment Type",
    hole=0.4
)

st.plotly_chart(fig4, use_container_width=True)

st.dataframe(
    payment,
    use_container_width=True,
    hide_index=True
)

con.close()
