-- Monthly sales by market and by area. home_type 'All' covers apartments and villas together.
CREATE OR REPLACE TABLE sales_market_month AS
SELECT month, coalesce(home_type, 'All') AS home_type,
       count(*) AS sales, sum(price_aed) FILTER (price_ok) AS value_aed,
       median(price_aed) FILTER (price_ok) AS median_price,
       median(price_psf) FILTER (psf_ok) AS median_psf,
       avg(CASE WHEN reg_type = 'Off-Plan' THEN 1.0 ELSE 0 END) AS offplan_share
FROM fact_sale, config
WHERE month <= as_of_month
GROUP BY GROUPING SETS ((month, home_type), (month));

CREATE OR REPLACE TABLE sales_area_month AS
SELECT area_key, home_type, month, count(*) AS sales,
       median(price_aed) FILTER (price_ok) AS median_price,
       median(price_psf) FILTER (psf_ok) AS median_psf
FROM fact_sale, config
WHERE month <= as_of_month AND area_key IS NOT NULL
GROUP BY ALL;

-- Last 12 complete months by area, home type and bedrooms.
CREATE OR REPLACE TABLE sales_segment_ttm AS
SELECT area_key, home_type, bedrooms, reg_type, count(*) AS sales,
       median(price_aed) FILTER (price_ok) AS median_price,
       median(price_psf) FILTER (psf_ok) AS median_psf
FROM fact_sale, config
WHERE month > as_of_month - INTERVAL 12 MONTH AND month <= as_of_month
GROUP BY ALL;
