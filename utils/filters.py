def build_filters(start_date, end_date, borough=None, zone=None):

    conditions = [
        "f.source_month = STRFTIME(f.tpep_pickup_datetime, '%Y-%m')",
        "CAST(f.tpep_pickup_datetime AS DATE) BETWEEN ? AND ?"
    ]

    params = [start_date, end_date]

    if borough and borough != "All Boroughs":
        conditions.append("z.Borough = ?")
        params.append(borough)

    if zone and zone != "All Zones":
        conditions.append("z.Zone = ?")
        params.append(zone)

    return " AND ".join(conditions), params