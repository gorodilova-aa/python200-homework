# video link https://youtu.be/4EGCq9I8vpM

# =======================================================================
# Project — The Double-Transform Pipeline
# =======================================================================
""" 
    A complete Prefect flow with four tasks that orchestrate 
    the full Extract + Load + Transform + Load pipeline.
"""


import os
from typing import Any, Dict, List
from urllib import response
from pathlib import Path
from prefect import flow, task
from supabase import Client, create_client
from weather_model import WeatherClassifier

from dotenv import load_dotenv
from openai import OpenAI
import requests


# -----------------------------------------------------------------------
# --- Supabase Connection ---
# -----------------------------------------------------------------------

def _get_supabase_client() -> Client:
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
# --- extract task ---
# -----------------------------------------------------------------------
""" 
    @task(retries=2, retry_delay_seconds=10)
    Calls the Open-Meteo historical archive API to fetch 2023 daily weather data for a city of your choice, using the same four variables as Week 4
    Uses raise_for_status()
    Converts the columnar API response into a list of row dictionaries
    Prints a confirmation with the record count
    Returns the list of row dicts
"""


def _parse_columnar_to_rows(raw_data: dict) -> List[Dict[str, Any]]:
    """Transforms API columnar response format into a list of row dictionaries"""
    daily = raw_data.get("daily", {})
    dates = daily.get("time", [])
    temp_max = daily.get("temperature_2m_max", [])
    temp_min = daily.get("temperature_2m_min", [])
    precip = daily.get("precipitation_sum", [])
    wind = daily.get("wind_speed_10m_max", [])

    records = []
    for i in range(len(dates)):
        records.append({
            "date": dates[i],
            "temperature_2m_max": temp_max[i],
            "temperature_2m_min": temp_min[i],
            "precipitation_sum": precip[i],
            "wind_speed_10m_max": wind[i],
        })
    return records

# By default 
# Novosibirsk, Russia & 2023 year
# latitude_NSK = 55.01
# longitude_NSK = 82.56

@task(retries=2, retry_delay_seconds=10)
def extract(
    latitude: float = 55.01,  
    longitude: float = 82.56,
    start_date: str = "2023-01-01",
    end_date: str = "2023-12-31",
) -> List[Dict[str, Any]]:
    """Fetches daily weather data and returns a list of row dicts."""
   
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

    raw_data_response = response.json()
    records = _parse_columnar_to_rows(raw_data_response)

    print(f"Extracted {len(records)} daily weather records.")
    return records


# -----------------------------------------------------------------------
# --- load_raw task ---
# -----------------------------------------------------------------------
""" 
    @task(retries=2, retry_delay_seconds=5)
    - Upserts the raw records into weather_raw using on_conflict="date"
    - Prints a confirmation with the upserted row count
"""
@task(retries=2, retry_delay_seconds=5)
def load_raw(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Upserts a list of records into 'weather_raw' using 'date' as the conflict key,
    and prints the number of rows affected.
    Args:
        records: List of dictionaries representing weather records.
    Returns:
        The response data containing the upserted records.
    """
    if not records:
        print("No records provided to upsert.")
        return []

    supabase = _get_supabase_client()
    response = (
        supabase.table("weather_raw")
        .upsert(records, on_conflict="date")
        .execute()
    )

    rows_affected = len(response.data) if response.data else 0
    print(f"Successfully upserted {rows_affected} row(s) into weather_raw.")

    return response.data


# -----------------------------------------------------------------------
# --- transform task ---
# -----------------------------------------------------------------------
"""
    @task
    - Performs an incremental check: fetches dates already in weather_enriched and skips them
    - Uses the WeatherClassifier component (loaded from models/weather_classifier.pkl) 
    to classify the unprocessed records, reading each Prediction's label and probability
    - Calls the OpenAI API to generate a one-sentence recommendation for each record
    - Handles LLM errors gracefully with a fallback string
    - Prints progress every 50 records
    - Returns the complete list of enrichment records
"""
SYSTEM_PROMPT = (
    "You are writing a one-sentence running recommendation for a daily weather summary app. "
    "You will receive weather conditions for a single day and a machine learning prediction "
    "about whether the day is good for running. "
    "Write exactly one sentence — direct, practical, and specific to the conditions. "
    "Do not use bullet points, headers, or phrases like 'Based on the data'."
)

def _make_user_message(row, good_for_running, confidence):
    prediction_text = "good for running" if good_for_running else "not ideal for running"
    return (
        f"Date: {row['date']}\n"
        f"High: {row['temperature_2m_max']}°C, Low: {row['temperature_2m_min']}°C\n"
        f"Precipitation: {row['precipitation_sum']} mm\n"
        f"Max wind speed: {row['wind_speed_10m_max']} km/h\n"
        f"Model prediction: {prediction_text} (confidence: {confidence:.0%})"
    )

def _validate_summary(text):
    text = text.strip()
    if not text:
        return None
    # Reject if more than two sentences (simple heuristic)
    sentences = [s for s in text.split(".") if s.strip()]
    if len(sentences) > 2:
        return None
    return text

@task
def transform() -> List[Dict[str, Any]]:
    """Transforms raw records read from weather_raw that are still not in weather_enriched
    into enriched records with classification (ML) and recommendations (LLM)."""

    # === get the supabase client ===
    supabase = _get_supabase_client()
    
    # === incremental check ===
    # Fetch all records from weather_raw
    raw_response = supabase.table("weather_raw").select("*").execute()
    raw_rows = raw_response.data or []

    # Fetch dates already in weather_enriched
    enriched_response_dates = supabase.table("weather_enriched").select("date").execute()
    enriched_dates = {row["date"] for row in (enriched_response_dates.data or [])}

    unprocessed_records = [row for row in raw_rows if row["date"] not in enriched_dates]

    print(f"Incremental check: {len(raw_rows)} total, {len(enriched_dates)} already enriched, {len(unprocessed_records)} to process.")

    if not unprocessed_records:
        print("All records are already enriched. Skipping ML and LLM steps.")
        return []

    # === ML predictions ===
    """ Working with 'unprocessed_records' to give prediction """

    # Load the pre-trained WeatherClassifier model
    classifier = WeatherClassifier("models/weather_classifier.pkl")
    predictions = classifier.predict(unprocessed_records)

    # ML Transform Summary
    good_count = sum(1 for p in predictions if p.label =="good")
    print(f"\nML Transform completed: {good_count}/{len(predictions)} days predicted good for running. ")

    # === LLM recommendations and building final enrichment_records ===
    env_path = Path(__file__).resolve().parents[1] / ".env"
    load_dotenv(dotenv_path=env_path)
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])

    enrichment_records = []
    for i, (row, pred) in enumerate(zip(unprocessed_records, predictions), start=1):
        good_for_running = pred.label == "good"
        confidence = round(float(pred.probability), 4)

        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": _make_user_message(row, good_for_running, confidence)},
                ],
                max_tokens=100,
            )
            raw_summary = response.choices[0].message.content
            llm_summary = _validate_summary(raw_summary) or "Recommendation unavailable."
        except Exception as e:
            print(f"  API error on {row['date']}: {e}")
            llm_summary = "Recommendation unavailable."

        enrichment_records.append({
            "date": row["date"],
            "good_for_running": good_for_running,
            "confidence": confidence,
            "llm_summary": llm_summary,
        })

        if i % 50 == 0:
            print(f"  Enriched {i} / {len(unprocessed_records)} records...")

    print(f"Transform complete: produced {len(enrichment_records)} enriched records.")
    return enrichment_records



# -----------------------------------------------------------------------
# --- load_enriched task ---
# -----------------------------------------------------------------------
"""
    @task(retries=2, retry_delay_seconds=5)
    - Guards against an empty list (prints a message and returns early if nothing to load)
    - Upserts enrichment records into weather_enriched using on_conflict="date"
    - Prints a confirmation with the upserted row count
"""
@task(retries=2, retry_delay_seconds=5)
def load_enriched(records: List[Dict[str, Any]]):
    """ Upserts the raw records into weather_enriched using on_conflict="date"
        prints the number of rows affected. """
   
    if not records:
        print("No records provided to upsert.")
        return []
    
    supabase = _get_supabase_client()
    response = (
        supabase.table("weather_enriched")
        .upsert(records, on_conflict="date")
        .execute()
    )

    rows_affected = len(response.data) if response.data else 0
    print(f"Successfully upserted {rows_affected} row(s) into weather_enriched.")
    
    return response.data

# -----------------------------------------------------------------------
# --- Flow ---
# -----------------------------------------------------------------------
"""
    @flow(log_prints=True)
    Calls all four tasks in the correct order
    Prints a final completion message
"""

@flow(log_prints=True)
def weather_etl_flow():
    raw_records = extract()
    load_raw(raw_records)
    enriched_records = transform()
    load_enriched(enriched_records)
    print("ETL pipeline completed successfully!")
                

if __name__ == "__main__":

    # run the flow
    weather_etl_flow()

