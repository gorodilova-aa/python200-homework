-- Query 1
-- Dates with no enrichment. 
-- Write one query that returns every date in weather_raw 
-- that has no matching row in weather_enriched. Use a LEFT JOIN on date and WHERE ... IS NULL. 
-- Sort the results by date.

SELECT wr.date
FROM weather_raw wr LEFT JOIN weather_enriched we
ON wr.date = we.date
WHERE we.date IS NULL
ORDER BY wr.date;

-- Run 1 (before running transform_10.py)
-- first date: 2023-01-01
-- last date: 2023-12-31
-- row count: 365

-- Run 2 (after running transform_10.py)
-- first date: 
-- last date: 
-- row count: 

-- Query 2
-- Good vs. not good. 
-- Write one query that counts how many days in weather_enriched are good for running and how many are not. 
-- Use GROUP BY good_for_running.

SELECT good_for_running, COUNT(*) as good_count
FROM weather_enriched
GROUP BY good_for_running;

