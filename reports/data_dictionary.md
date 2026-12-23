# Data Dictionary

Checked against the full files on 24 December 2026. Meanings marked "to confirm" are still inferred from names and values, because the publishers do not define them. Missing values for residential homes are in [data_quality_report.md](data_quality_report.md).

## 1. Sales: dubairealestatedata (primary)

One row per registered sale. Mortgages and gifts excluded (publisher). Missing % is for the whole file, all property uses, from the file footer.

| Field | Type | Meaning | Missing % |
|---|---|---|---:|
| transaction_id | text | Sale identifier | 0.0 |
| instance_date | date | Registration date | 0.0 |
| reg_type_label | text | Ready or Off-Plan | 0.0 |
| area_id | integer | DLD area code | 0.0 (160 rows) |
| area_name_en | text | DLD area name | 0.0 (160 rows) |
| project_name | text | Project | 20.5 |
| master_project_name | text | Master project | 19.2 |
| building_name | text | Building | 30.3 |
| property_type_label | text | Land, Building, Unit, Villa | 0.0 |
| property_sub_type | text | Detail such as Flat or Villa | 14.2 |
| usage_label | text | Residential, Commercial, Other | 0.0 |
| rooms_bucket | integer | 0 studio; 1 to 5 bedrooms; 5 means 5 or more (publisher) | 20.3 |
| has_parking | boolean | Parking recorded | 3.6 |
| area_sqm | number | Size in square metres. For villas, plot or built-up is **to confirm** | 0.0 (2 rows) |
| price_aed | integer | Recorded value in AED | 0.0 |
| price_psf | number | AED per square foot (publisher) | 0.0 (186 rows) |
| procedure_id, procedure_name_en | integer, text | DLD procedure | 0.0 |
| is_pre_registration | boolean | Pre-registration flag | 0.0 |
| quality_flags | integer | Bit flags: 1 price floor, 2 area range, 4 price-per-sq-ft outlier, 8 missing core field, 16 bad date (publisher) | 0.0 |

## 2. Rent contracts: datadubai.ae (primary)

One file per month. Rows are arrays; text fields are **indexes into a dictionary that differs from file to file**, so each file must be decoded on its own. -1 means not recorded. Missing % is for the January 2024 sample, all uses.

| Field | Meaning | Missing % |
|---|---|---:|
| day | Day of the lease start date | 0.0 |
| months | Lease length in months (to confirm) | 0.0 |
| project, project_number | Project name index and number | 84.8 (name) |
| area | DLD area index | 0.0 |
| community | Community index | 71.7 |
| rooms | Studio or bedroom label index | 0.9 |
| ptype | Property sub type index | 0.8 |
| usage | Usage index | 0.1 |
| sqft | Size in square feet | 11.0 |
| annual_aed | Annual rent in AED | 0.0 |
| renewal | 1 renewal, 0 new (to confirm) | 0.0 |
| units | Number of units in the contract | 0.0 |

There is no contract identifier and no registration date.

## 3. Sales cross-check: datadubai.ae

Fields: day, type (S sale, M mortgage, G gift), project, project_number, building, area, community, rooms, subtype, ptype, usage, offplan, sqft, amount_aed, aed_sqft, parking, metro. Only type S is compared with the primary sales source.

## 4. Residential rules (version 1)

As implemented in `sql/cleaning.sql`.

| Data | Include | Exclude or quarantine |
|---|---|---|
| Sales | usage Residential, type not Land, **and** (Unit: Flat or Stacked Townhouses; Villa; or Building: Villa) | Land, other buildings, offices, shops, hotel units, usage Commercial or Other, blank or unclear type |
| Rents | usage Residential **and** type Flat, Studio or Villa **and** units = 1 | Complex Villas, Penthouse, Arabian House, Villa addendum (quarantine until verified); labour camps, staff housing and all non-residential types; multi-unit contracts |

Home type in analysis: Flat and Studio are **Apartment**; Villa and Stacked Townhouses are **Villa** (may include townhouses, per approved decision P2).

## 5. Analytical tables

| Table | Grain | Main fields |
|---|---|---|
| fact_sale | one sale | month, area_key, home_type, bedrooms (0-5, 5 = 5 or more), sqft, price_aed, price_psf, band, reg_type, price_ok, psf_ok |
| fact_rent | one contract | month, area_key, home_type, bedrooms, sqft, annual_aed, renewal, band, rent_ok |
| dim_area | one DLD area | area_key, area_name, community, community_share, label |
| area_kpi | area and home type | 12-month counts, medians, yield, growth, volatility |

The sales and rent sources use different size units. Sales are converted to square feet.
