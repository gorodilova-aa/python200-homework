# video link

# =======================================================================
# Project — The Double-Transform Pipeline
# =======================================================================
""" 
A script that   reads from weather_raw, 
                runs the ML classifier and LLM enrichment on each unprocessed record, 
                and writes the results to weather_enriched.
"""



import json
import os
import pandas as pd
from typing import Any, Dict, List
from urllib import response
from pathlib import Path
from prefect import flow, task
from supabase import Client, create_client
from weather_model import WeatherClassifier
import joblib
from dotenv import load_dotenv
from openai import OpenAI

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
# --- Step 1: Incremental Read ---
# -----------------------------------------------------------------------

@task
def incremental_read(supabase: Client) -> List[Dict[str, Any]]:
    """ Determines unprocessed records from weather_raw 
        Prints a summary: 
            how many raw records exist, 
            how many are already enriched, 
            how many will be processed this run. 
        Returns a list of unprocessed records."""

    # Fetch all records from weather_raw
    raw_response = supabase.table("weather_raw").select("*").execute()
    raw_rows = raw_response.data or []

    # Fetch all records from weather_enriched
    enriched_response = supabase.table("weather_enriched").select("*").execute()

    # Get the set of dates that have already been enriched
    enriched_dates = {row["date"] for row in enriched_response.data or []}

    # Determine which raw records have not yet been enriched
    unprocessed_rows = [row for row in raw_rows if row['date'] not in enriched_dates]

    print("Step 1: Incremental Read Summary ---")
    print(f"\tFetched {len(raw_rows)} rows from weather_raw")
    print(f"\tFound {len(enriched_dates)} already enriched rows")
    print(f"\tWill process {len(unprocessed_rows)} unprocessed rows")

 #   if raw_response.status_code != 200:
 #       raise Exception(f"Error reading from weather_raw: {raw_response.status_code} - {raw_response.text}")
 #   if enriched_response.status_code != 200:
 #       raise Exception(f"Error reading from weather_enriched: {enriched_response.status_code} - {enriched_response.text}")
    
    return unprocessed_rows


# -----------------------------------------------------------------------
# --- Step 2: ML Transform ---
# -----------------------------------------------------------------------

@task
def ml_transform(unprocessed_records: list[dict]) -> list[dict]:
    """ Builds a list of enrichment records 
            with date, good_for_running (from each Prediction's label), and confidence (from its probability).

        Prints a summary of the predictions: 
            how many days were classified as good, 
            and what the confidence range is.
    """
    if not unprocessed_records:
        print("No new records to process.")
        return []

    # 1. Load the pre-trained weather classifier model
    with open("models/weather_classifier_metadata.json") as f:
        metadata = json.load(f)

    FEATURES = metadata["features"]
    # ['temperature_2m_max', 'temperature_2m_min', 'precipitation_sum', 'wind_speed_10m_max']

    df = pd.DataFrame(unprocessed_records)
    X = df[FEATURES]  # select only the feature columns, in the right order

    clf = joblib.load("models/weather_classifier.pkl")

     # 2. Get predictions for the unprocessed records
    predictions  = clf.predict(X)          # array of 0s and 1s
    probabilities = clf.predict_proba(X)[:, 1]  # probability of class 1 (good for running)

      
    # 3. For each prediction, create an enrichment record with the date, label, and confidence
    enrichment_records = []
    for i, row in enumerate(unprocessed_records):
        enrichment_records.append({
            "date":             row["date"],
            "good_for_running": bool(predictions[i]),
            "confidence":       round(float(probabilities[i]), 4),
        })

    print("\nSample enrichment records:")
    for r in enrichment_records[0:3]:
        print(r)

    # 4. ML Transform Summary
    
    print("\nML Transform Summary ---")
    print(f"\tTotal evaluated records: {len(enrichment_records)}")
    print(f"\tGood days predicted: {predictions.sum()}")
    print(f"\tConfidence range: {probabilities.min():.2f} – {probabilities.max():.2f}")

    return enrichment_records


# -----------------------------------------------------------------------
# --- Step 3: LLM Transform ---
# -----------------------------------------------------------------------

SYSTEM_PROMPT = (
    "You are writing a one-sentence running recommendation for a daily weather summary app. "
    "You will receive weather conditions for a single day and a machine learning prediction "
    "about whether the day is good for running. "
    "Write exactly one sentence — direct, practical, and specific to the conditions. "
    "Do not use bullet points, headers, or phrases like 'Based on the data'."
)

def make_user_message(row, good_for_running, confidence):
    prediction_text = "good for running" if good_for_running else "not ideal for running"
    return (
        f"Date: {row['date']}\n"
        f"High: {row['temperature_2m_max']}°C, Low: {row['temperature_2m_min']}°C\n"
        f"Precipitation: {row['precipitation_sum']} mm\n"
        f"Max wind speed: {row['wind_speed_10m_max']} km/h\n"
        f"Model prediction: {prediction_text} (confidence: {confidence:.0%})"
    )

def validate_summary(text):
    text = text.strip()
    if not text:
        return None
    # Reject if more than two sentences (simple heuristic)
    sentences = [s for s in text.split(".") if s.strip()]
    if len(sentences) > 2:
        return None
    return text

@task
def llm_transform(unprocessed_records: list[dict], enrichment_records: list[dict]) -> list[dict]:
    """
        For each enrichment record, calls the LLM to generate a short recommendation message.
        Returns a list of records with date, good_for_running, confidence, and recommendation.
    """
    if not enrichment_records:
        print("No new records to process for LLM transformation.")
        return []

    
    # Or if your .env is in the main repository root:
    env_path = Path(__file__).resolve().parents[1] / ".env"

    load_dotenv(dotenv_path=env_path)
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])

    # unprocessed is the original list of dicts from weather_raw that have not been enriched yet
    # enrichment_records is the list from the ML step, indexed in the same order

    for i, record in enumerate(enrichment_records):
        raw_row = next(r for r in unprocessed_records if r["date"] == record["date"])
        try:
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": make_user_message(
                            raw_row, record["good_for_running"], record["confidence"]
                        )},
                    ],
                    max_tokens=100,
                )
                raw_summary = response.choices[0].message.content
                llm_summary = validate_summary(raw_summary) or "Recommendation unavailable."
        except Exception as e:
            print(f"  API error on {record['date']}: {e}")
            llm_summary = "Recommendation unavailable."

        record["llm_summary"] = llm_summary

        if (i + 1) % 50 == 0:
            print(f"  Enriched {i + 1} / {len(enrichment_records)} records...")
   
    return enrichment_records

# -----------------------------------------------------------------------
# --- Step 4: Load ---
# -----------------------------------------------------------------------

@task
def safe_upsert(supabase: Client, records: List[Dict[str, Any]], table_name: str):
    """Upserts a list of records into the specified table using 'date' as the conflict key,
    and prints the number of rows affected.

    Args:
        supabase: Authenticated Supabase client instance.
        records: List of dictionaries representing weather records.
        table_name: Name of the table to upsert the records into.

    Returns:
        The response data containing the upserted records.
    """
    if not records:
        print("No records provided to upsert.")
        return []

    response = (
        supabase.table(table_name)
        .upsert(records, on_conflict="date")
        .execute()
    )

    rows_affected = len(response.data) if response.data else 0
    print(f"Successfully upserted {rows_affected} row(s) into {table_name}.")

    return response.data


# -----------------------------------------------------------------------
# --- Step 5: Verify ---
# -----------------------------------------------------------------------

def verify_pipeline(supabase: Client):
    """Step 5: Verify the loaded data in weather_enriched.

    1. Prints the total number of rows.
    2. Five sample rows showing date, good_for_running, confidence, and llm_summary
    3. The number of days classified as good for running
    """

    # Count total rows in weather_enriched
    total_rows = supabase.table("weather_enriched").select("date", count="exact").execute()
    print(f"Total rows in weather_enriched: {total_rows.count}")

    # Fetch and print 5 sample rows
    check = supabase.table("weather_enriched").select("*").limit(5).execute()
    for row in check.data:
        print(f"{row['date']} | good={row['good_for_running']} | conf={row['confidence']:.2f}")
        print(f"  {row['llm_summary']}")
        print()

    # Count how many were classified as good
    good_count = (
        supabase.table("weather_enriched")
        .select("date", count="exact")
        .eq("good_for_running", True)
        .execute()
    )
    print(f"Good-for-running days in weather_enriched: {good_count.count}")

# -----------------------------------------------------------------------
# --- Step 6: Verify with SQL ---
# -----------------------------------------------------------------------

# in the file verify_10.sql

# -----------------------------------------------------------------------
# --- Step 7: Orchestrate with Prefect ---
# -----------------------------------------------------------------------

@flow(log_prints=True)
def transform_weather_flow():
    """Runs the 4 pipeline stages in order using Prefect."""
    supabase = get_client()
    
    # 1. Read
    print("\n--- Step 1: Incremental Read ---")
    unprocessed = incremental_read(supabase)
    
    # 2. Classify (ML)
    print("\n--- Step 2: ML Transform ---")
    classified = ml_transform(unprocessed)
    
    # 3. Enrich (LLM)
    print("\n--- Step 3: LLM Transform ---")
    enriched = llm_transform(unprocessed, classified)
    
    # 4. Load
    print("\n--- Step 4: Load ---")
    safe_upsert(supabase, enriched, "weather_enriched")
                
# -----------------------------------------------------------------------
# --- Step 8: Reflect ---
# -----------------------------------------------------------------------

"""
Reflection:
1. Model transfer: If the classifier is evaluated on a city with a very different climate 
   (e.g., tropical vs. continental), predictions may lose accuracy due to covariate shift and feature distributions.
2. LLM role: The LLM is purely additive and explains the conditions; it does not overwrite the ML label 
   or probability stored in the database.
3. Scaling to 50k rows: The main bottlenecks are OpenAI API rate limits and network latency. Batching 
   requests asynchronously (e.g., via asyncio or OpenAI Batch API) and managing API costs would be essential.
"""


# ========================================================================

if __name__ == "__main__":

    # Prefect
    transform_weather_flow()

   
    print("\n--- Step 5: Verify ---")
    supabase = get_client()
    verify_pipeline(supabase)

    # Add a comment: look at a few of the LLM summaries. 
    # Do they accurately reflect the weather features and the model's prediction? 
    # - Mostly, yes. Unfortyunately, some summaries were not generated and instead returned "Recommendation unavailable."
    # Pick one you think is particularly good and one that seems off — what might have caused the weaker one?
    # - I love the one where confedence is 50/50:
    """ With mild temperatures and minimal wind, today is suitable for a pleasant run despite the low prediction confidence."""
    # - Not very good for me (long and not very specific):
    """"With mild temperatures and light precipitation, today is best avoided for running due to the prediction of not ideal conditions."""
