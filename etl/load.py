import json
import os
from pathlib import Path

import requests
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

BATCH_SIZE = 500


def save_parquet(df, path):
    output_path = (PROJECT_ROOT / path).with_suffix(".parquet")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.toPandas().to_parquet(output_path, index=False)


def _supabase_settings():
    supabase_url = os.getenv("SUPABASE_URL")
    secret_key = os.getenv("SUPABASE_SECRET_KEY")
    if not supabase_url or not secret_key:
        raise ValueError(
            "SUPABASE_URL and SUPABASE_SECRET_KEY must be configured in .env"
        )

    return (
        f"{supabase_url.rstrip('/')}/rest/v1",
        {
            "apikey": secret_key,
            "Authorization": f"Bearer {secret_key}",
            "Content-Type": "application/json",
            "Prefer": "return=minimal",
        },
    )


def _records(df, columns):
    pandas_df = df.select(*columns).toPandas()
    return json.loads(pandas_df.to_json(orient="records", date_format="iso"))


def _post_records(
    tables_url,
    headers,
    table_name,
    records,
    conflict_columns=None,
):
    if not records:
        return

    params = {}
    request_headers = headers.copy()
    if conflict_columns:
        params["on_conflict"] = ",".join(conflict_columns)
        request_headers["Prefer"] = "resolution=merge-duplicates,return=minimal"

    for offset in range(0, len(records), BATCH_SIZE):
        response = requests.post(
            f"{tables_url}/{table_name}",
            params=params,
            headers=request_headers,
            json=records[offset:offset + BATCH_SIZE],
            timeout=60,
        )
        response.raise_for_status()


def load_to_supabase(df, table_name, columns, conflict_columns=None):
    tables_url, headers = _supabase_settings()
    _post_records(
        tables_url,
        headers,
        table_name,
        _records(df, columns),
        conflict_columns,
    )


def load_data(status, info, combined, analytics):
    save_parquet(status, Path("data") / "staged" / "station_status")
    save_parquet(info, Path("data") / "staged" / "station_information")
    save_parquet(
        combined,
        Path("data") / "staged" / "station_status_combined",
    )
    save_parquet(
        analytics,
        Path("data") / "staged" / "station_analytics",
    )

    load_to_supabase(
        status,
        "bike_station_status",
        [
            "station_id",
            "num_bikes_available",
            "num_docks_available",
            "is_renting",
            "is_returning",
            "last_reported",
            "ingested_at",
        ],
        conflict_columns=["station_id"],
    )
    info_for_supabase = (
        info
        .withColumnRenamed("lat", "latitude")
        .withColumnRenamed("lon", "longitude")
    )
    load_to_supabase(
        info_for_supabase,
        "bike_station_information",
        ["station_id", "name", "latitude", "longitude", "capacity"],
        conflict_columns=["station_id"],
    )
    load_analytics(analytics)


def load_analytics(analytics):
    tables_url, headers = _supabase_settings()
    table_url = f"{tables_url}/bike_station_analytics"

    for filter_value in ("not.is.null", "is.null"):
        response = requests.delete(
            table_url,
            params={"is_renting": filter_value},
            headers=headers,
            timeout=60,
        )
        response.raise_for_status()

    _post_records(
        tables_url,
        headers,
        "bike_station_analytics",
        _records(
            analytics,
            [
                "is_renting",
                "is_returning",
                "total_stations",
                "total_bikes",
                "total_docks",
                "avg_availability",
            ],
        ),
    )
