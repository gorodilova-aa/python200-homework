# =======================================================================
# Project — Extract + Load Pipeline
# =======================================================================
""" 
This script that implements a complete Extract + Load pipeline: 
- fetches 2023 daily weather data from the Open-Meteo API for Novosibirsk (Russia)
- loads data into Supabase weather_raw table.
"""

import os
from typing import Any, Dict, List
from dotenv import load_dotenv
import requests
from supabase import Client, create_client


# -----------------------------------------------------------------------
# --- Step 1: Extract ---
# -----------------------------------------------------------------------

def extract_weather_data(latitude: float, longitude: float, start_date: str, end_date: str) -> dict:
    """Fetches daily historical weather data from the Open-Meteo archive API."""
   
    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "start_date": start_date,
        "end_date": end_date,
        "daily": [
            "temperature_2m_max",
            "temperature_2m_min",
            "precipitation_sum",
            "wind_speed_10m_max",
        ],
        "timezone": "auto",
    }

    response = requests.get(url, params=params)
    response.raise_for_status()

    data = response.json()
    print(f"Status Code: {response.status_code}")
    print(f"Retrieved data for coords: ({data.get('latitude')}, {data.get('longitude')})")
    print(f"Timezone: {data.get('timezone')}")
    print(f"Available daily keys: {list(data.get('daily', {}).keys())}")
    print(f"Number of records retrieved: {len(data.get('daily', {}).get('time', []))}\n")

    return data

# We choose the city Novosibirsk, Russia
latitude_NSK = 55.01
longitude_NSK = 82.56
start_date = "2023-01-01"
end_date = "2023-12-31"

print("--- Step 1: Extract ---")
extracted_data_NSK = extract_weather_data(latitude_NSK, longitude_NSK, start_date, end_date)




# -----------------------------------------------------------------------
# --- Step 2: Transform ---
# -----------------------------------------------------------------------

# Convert the API response from columnar format into a list of row dictionaries. 
# Each dictionary should have keys that exactly match the column names in weather_raw.

def transform_weather_data(raw_data: dict) -> List[Dict[str, Any]]:
    """Transforms API columnar response format into a list of row dictionaries
    matching the exact schema of 'weather_raw'.
    """
    daily = raw_data.get("daily", {})
    dates = daily.get("time", [])
    temp_max = daily.get("temperature_2m_max", [])
    temp_min = daily.get("temperature_2m_min", [])
    precip = daily.get("precipitation_sum", [])
    wind = daily.get("wind_speed_10m_max", [])

    records = []
    for i in range(len(dates)):
        record = {
            "date": dates[i],
            "temperature_2m_max": temp_max[i],
            "temperature_2m_min": temp_min[i],
            "precipitation_sum": precip[i],
            "wind_speed_10m_max": wind[i],
        }
        records.append(record)

    return records

print("--- Step 2: Transform ---")
records_NSK = transform_weather_data(extracted_data_NSK)
print(f"Total records transformed: {len(records_NSK)}")

if records_NSK:
    print(f"First record: {records_NSK[0]}")
    print(f"Last record:  {records_NSK[-1]}")
print()







# how many records do you expect for a full year, and how many did you get? 
# If the numbers differ, what might explain the discrepancy?
# - 2023 is not a leap year, so we expect 365 records and we got exactly that many. 
# - If the number of records differs from the expected count, it could be due to data availability issues or API limitations.