-- KPIs per area and home type. Definitions: reports/kpi_definitions.md

-- 1. Gross yield on matched segments (area + home type + bedrooms + size band).
--    Villa size records are not comparable, so villas are matched without a size band.
--    Only 'Ready' sales are used: an off-plan home cannot be rented yet.
CREATE OR REPLACE TABLE yield_segment AS
WITH s AS (
    SELECT area_key, home_type, bedrooms, coalesce(band, 'any') AS band,
           count(*) AS sales, median(price_aed) AS price
    FROM fact_sale, config
    WHERE price_ok AND reg_type = 'Ready' AND bedrooms IS NOT NULL AND (home_type = 'Villa' OR band IS NOT NULL)
      AND month > as_of_month - INTERVAL 12 MONTH AND month <= as_of_month
    GROUP BY ALL
),
r AS (
    SELECT area_key, home_type, bedrooms, coalesce(band, 'any') AS band,
           count(*) AS contracts, median(annual_aed) AS rent
    FROM fact_rent, config
    WHERE rent_ok AND bedrooms IS NOT NULL AND (home_type = 'Villa' OR band IS NOT NULL)
      AND month > as_of_month - INTERVAL 12 MONTH AND month <= as_of_month
    GROUP BY ALL
)
SELECT area_key, home_type, bedrooms, band, sales, contracts, price, rent,
       100.0 * rent / price AS gross_yield_pct
FROM s JOIN r USING (area_key, home_type, bedrooms, band), config
WHERE sales >= min_sample AND contracts >= min_sample;

CREATE OR REPLACE TABLE yield_area AS
SELECT area_key, home_type,
       sum(gross_yield_pct * sales) / sum(sales) AS gross_yield_pct,
       count(*) AS segments, sum(sales) AS matched_sales, sum(contracts) AS matched_contracts
FROM yield_segment GROUP BY ALL;

-- 2. Mix-adjusted year-on-year growth: compare like with like (bedrooms, ready/off-plan), then weight.
--    Apartments use price per sqft; villas use price, because villa size basis changed.
CREATE OR REPLACE TABLE price_growth_area AS
WITH w AS (
    SELECT area_key, home_type, bedrooms, reg_type,
           CASE WHEN month > as_of_month - INTERVAL 12 MONTH THEN 'now'
                WHEN month > as_of_month - INTERVAL 24 MONTH THEN 'before' END AS win,
           CASE WHEN home_type = 'Apartment' THEN price_psf
                WHEN price_ok THEN price_aed END AS metric
    FROM fact_sale, config
    WHERE month <= as_of_month
),
g AS (
    SELECT area_key, home_type, bedrooms, reg_type,
           median(metric) FILTER (win = 'now') AS now_value, count(metric) FILTER (win = 'now') AS now_n,
           median(metric) FILTER (win = 'before') AS old_value, count(metric) FILTER (win = 'before') AS old_n
    FROM w WHERE win IS NOT NULL AND bedrooms IS NOT NULL GROUP BY ALL
)
SELECT area_key, home_type,
       sum(100.0 * (now_value / old_value - 1) * now_n) / sum(now_n) AS price_growth_pct
FROM g, config WHERE now_n >= min_sample AND old_n >= min_sample
GROUP BY ALL;

CREATE OR REPLACE TABLE rent_growth_area AS
WITH w AS (
    SELECT area_key, home_type, bedrooms, annual_aed,
           CASE WHEN month > as_of_month - INTERVAL 12 MONTH THEN 'now'
                WHEN month > as_of_month - INTERVAL 24 MONTH THEN 'before' END AS win
    FROM fact_rent, config
    WHERE month <= as_of_month AND rent_ok AND bedrooms IS NOT NULL
),
g AS (
    SELECT area_key, home_type, bedrooms,
           median(annual_aed) FILTER (win = 'now') AS now_value, count(*) FILTER (win = 'now') AS now_n,
           median(annual_aed) FILTER (win = 'before') AS old_value, count(*) FILTER (win = 'before') AS old_n
    FROM w WHERE win IS NOT NULL GROUP BY ALL
)
SELECT area_key, home_type,
       sum(100.0 * (now_value / old_value - 1) * now_n) / sum(now_n) AS rent_growth_pct
FROM g, config WHERE now_n >= min_sample AND old_n >= min_sample
GROUP BY ALL;

-- 3. Volatility: standard deviation of month-on-month price change over 36 months.
CREATE OR REPLACE TABLE volatility_area AS
WITH m AS (
    SELECT area_key, home_type, month,
           CASE WHEN home_type = 'Apartment' THEN median_psf ELSE median_price END AS v
    FROM sales_area_month, config
    WHERE sales >= min_month_sample AND month > as_of_month - INTERVAL 36 MONTH
),
c AS (
    SELECT area_key, home_type, month, v,
           lag(v) OVER w AS prev_v, lag(month) OVER w AS prev_month
    FROM m WINDOW w AS (PARTITION BY area_key, home_type ORDER BY month)
)
SELECT area_key, home_type, 100.0 * stddev_samp(v / prev_v - 1) AS volatility_pct,
       count(*) AS months_used
FROM c WHERE prev_month = month - INTERVAL 1 MONTH
GROUP BY ALL
HAVING count(*) >= 24;

-- 4. One row per area and home type with everything the dashboards need.
CREATE OR REPLACE TABLE area_kpi AS
WITH s AS (
    SELECT area_key, home_type, count(*) AS sales, sum(price_aed) FILTER (price_ok) AS value_aed,
           median(price_aed) FILTER (price_ok) AS median_price,
           median(price_psf) FILTER (psf_ok) AS median_psf,
           avg(CASE WHEN reg_type = 'Off-Plan' THEN 1.0 ELSE 0 END) AS offplan_share
    FROM fact_sale, config
    WHERE month > as_of_month - INTERVAL 12 MONTH AND month <= as_of_month AND area_key IS NOT NULL
    GROUP BY ALL
),
r AS (
    SELECT area_key, home_type, count(*) AS contracts,
           median(annual_aed) FILTER (rent_ok) AS median_rent
    FROM fact_rent, config
    WHERE month > as_of_month - INTERVAL 12 MONTH AND month <= as_of_month AND area_key IS NOT NULL
    GROUP BY ALL
)
SELECT area_key, home_type, d.label, d.area_name, d.community,
       coalesce(s.sales, 0) AS sales, s.value_aed,
       CASE WHEN s.sales >= min_sample THEN s.median_price END AS median_price,
       CASE WHEN s.sales >= min_sample THEN s.median_psf END AS median_psf,
       CASE WHEN s.sales >= min_sample THEN s.offplan_share END AS offplan_share,
       coalesce(r.contracts, 0) AS contracts,
       CASE WHEN r.contracts >= min_sample THEN r.median_rent END AS median_rent,
       y.gross_yield_pct, y.segments AS yield_segments,
       pg.price_growth_pct, rg.rent_growth_pct, v.volatility_pct
FROM s FULL JOIN r USING (area_key, home_type)
     JOIN dim_area d USING (area_key)
     LEFT JOIN yield_area y USING (area_key, home_type)
     LEFT JOIN price_growth_area pg USING (area_key, home_type)
     LEFT JOIN rent_growth_area rg USING (area_key, home_type)
     LEFT JOIN volatility_area v USING (area_key, home_type),
     config;
