
from pathlib import Path

from pyspark.sql.functions import (
    col,
    explode,
    current_timestamp,
    from_unixtime,
    round,
    count,
    avg,
    sum,
    when,
)


def latest_json(folder):
    files = sorted(Path(folder).glob("*.json"), key=lambda path: path.stat().st_mtime)
    if not files:
        raise FileNotFoundError(f"No JSON files found in {folder}")
    return str(files[-1])


def transform_data(spark):
    status_raw = spark.read.option(
        "multiLine",
        True,
    ).json(latest_json("data/raw/station_status"))
    info_raw = spark.read.option(
        "multiLine",
        True,
    ).json(latest_json("data/raw/station_information"))

    status = status_raw.select(
        explode(col("data.stations")).alias("station")
    ).select(
        col("station.station_id"),
        col("station.num_bikes_available"),
        col("station.num_docks_available"),
        col("station.is_installed"),
        col("station.is_renting"),
        col("station.is_returning"),
        col("station.last_reported")
    )
    info = info_raw.select(
        explode(col("data.stations")).alias("station")
    ).select(
        col("station.station_id"),
        col("station.name"),
        col("station.lat"),
        col("station.lon"),
        col("station.capacity")
    )
    status = status.filter(col("station_id").isNotNull())
    info = info.filter(col("station_id").isNotNull())
    status = status.withColumn(
        "last_reported",
        from_unixtime(col("last_reported")).cast("timestamp")
    )
    status = status.filter(col("is_installed") == 1).drop("is_installed")
    status = status.coalesce(4).withColumn("ingested_at", current_timestamp())
    info = info.distinct()
    combined = status.join(
        info,
        on="station_id",
        how="inner"
    )
    combined = combined.withColumn(
        "availability_ratio",
        round(
            when(
                col("capacity") > 0,
                col("num_bikes_available") / col("capacity") * 100
            ),
            2
        )
    )
    combined = combined.repartition(4, "station_id")
    analytics = combined.groupBy(
        "is_renting",
        "is_returning"
    ).agg(
        count("*").alias("total_stations"),
        sum("num_bikes_available").alias("total_bikes"),
        sum("num_docks_available").alias("total_docks"),
        round(
            avg("availability_ratio"), 2
        ).alias("avg_availability")
    )
    analytics = analytics.orderBy(col("total_bikes").desc())
    return status, info, combined, analytics
