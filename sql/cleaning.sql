-- Residential filter and quality flags. Every raw row gets exactly one scope_status:
-- 'home' (kept), 'excluded' (not a residential home) or 'quarantine' (cannot be verified).

CREATE OR REPLACE TABLE sale_classified AS
SELECT *,
    CASE
        WHEN usage <> 'Residential' THEN 'excluded'
        WHEN property_type = 'Land' THEN 'excluded'
        WHEN property_type = 'Unit' AND sub_type IN ('Flat', 'Stacked Townhouses') THEN 'home'
        WHEN property_type = 'Villa' AND (sub_type IS NULL OR sub_type = 'Villa') THEN 'home'
        WHEN property_type = 'Building' AND sub_type = 'Villa' THEN 'home'   -- 2026 export format
        WHEN sub_type IS NULL THEN 'quarantine'
        ELSE 'excluded'
    END AS scope_status,
    CASE WHEN sub_type = 'Flat' THEN 'Apartment' ELSE 'Villa' END AS home_type_if_home
FROM stg_sale;

CREATE OR REPLACE TABLE rent_classified AS
SELECT *,
    CASE
        WHEN usage IS NULL THEN 'quarantine'
        WHEN usage <> 'Residential' THEN 'excluded'
        WHEN ptype IN ('Flat', 'Studio', 'Villa') AND units = 1 THEN 'home'
        WHEN ptype IN ('Flat', 'Studio', 'Villa') THEN 'excluded'            -- several units, one amount
        WHEN ptype IS NULL OR ptype IN ('Complex Villas', 'Penthouse', 'Arabian House',
                                        'Villa addendum', 'Building') THEN 'quarantine'
        ELSE 'excluded'
    END AS scope_status,
    CASE WHEN ptype IN ('Flat', 'Studio') THEN 'Apartment' ELSE 'Villa' END AS home_type_if_home
FROM stg_rent;
