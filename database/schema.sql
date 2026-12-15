
CREATE TABLE IF NOT EXISTS bike_station_status (
    station_id TEXT PRIMARY KEY,
    num_bikes_available INTEGER,
    num_docks_available INTEGER,
    is_renting INTEGER,
    is_returning INTEGER,
    last_reported TIMESTAMP,
    ingested_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS bike_station_information (
    station_id TEXT PRIMARY KEY,
    name TEXT,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    capacity INTEGER
);

CREATE TABLE IF NOT EXISTS bike_station_analytics (
    is_renting INTEGER,
    is_returning INTEGER,
    total_stations INTEGER,
    total_bikes INTEGER,
    total_docks INTEGER,
    avg_availability DOUBLE PRECISION
);
