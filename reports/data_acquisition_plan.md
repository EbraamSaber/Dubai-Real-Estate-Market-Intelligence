# Data Acquisition Plan

**Project:** Dubai Real Estate Market Intelligence (residential only)
**Owner:** Ebraam Saber
**Research date:** 23 December 2026
**Status:** Approved and carried out on 24 December 2026: 428 files, no failures. Sections 3 to 5 record what was known at planning time; measured results are in [data_quality_report.md](data_quality_report.md).

## 1. Summary

- The official bulk files (Data Dubai / Dubai Pulse) could not be reached from this machine.
- Record-level sales **and** rental data are available from independent republishers of Dubai Land Department (DLD) data.
- Recommendation: build on those, keep the source swappable, and replace them with official files if the owner can download them.

## 2. Access results

| Source | Result from this machine |
|---|---|
| DLD open data page (dubailand.gov.ae) | Loads. CSV export sits behind search forms with a CAPTCHA. Current year only; the page sends earlier years to Data Dubai. |
| Data Dubai (data.dubai) | Automated request answered "Request Rejected". Not bypassed. |
| Dubai Pulse (dubaipulse.gov.ae) | Connection timed out. |
| Hugging Face | Loads. |
| datadubai.ae | Loads. |
| OpenStreetMap (Overpass) | Loads. |

## 3. Source comparison

"Publisher" means the figure is the publisher's claim and has not been checked here.

| ID | Source and URL | Official? | Type and granularity | Records / columns | Coverage | Format and size | Licence as stated | Decision |
|---|---|---|---|---|---|---|---|---|
| S1 | [DLD open data](https://dubailand.gov.ae/en/open-data/real-estate-data/) | Official | Registered sales, rents, projects and more; record level | Unverified | Current year | CSV, size unverified | Site terms: personal, non-commercial use | Not used (CAPTCHA, restrictive terms) |
| S2 | [Data Dubai](https://data.dubai/en/) / Dubai Pulse bulk files | Official | Registered sales and rent contracts; record level | Unverified | Unverified | CSV. A search summary reported about 971 MB (sales) and 4.4 GB (rents) | Unverified | **Preferred, currently blocked** |
| S3 | [dubairealestatedata sales](https://huggingface.co/datasets/dubairealestatedata/dubai-real-estate-sales-transactions) | Independent | Registered sales only; record level | 1,397,311 / 20 (file footer) | 1975-01-01 to 2026-12-14; about 8,600 rows before 2004 (publisher) | Parquet 23.0 MB; CSV 243 MB | Dubai Open Data Licence | **Sales, primary** |
| S4 | [datadubai.ae](https://datadubai.ae/transactions/) monthly files | Independent (a brokerage) | Registered sales register and rent contracts; record level | Rent: about 8.96 million since 2010 (publisher). Sales: unverified. 13 rent and 17 sales columns | 2010 to December 2026 (publisher) | Gzipped JSON, one file per month. January files: 0.8 to 643 KB | CC BY 4.0 (publisher) | **Rent, primary. Sales, cross-check** |
| S5 | [datadubai aggregates](https://huggingface.co/datasets/datadubai/dubai-real-estate-dld) | Independent | Aggregated statistics, project list | 8,761 rows in 12 tables (publisher) | Through 18 December 2026 | CSV, 1.04 MB | CC BY 4.0 | Benchmark and projects |
| S6 | [Zenodo-ML rent snapshot](https://huggingface.co/datasets/Zenodo-ML/DLD-Rent-Contracts-2025-02-20-14900942) | Independent copy | Rent contracts | 8,544,861 / 27 (file footer) | Snapshot 20 February 2025 | Parquet, 125 MB | CC0 label | **Rejected: no rent amount column** |
| S7 | [happyendpoint rents](https://huggingface.co/datasets/happyendpoint/dubai-rental-contracts-2021-2026) | Independent | Small file | 500 rows | 2021 to 2026 | CSV, 128 KB | CC BY 4.0 | Rejected: a sample |
| S8 | [OpenStreetMap](https://www.openstreetmap.org/copyright) | Community | Community boundaries and place shapes | 439 elements returned (mixed types) | Current | GeoJSON after conversion | ODbL | **Geography** |
| S9 | [DLD annual review 2025](https://dubailand.gov.ae/media/gpzjz0se/dubai-real-estate-market-annual-data-review-2025-english.pdf) | Official | Aggregated report | Not a data table | 2025 | PDF, 13.2 MB | DLD site terms | Benchmark figures only, cited |

**Not yet measured for any source:** full-file duplicate percentage, property categories across all years, geographic coverage, and missing values for S4. These are Phase 2 outputs.

## 4. What was verified from samples

Samples: January 2024 and November 2026, saved to a temporary folder outside the project.

### 4.1 Two sales sources compared (same month, same rules)

| Measure | S3 | S4 | Difference |
|---|---:|---:|---:|
| Jan 2024 sales count | 11,186 | 11,248 | 0.6% |
| Jan 2024 sales value (AED) | 35.04 bn | 35.25 bn | 0.6% |
| Jan 2024 residential homes | 9,543 | 9,637 | 1.0% |
| Jan 2024 median home price (AED) | 1,411,000 | 1,427,000 | 1.1% |
| Nov 2026 sales count | 10,649 | 10,857 | 2.0% |
| Nov 2026 residential homes | 8,594 | 8,871 | 3.2% |
| Nov 2026 median home price (AED) | 1,267,168 | 1,275,000 | 0.6% |

Both republish the same DLD register, so this checks processing consistency. It does not prove the values are correct. The snapshots differ (14 versus 22 December 2026), which may explain part of the recent gap.

### 4.2 Rental sample

| Measure | Jan 2024 | Nov 2026 |
|---|---:|---:|
| All rent rows | 97,667 | 82,372 |
| Residential single-unit homes | 57,133 | 51,148 |
| Bedrooms recorded (homes) | 99.9% | 99.9% |
| Size recorded (homes) | 96.5% | 98.5% |
| Identical rows (all rows) | 17.9% | 22.4% |

## 5. Problems found

1. **No rent contract ID in S4.** Identical rows may be real identical units or true duplicates. They cannot be told apart, so they will be kept, flagged and tested for their effect on medians.
2. **No registration date for rents.** S4 gives the lease start day.
3. **Classification differs between periods.** In S3, November 2026 villas appear as type `Building` with subtype `Villa`, and many units carry usage `Other`. A single January 2024 rule would miss homes.
4. **Townhouses are barely labelled.** Only `Stacked Townhouses` appears (2 rows in the January 2024 sample). Other townhouses cannot be identified and may sit in the villa category.
5. **Mixed usage in every file.** Offices, shops, hotel units, land and labour camps must be filtered out.
6. **Extreme values.** Rent samples include annual values of 0 and 1 AED and above 12 million AED.
7. **Licence labels conflict.** Third parties apply CC BY 4.0 or CC0. S3 states that the records fall under the Dubai Open Data Licence. This project will treat all DLD-derived records that way: name the source, claim no endorsement, and publish no raw records. The official licence text has not been read.
8. **Third-party dependency.** A republisher can change or remove files. Each download will be stored with its date and SHA-256 checksum.

## 6. Acquisition steps (Phase 2)

1. Download S3 (Parquet) and S4 (all months, sales and rent) into `data/raw/<source>/<retrieval date>/`, one request at a time with a pause.
2. Download S5, S8 and S9.
3. Write a manifest per file: URL, date, size, SHA-256, licence, row count.
4. Never edit a raw file. Residential filtering starts in staging.
5. Profile the full data: coverage, missing values, duplicates, categories, area names.
6. Finalise the data dictionary and feasibility register.

**Refresh:** manual, on request. S3 says it refreshes monthly; S4 says daily.

## 7. Optional action for the owner

Official files would make this a stronger portfolio project. In your own browser, open [data.dubai](https://data.dubai/en/), sign in if asked, read and keep a copy of the licence, and download the DLD **Transactions** and **Rent Contracts** files. Place them in `data/raw/official/`. They would then become the primary source, with S3 and S4 used as cross-checks.
