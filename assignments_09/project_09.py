# video link: https://youtu.be/T_-SbfFJUQg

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
# --- Supabase Connection ---
# -----------------------------------------------------------------------

def get_client() -> Client:
    """Loads Supabase credentials from environment variables and returns a Supabase client.

    Raises:
        ValueError: If either SUPABASE_URL or SUPABASE_KEY is missing.
    """
    
    load_dotenv()  # reads .env and sets environment variables

    SUPABASE_URL = os.getenv("SUPABASE_URL")
    SUPABASE_KEY = os.getenv("SUPABASE_KEY")

    # Raise a clear error if either variable is missing
    if not SUPABASE_URL:
        raise ValueError("Missing environment variable: 'SUPABASE_URL'")
    if not SUPABASE_KEY:
        raise ValueError("Missing environment variable: 'SUPABASE_KEY'")

    return create_client(SUPABASE_URL, SUPABASE_KEY)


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


# -----------------------------------------------------------------------
# --- Step 3: Load ---
# -----------------------------------------------------------------------

def safe_upsert(supabase: Client, records: List[Dict[str, Any]]):
    """Upserts a list of records into 'weather_raw' using 'date' as the conflict key,
    and prints the number of rows affected.

    Args:
        supabase: Authenticated Supabase client instance.
        records: List of dictionaries representing weather records.

    Returns:
        The response data containing the upserted records.
    """
    if not records:
        print("No records provided to upsert.")
        return []

    response = (
        supabase.table("weather_raw")
        .upsert(records, on_conflict="date")
        .execute()
    )

    rows_affected = len(response.data) if response.data else 0
    print(f"Successfully upserted {rows_affected} row(s) into weather_raw.")

    return response.data


# ------------------------------------------------------------------------
# -- Step 4: Verify ---
# ------------------------------------------------------------------------

def verify_pipeline(supabase: Client):
    """Step 4: Verify the loaded data in weather_raw.

    1. Prints the total number of rows.
    2. Prints the earliest and latest dates.
    3. Prints the row for 2023-07-04 (or the nearest date if missing).
    """
    
    # 1. Total row count and date range (ordered by date)
    date_query = (
        supabase.table("weather_raw")
        .select("date")
        .order("date", desc=False)
        .execute()
    )

    rows = date_query.data or []
    total_rows = len(rows)
    print(f"1. Total rows in 'weather_raw': {total_rows}")

    if rows:
        earliest_date = rows[0]["date"]
        latest_date = rows[-1]["date"]
        print(f"2. Date range: Earliest = {earliest_date}, Latest = {latest_date}")
    else:
        print("2. Date range: No records found in 'weather_raw'.")

    # 3. Query the specific row for 2023-07-04
    target_date = "2023-07-04"
    july_fourth_query = (
        supabase.table("weather_raw")
        .select("*")
        .eq("date", target_date)
        .execute()
    )

    if july_fourth_query.data:
        print(f"3. Record for {target_date}:")
        print(july_fourth_query.data[0])
    else:
        # Fallback to nearest date if 2023-07-04 is absent
        fallback_query = (
            supabase.table("weather_raw")
            .select("*")
            .gte("date", "2023-07-01")
            .order("date", desc=False)
            .limit(1)
            .execute()
        )
        print(f"3. Record for {target_date} missing. Nearest date:")
        print(fallback_query.data[0] if fallback_query.data else "None found")



# ========================================================================

if __name__ == "__main__":

    # Call the function to load the client
    supabase = get_client()
    print("\nSupabase client successfully created.\n")

    # We choose the city Novosibirsk, Russia
    latitude_NSK = 55.01
    longitude_NSK = 82.56
    start_date = "2023-01-01"
    end_date = "2023-12-31"

    print("\n--- Step 1: Extract ---")
    extracted_data_NSK = extract_weather_data(latitude_NSK, longitude_NSK, start_date, end_date)

    print("\n--- Step 2: Transform ---")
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
    
    
    print("\n--- Step 3: Load ---")
    safe_upsert(supabase, records_NSK)
    print("Data upsert complete.\n")
    
    # Run the script a second time and confirm the row count in weather_raw does not change. 
    # - we run the script again and checked the row count in the weather_raw table did not change. 
    # Add a comment: what does this tell you about idempotency?
    # - This confirms that the upsert operation is idempotent, 
    # - meaning that running the same operation multiple times does not change the result.

    print("\n--- Step 4: Verify ---")
    verify_pipeline(supabase)
    print()
