-- Typed views over the untouched files. {sales_file} is filled in by the build script.
CREATE OR REPLACE VIEW stg_sale AS
SELECT transaction_id,
       instance_date                       AS sale_date,
       upper(trim(area_name_en))           AS area_key,
       trim(area_name_en)                  AS area_name,
       project_name,
       reg_type_label                      AS reg_type,
       usage_label                         AS usage,
       property_type_label                 AS property_type,
       property_sub_type                   AS sub_type,
       rooms_bucket                        AS bedrooms,
       area_sqm,
       price_aed,
       quality_flags
FROM read_parquet('{sales_file}');

CREATE OR REPLACE VIEW stg_rent AS
SELECT CAST(strptime(month || '-01', '%Y-%m-%d') AS DATE) AS month,
       upper(trim(area))                   AS area_key,
       trim(area)                          AS area_name,
       community,
       project,
       rooms,
       ptype,
       usage,
       sqft,
       annual_aed,
       renewal,
       units,
       months                              AS lease_months,
       day                                 AS start_day,
       project_number
FROM read_parquet('data/interim/rent_monthly/*.parquet');

-- Second sales publisher: used only to cross-check counts and to name communities.
CREATE OR REPLACE VIEW stg_sale_check AS
SELECT CAST(strptime(month || '-01', '%Y-%m-%d') AS DATE) AS month,
       type, upper(trim(area)) AS area_key, community, usage, ptype, subtype, amount_aed
FROM read_parquet('data/interim/sales_monthly/*.parquet');
