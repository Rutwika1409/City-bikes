
import requests
import json
import os
from datetime import datetime

STATUS_URL = "https://gbfs.citibikenyc.com/gbfs/en/station_status.json"
INFO_URL = "https://gbfs.citibikenyc.com/gbfs/en/station_information.json"


def fetch_api_data(url):
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    return response.json()


def save_raw_data(data, folder, filename):
    os.makedirs(folder, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath = os.path.join(folder, f"{filename}_{timestamp}.json")
    with open(filepath, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)


def extract_data():
    status_data = fetch_api_data(STATUS_URL)
    save_raw_data(
        status_data,
        "data/raw/station_status",
        "station_status"
    )
    info_data = fetch_api_data(INFO_URL)
    save_raw_data(
        info_data,
        "data/raw/station_information",
        "station_information"
    )


if __name__ == "__main__":
    extract_data()
