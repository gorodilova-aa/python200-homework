# ------------------------------------------------------------------------------------
# --- Prefect Orchestration --- 
from fastapi import logger
from prefect import get_run_logger, task


print("\n ---  Prefect Orchestration ---\n")
# ------------------------------------------------------------------------------------


""" Prefect Question 1 """
print("\t Prefect Question 1\n")

#  what is the difference between a @task and a @flow in Prefect? 
# - A @task is a single unit of work that can be executed independently, 
# - while a @flow is a collection of tasks that defines the overall workflow and orchestrates the execution of those tasks.
# 
# You have a helper function that converts a temperature from Celsius to Fahrenheit — a pure, in-memory calculation with no I/O. 
# Would you decorate it with @task? Why or why not?
# - No, you would not decorate it with @task because it is a simple, pure function that does not involve any I/O or external dependencies.
# - It would rather be called directly within a flow or another task, as it does not require the overhead of task orchestration.

""" Prefect Question 2 """
print("\t Prefect Question 2\n")

# Write just the decorator line for a task named call_api that retries up to 3 times with a 30-second delay between attempts.
# @task(retries=3, retry_delay_seconds=30)

""" Prefect Question 3 """
print("\t Prefect Question 3\n")

# You run your pipeline and the Prefect UI shows: 
# extract is Completed, load_raw is Completed, transform is Failed, load_enriched never ran. 
# In a comment block, describe: where in the UI do you look to understand what went wrong, 
# and what specific information would you expect to find there?
# - In the Prefect UI, you would look at the logs or error messages for the transform task to understand what went wrong.
# - You would expect to find specific information about the error, such as the exception type, 
# - the stack trace, and any relevant context or input data that caused the failure.

# ------------------------------------------------------------------------------------
# --- Production Patterns --- 
print("\n ---  Production Patterns ---\n")
# ------------------------------------------------------------------------------------


""" Production Question 1 """
print("\t Production Question 1\n")

# what raise_for_status() does and why it is better than writing if response.status_code != 200: print("error") in a pipeline task. 
# - raise_for_status() is a method that checks the HTTP response status code and raises an exception if the response indicates an error.
# - it stops the execution of the pipeline task and provides a clear error message.
# What happens to downstream tasks in each case when the API returns a 500 error?
# - If raise_for_status() is used, the downstream tasks will not run because the exception will halt the execution of the current task.
# - If the if statement is used, the downstream tasks may still run, potentially leading to incorrect or incomplete data being processed, as the error is not handled properly.

""" Production Question 2 """
print("\t Production Question 2\n")

# Your load_raw task uses upsert with on_conflict="date" instead of insert. 
# The pipeline crashes halfway through the transform step. 
# You fix the bug and re-run from the beginning. In a comment block, explain: what does upsert protect you from in this scenario, 
# and what would happen if you had used plain insert instead?

# - Upsert protects you from inserting duplicate records into the database when the pipeline is re-run after a crash.
# - If you had used plain insert instead, the pipeline would attempt to insert records that already exist in the database, 
# - leading to a conflict error and potentially causing the pipeline to fail again.

""" Production Question 3 """
print("\t Production Question 3\n")

# Write a task stub — just the function signature, decorator, and a single log line — 
# that uses get_run_logger() to log an INFO message saying how many enrichment records were upserted. 
# The function should accept enrichment_records (a list) as its argument.

@task
def load_enriched(enrichment_records: list) -> None:
    logger = get_run_logger()
    logger.info(f"Upserted {len(enrichment_records)} enrichment records")

""" Production Question 4 """
print("\t Production Question 4\n")

# explain how the incremental processing check in the transform task contributes to idempotency. 
# If you removed it and the pipeline ran the ML and LLM steps on all 365 records every time, 
# what would be the practical consequences (in terms of cost, time, and data correctness)?
# - The incremental processing check ensures that only unprocessed records are passed to the ML and LLM steps, making the pipeline idempotent.
# - If it were removed, the pipeline would reprocess all 365 records every time, 
# - leading to increased costs, longer processing times, and potential data inconsistencies.