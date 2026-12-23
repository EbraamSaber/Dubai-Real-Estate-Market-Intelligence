-- Star schema: two fact tables that meet only through shared dimensions.
CREATE OR REPLACE TABLE fact_sale AS
WITH s AS (
    SELECT transaction_id, sale_date, CAST(date_trunc('month', sale_date) AS DATE) AS month,
           area_key, home_type_if_home AS home_type,
           CASE WHEN home_type_if_home = 'Apartment' AND sub_type = 'Flat' THEN least(bedrooms, 5)
                ELSE least(bedrooms, 5) END AS bedrooms,
           area_sqm * sqft_per_sqm AS sqft, price_aed, reg_type, project_name, quality_flags
    FROM sale_classified, config
    WHERE scope_status = 'home'
)
SELECT s.*,
    -- quality_flags bits: 1 price floor, 2 size range, 4 price-per-sqft outlier, 8 missing core, 16 bad date
    (quality_flags & 25) = 0 AS price_ok,
    (quality_flags & 31) = 0 AND sqft > 0 AS psf_ok,
    CASE WHEN (quality_flags & 31) = 0 AND sqft > 0 THEN price_aed / sqft END AS price_psf,
    CASE WHEN home_type = 'Apartment' AND (quality_flags & 31) = 0
              AND sqft BETWEEN apt_min_sqft AND apt_max_sqft THEN size_band(sqft) END AS band
FROM s, config
WHERE sale_date >= DATE '2004-01-01';

CREATE OR REPLACE TABLE fact_rent AS
SELECT month, area_key, home_type_if_home AS home_type,
       CASE WHEN ptype = 'Studio' OR rooms = 'Studio' THEN 0
            WHEN regexp_matches(rooms, '^[0-9]+ B/R$')
                 THEN least(CAST(split_part(rooms, ' ', 1) AS INTEGER), 5) END AS bedrooms,
       sqft, annual_aed, renewal, project,
       annual_aed BETWEEN rent_min_aed AND rent_max_aed AS rent_ok,
       CASE WHEN home_type_if_home = 'Apartment' AND sqft BETWEEN apt_min_sqft AND apt_max_sqft
            THEN size_band(sqft) END AS band
FROM rent_classified, config
WHERE scope_status = 'home'
  AND month <= (SELECT max(date_trunc('month', sale_date)) FROM stg_sale);

-- Area dimension. 'community' is the market name most sales in the DLD area carry.
CREATE OR REPLACE TABLE dim_area AS
WITH names AS (
    SELECT area_key, mode(area_name) AS area_name FROM (
        SELECT area_key, area_name FROM sale_classified WHERE scope_status = 'home'
        UNION ALL
        SELECT area_key, area_name FROM rent_classified WHERE scope_status = 'home')
    WHERE area_key IS NOT NULL GROUP BY area_key
),
community AS (
    SELECT area_key, community, n, n / sum(n) OVER (PARTITION BY area_key) AS share
    FROM (SELECT area_key, community, count(*) AS n FROM stg_sale_check
          WHERE community IS NOT NULL AND month >= DATE '2023-01-01' GROUP BY ALL)
),
top AS (
    SELECT area_key, community, share FROM community
    QUALIFY row_number() OVER (PARTITION BY area_key ORDER BY n DESC) = 1
)
SELECT area_key, area_name, top.community, top.share AS community_share,
       CASE WHEN top.share >= 0.6 AND upper(top.community) <> area_key
            THEN top.community || ' (' || area_name || ')' ELSE area_name END AS label
FROM names LEFT JOIN top USING (area_key);

CREATE OR REPLACE TABLE dim_date AS
SELECT CAST(d AS DATE) AS month, year(d) AS year, quarter(d) AS quarter, month(d) AS month_no
FROM generate_series(DATE '2004-01-01', DATE '2026-12-01', INTERVAL 1 MONTH) AS t(d);
