
--------------------------
-- Query 1
-- Raw table summary. 
-- Write one query that returns the total number of rows in weather_raw and the most recent loaded_at timestamp.

SELECT 
    count(*) as total_count, 
    MAX(loaded_at) as most_recent
FROM weather_raw

-- Result:
-- total_count  | most_recent
-- 365          | 2026-12-10 18:42:43.647555+00

--------------------------
-- Query 2
-- Enriched table summary. 
-- Write one query that returns three values from weather_enriched: 
-- the total number of rows, 
-- the most recent enriched_at timestamp, 
-- and the percentage of days that are good for running. Round the percentage to one decimal place.

SELECT 
    count(*) as total_count,
    MAX(enriched_at) as most_recent,
    ROUND(
        (SELECT count(*) FROM weather_enriched WHERE good_for_running = true) * 100.0 / count(*), 1 
    ) as good_days_prc
FROM weather_enriched

-- Result:
-- total_count  | most_recent                   | good_days_prc
-- 365          | 2026-12-10 18:56:00.89713+00  | 31.2


--------------------------
-- Look at the most recent loaded_at and enriched_at timestamps. 
-- Are they from the pipeline run you just finished? Explain why or why not. 

-- My weather_raw most_recent timestamp about 14 minutes early. 
-- My first run of pipeline correctly extracted the date and loaded to weather_raw but failed on the transform task.
-- Once I fixed it I re-run the pipeline and it correctly finished all tasks. 
-- But since we implement upsert, it updates the weather fields but did not change the loaded_at.

-- Is your percentage of good days for running what you expected for your city? 
-- Explain your answer in one or two sentences.
-- Yes, about 31% seems reasonable for Novosibirsk due to long winter with snow and low temperature.

