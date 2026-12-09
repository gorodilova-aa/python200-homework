# ------------------------------------------------------------------------------------
# --- ML vs. LLM in Pipelines --- 
print("\n ---  ML vs. LLM in Pipelines ---\n")
# ------------------------------------------------------------------------------------


""" ML/LLM Question 1 """
print("\t ML/LLM Question 1\n")

# Explain the difference between what the ML classifier produces and what the LLM produces in this week's pipeline. 
# - ML classifier produces a binary prediction (good for running/skip) based on the input features, 
# - while the LLM generates a short message for the prediction made by the ML model.
# 
# 
# Why does each tool do what it does?
# - The ML classifier is designed to analyze structured data and make predictions based on patterns it has learned from training data. 
# - The LLM is trained on text data and is capable of understanding and generating human-like language. 
# 
# What would go wrong if you tried to swap them — using the LLM to make the binary good/skip prediction and the ML model to write the recommendation?
# - The LLM is not designed to handle structured data and may not provide accurate binary predictions, leading to incorrect classifications.


""" ML/LLM Question 2 """
print("\t ML/LLM Question 2\n")


# Converting a date string like "2023-07-04" to day-of-week
# - Deterministic code - standard and quick
# Classifying a job posting as "entry-level", "mid-level", or "senior" based on freeform text
# - LLM - trained to classify freeform text
# Predicting customer churn given 15 numeric features and a labeled training dataset
# - ML - trained to predict churn based on structured data
# Normalizing inconsistent city names ("NYC", "New York City", "New York, NY") to a canonical form
# - LLM - trained to understand and normalize freeform text
# Summing a column of revenue figures
# - Deterministic code - standard and quick

""" ML/LLM Question 3 """
print("\t ML/LLM Question 3\n")

# What is incremental processing, and why is it important for this pipeline? 
# - The pipeline advances forward without redoing completed work. 
# - Incremental processing ensures that only new or changed data is processed, maintaining efficiency and accuracy.

# What would happen — in terms of cost and data correctness — 
# if the transform script re-processed all 365 records every time it ran?
# - Re-processing all 365 records every time would increase costs due to unnecessary computation 
# and could lead to data correctness issues, such as duplicate records or inconsistent state in the database. 

# ------------------------------------------------------------------------------------
# --- Prompt Designs --- 
print("\n ---  Prompt Designs ---\n")
# ------------------------------------------------------------------------------------

""" Prompt Question 1 """
print("\t Prompt Question 1\n")

# Write an alternative system prompt that asks for a two-sentence recommendation 
# where the first sentence states the prediction and the second sentence explains the reasoning. 

# - Here's an alternative system prompt: 
""" Write two sentences recommending whether to go for a run today,
 given the weather conditions and the model's prediction. 
 The first sentence states the prediction and the second sentence explains the reasoning.
 Be direct and practical. Do not use bullet points or headers."""
 
# In a comment, describe: what would you need to change in the validation logic to accommodate two sentences instead of one?
# - the validation logic would need to be updated to check for the presence of two distinct sentences. 

""" Prompt Question 2 """
print("\t Prompt Question 2\n")

# Write a function call_with_retry(client, messages, max_retries=3) that calls client.chat.completions.create() 
# and retries up to max_retries times on any exception, with a 2-second wait between attempts. On final failure, return None. 

def call_with_retry(client, messages, max_retries=3):
    import time

    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                max_tokens=100,
            )
            return response
        except Exception as e:
            print(f"Attempt {attempt + 1} failed: {e}")
            if attempt < max_retries - 1:
                time.sleep(2)  # Wait for 2 seconds before retrying
            else:
                print("Max retries reached. Returning None.")
                return None 


# Describe when you would use this in a production pipeline.
# - when making API calls to an external service (like an LLM) that may occasionally fail 
# - due to network issues, rate limits, or temporary service outages. 