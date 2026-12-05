
def get_boroughs(con):

    return con.execute("""
        SELECT DISTINCT Borough
        FROM dim_zones
        ORDER BY Borough
    """).fetchdf()["Borough"].tolist()


def get_zones(con, borough=None):

    if borough and borough != "All Boroughs":

        return con.execute("""
            SELECT DISTINCT Zone
            FROM dim_zones
            WHERE Borough = ?
            ORDER BY Zone
        """, [borough]).fetchdf()["Zone"].tolist()

    return con.execute("""
        SELECT DISTINCT Zone
        FROM dim_zones
        ORDER BY Zone
    """).fetchdf()["Zone"].tolist()


def get_overview_kpis(con, where_clause, params):

    return con.execute(f"""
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


def get_monthly_summary(con, where_clause, params):

    return con.execute(f"""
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
