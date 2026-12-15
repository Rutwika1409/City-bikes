from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
STAGED_DIR = PROJECT_ROOT / "data" / "staged"

st.set_page_config(page_title="Citi Bike Dashboard", layout="wide")
st.title("Citi Bike Station Dashboard")
st.caption("Live station availability from the latest processed ETL run.")


def read_parquet(folder_name):
    parquet_path = STAGED_DIR / f"{folder_name}.parquet"
    if not parquet_path.exists():
        st.error(
            f"Processed data is missing: {parquet_path}. "
            "Run `python main.py` first."
        )
        st.stop()
    return pd.read_parquet(parquet_path)


combined = read_parquet("station_status_combined")
analytics_path = STAGED_DIR / "station_analytics.parquet"
analytics = (
    pd.read_parquet(analytics_path)
    if analytics_path.exists()
    else pd.DataFrame()
)

st.sidebar.header("Filters")
if st.sidebar.button("Refresh data"):
    st.rerun()

renting_filter = st.sidebar.selectbox(
    "Rental status",
    ("All stations", "Renting", "Not renting"),
)
filtered = combined.copy()
if renting_filter != "All stations":
    renting = pd.to_numeric(filtered["is_renting"], errors="coerce")
    filtered = filtered[renting == (1 if renting_filter == "Renting" else 0)]

search = st.sidebar.text_input("Search station name").strip()
if search:
    filtered = filtered[
        filtered["name"].fillna("").str.contains(search, case=False, regex=False)
    ]

station_count = len(filtered)
available_bikes = pd.to_numeric(
    filtered["num_bikes_available"], errors="coerce"
).fillna(0).sum()
available_docks = pd.to_numeric(
    filtered["num_docks_available"], errors="coerce"
).fillna(0).sum()
availability = pd.to_numeric(
    filtered["availability_ratio"], errors="coerce"
).mean()

metric_columns = st.columns(4)
metric_columns[0].metric("Stations shown", f"{station_count:,}")
metric_columns[1].metric("Bikes available", f"{available_bikes:,.0f}")
metric_columns[2].metric("Docks available", f"{available_docks:,.0f}")
metric_columns[3].metric(
    "Average bike availability",
    f"{availability:.1f}%" if pd.notna(availability) else "N/A",
)

if "ingested_at" in combined:
    latest_ingestion = pd.to_datetime(
        combined["ingested_at"], errors="coerce"
    ).max()
    if pd.notna(latest_ingestion):
        st.caption(f"Processed at {latest_ingestion}")

if filtered.empty:
    st.info("No stations match the selected filters.")
else:
    chart_column, map_column = st.columns(2)
    with chart_column:
        st.subheader("Stations with the most available bikes")
        top_stations = filtered.nlargest(10, "num_bikes_available")
        st.bar_chart(
            top_stations.set_index("name")[["num_bikes_available"]],
            horizontal=True,
        )

    with map_column:
        st.subheader("Station locations")
        map_data = filtered[["lat", "lon"]].copy()
        map_data["lat"] = pd.to_numeric(map_data["lat"], errors="coerce")
        map_data["lon"] = pd.to_numeric(map_data["lon"], errors="coerce")
        map_data = map_data.dropna()
        if map_data.empty:
            st.info("No station coordinates are available for the selected filters.")
        else:
            st.map(map_data)

    st.subheader("Station details")
    display_columns = [
        "station_id",
        "name",
        "num_bikes_available",
        "num_docks_available",
        "capacity",
        "availability_ratio",
        "is_renting",
        "is_returning",
        "last_reported",
    ]
    st.dataframe(
        filtered[[column for column in display_columns if column in filtered]],
        hide_index=True,
        width="stretch",
    )

if not analytics.empty:
    st.subheader("Availability summary")
    st.dataframe(analytics, hide_index=True, width="stretch")
