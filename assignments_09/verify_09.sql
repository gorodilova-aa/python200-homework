-- Step 5: Verify with SQL 


-- Query 1: Row count and date range
SELECT count(date), min(date), max(date)
FROM weather_raw;

-- Result:
-- total_rows | earliest_date | latest_date
-- 365        | 2023-01-01    | 2023-12-31

-- Query 2: Missing values
SELECT count(*) 
FROM weather_raw 
WHERE num_nulls(temperature_2m_max, temperature_2m_min, precipitation_sum, wind_speed_10m_max) > 0;

-- Result:
-- count |
-- 0     |


-- Do your SQL results match your Python results from Step 4?
-- Yes, they are the same as expected.

-- Is the row count exactly what you expected for one year of daily data? 
-- Yes, it is.

-- Is the latest date what you expected? 
-- Yes, the latest date is what we expected.

-- If either one is different, explain why. Look back at every place in this assignment where you wrote rows to weather_raw.
-- I did write several other rows for 2026 year during warmup, 
-- but before starting the project I deleted those rows using the DELETE command in SQL editor.  