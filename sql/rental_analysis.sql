-- Rents are dated by lease start (the source has no registration date).
CREATE OR REPLACE TABLE rent_market_month AS
SELECT month, coalesce(home_type, 'All') AS home_type, count(*) AS contracts,
       median(annual_aed) FILTER (rent_ok) AS median_rent,
       median(annual_aed) FILTER (rent_ok AND renewal = 0) AS median_rent_new,
       median(annual_aed) FILTER (rent_ok AND renewal = 1) AS median_rent_renewed
FROM fact_rent, config
WHERE month <= as_of_month
GROUP BY GROUPING SETS ((month, home_type), (month));

CREATE OR REPLACE TABLE rent_area_month AS
SELECT area_key, home_type, month, count(*) AS contracts,
       median(annual_aed) FILTER (rent_ok) AS median_rent
FROM fact_rent, config
WHERE month <= as_of_month AND area_key IS NOT NULL
GROUP BY ALL;

CREATE OR REPLACE TABLE rent_segment_ttm AS
SELECT area_key, home_type, bedrooms, count(*) AS contracts,
       median(annual_aed) FILTER (rent_ok) AS median_rent,
       median(annual_aed) FILTER (rent_ok AND renewal = 0) AS median_rent_new
FROM fact_rent, config
WHERE month > as_of_month - INTERVAL 12 MONTH AND month <= as_of_month
GROUP BY ALL;
