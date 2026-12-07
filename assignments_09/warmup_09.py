# ------------------------------------------------------------------------------------
# --- Supabase Connection --- 
print("\n ---  Supabase Connection ---\n")
# ------------------------------------------------------------------------------------


""" Connection Question 1 """
print("\t Connection Question 1\n")

# What are the two pieces of information supabase-py needs to connect to your project? 
# Where do you find them in the Supabase dashboard, and why should they never be hardcoded in a Python script?

# - The two pieces of information supabase-py needs to connect to your project are the Supabase URL and the API key (anon key) .
# - You can find them in the Supabase dashboard under the "Settings" section, specifically in the "API" tab. 
# - They should never be hardcoded in a Python script because they contain sensitive information that could compromise the security of your database if exposed. 
# - Instead, they should be stored in environment variables or a secure configuration file.

print("Answer given in a comment.\n")


""" Connection Question 2 """
print("\t Connection Question 2\n")

import os
import datetime
from dotenv import load_dotenv
from supabase import create_client, Client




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

print("Function get_client() defined to load environment variables and create a Supabase client.\n")

supabase = get_client()  # Call the function to ensure it works and loads the client

""" Connection Question 3 """
print("\t Connection Question 3\n")

# What is Row Level Security (RLS), and why did you disable it on your tables for this course? 
# In what kind of real-world application would you want to keep it enabled?
# - RLS lets you define fine-grained access policies — for example, "a user can only read their own rows." 
# - It is an important production feature, but it adds complexity during development. 
# - For this course, we will disable RLS on our tables after creating them. The next lesson shows exactly how to do this in the SQL editor.

print("Answer given in a comment.\n")

# ------------------------------------------------------------------------------------
# --- supabase-py CRUD --- 
print("\n ---  supabase-py CRUD ---\n")
# ------------------------------------------------------------------------------------


""" CRUD Question 1 """
print("\t CRUD Question 1\n")


def insert_test_record(supabase: Client):
    """Inserts a single test record into weather_raw with today's date

    and plausible weather values.
    """
    record = {
        "date":              datetime.date.today().isoformat(),
        "temperature_2m_max": 12.3,
        "temperature_2m_min": 4.1,
        "precipitation_sum":  0.0,
        "wind_speed_10m_max": 18.5,
   }

    response = supabase.table("weather_raw").insert(record).execute()
    print("Record inserted successfully:", response.data)
    return response

# run twice to test the function and error
# insert_test_record(supabase)
# insert_test_record(supabase)

# what would happen if you ran the function twice? How would you change the call to make it safe to run multiple times?
# - If you ran the function twice, it would rise an erron sincce "date" is a primary key. 
# - To make it safe to run multiple times, we need to use upsert method with the on_conflict="date" parameter instead of the insert method, 
#  - which tells Supabase to update the existing record if a conflict occurs on the "date" column.

print("We run insert_test_record twice and checked that error occurs:")
print("{'message': 'duplicate key value violates unique constraint \"weather_raw_pkey\"', 'code': '23505', 'hint': None, 'details': 'Key (date)=(2026-12-02) already exists.'}\n")

""" CRUD Question 2 """
print("\t CRUD Question 2\n")

from typing import Any, Dict, List

def get_records_by_date_range(supabase: Client, start: str, end: str) -> List[Dict[str, Any]]:
    """Fetches all rows from weather_raw where date >= start and date <= end.

    Args:
        supabase: An authenticated Supabase client instance.
        start: Start date string formatted as 'YYYY-MM-DD'.
        end: End date string formatted as 'YYYY-MM-DD'.

    Returns:
        List of dictionaries containing the matching row records.
    """
    response = (
        supabase.table("weather_raw")
        .select("*")
        .gte("date", start)
        .lte("date", end)
        .order("date", desc=False)
        .execute()
    )

    return response.data

# run to test the function
print("Returned records: ", get_records_by_date_range(supabase, "2026-12-01", "2026-12-31"))

""" CRUD Question 3 """
print("\t CRUD Question 3\n")

# explain the difference between insert and upsert in supabase-py. Give a concrete example of when you would choose each. 
# - The insert method adds new records to a table, and it will fail if a record with the same primary key already exists.
# - The upsert method adds new records or updates existing records if a conflict occurs on the specified conflict key (e.g., primary key).
# - You would choose insert when you are sure that the records being added are new and do not conflict with existing records. 
# - For example, when adding a new user to a user table where the email is unique.
# - You would choose upsert when you want to ensure that the data is updated if it already exists, or inserted if it does not.  
# - For example, when updating weather data for a specific date where the date is the primary key, and you want to ensure that the latest data is stored.


def safe_upsert(supabase: Client, records: Dict[str, Any]):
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

test_records = [
    {
        "date": "2026-11-29",
        "temperature_2m_max": 14.3,
        "temperature_2m_min": 1.1,
        "precipitation_sum": 0.0,
        "wind_speed_10m_max": 18.5,
    },
    {
        "date": "2026-11-30",
        "temperature_2m_max": 13.0,
        "temperature_2m_min": 5.0,
        "precipitation_sum": 0.1,
        "wind_speed_10m_max": 15.0,
    },
]

# run to test the function
safe_upsert(supabase, test_records)


# ------------------------------------------------------------------------------------
# --- Idempotency --- 
print("\n ---  Idempotency ---\n")
# ------------------------------------------------------------------------------------

""" Idempotency Question 1 """
print("\t Idempotency Question 1\n")


# explain why idempotency matters for a data pipeline. 
# Give one concrete example of what goes wrong in a non-idempotent pipeline when the script crashes halfway through and is restarted.
# - Idempotency matters for a data pipeline because it ensures that running the same operation multiple times does not produce duplicate data.
# - In a non-idempotent pipeline, if the script crashes halfway through and is restarted, it may reprocess and insert the same data again, leading to duplicates.

print("Answer given in a comment.\n")