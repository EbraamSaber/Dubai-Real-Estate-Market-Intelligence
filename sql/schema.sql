-- Settings used by every later script. One place for windows and thresholds.
CREATE OR REPLACE TABLE config AS
SELECT DATE '2026-11-01' AS as_of_month,   -- last month complete in both sales and rent sources
       30     AS min_sample,               -- records needed before a median or yield is shown
       10     AS min_month_sample,         -- records needed for a monthly point in volatility
       10000  AS rent_min_aed,
       3000000 AS rent_max_aed,
       150    AS apt_min_sqft,
       10000  AS apt_max_sqft,
       10.7639 AS sqft_per_sqm;

CREATE OR REPLACE MACRO size_band(sqft) AS
    CASE WHEN sqft IS NULL THEN NULL
         WHEN sqft < 500  THEN '1: under 500'
         WHEN sqft < 800  THEN '2: 500-799'
         WHEN sqft < 1200 THEN '3: 800-1,199'
         WHEN sqft < 1800 THEN '4: 1,200-1,799'
         WHEN sqft < 2500 THEN '5: 1,800-2,499'
         ELSE '6: 2,500 and over' END;
