# Decisions Log

## Confirmed

| Date | Decision |
|---|---|
| 2026-12-22 | Residential only. No commercial workstream. |
| 2026-12-22 | Score weights 30 / 25 / 20 / 15 / 10 as initial assumptions. |
| 2026-12-23 | Implementation started with Phase 1 only. |
| 2026-12-23 | A professional HTML presentation is added as a final deliverable. |

## Approved by the owner on 2026-12-24

| No. | Decision |
|---|---|
| P1 | Independent republications are the primary sources while official files are unreachable: dubairealestatedata for sales, datadubai.ae for rents and cross-checks. Official files replace them if provided |
| P2 | No separate townhouse comparison. State that villas may include townhouses |
| P3 | Property-level price prediction is not feasible |
| P4 | Full download of the sources in the acquisition plan |

## Method decisions made during implementation (2026-12-24)

Routine choices, listed so the owner can challenge them.

| Decision | Reason |
|---|---|
| Yield uses ready sales only | Off-plan homes cannot be rented |
| Price growth matches bedrooms and ready or off-plan status | New projects distorted area changes |
| Villa growth uses price, not price per sq ft | Villa size basis changed |
| Score and clusters are computed per area and home type; only apartments are clustered | Mixing types hides differences; villa sample too small |
| Forecasts need a typical miss of 10% or less (added after first results, only removes forecasts) | Wide or biased models are not useful |
| Seven notebooks instead of fourteen | One per question, no thin notebooks |
| No FastAPI | The site reads precomputed files |
| Map shows three classes: boundary, residential outline, location point | Several large communities (Dubai Marina, Creek Harbour, Town Square) have no administrative boundary in OpenStreetMap; outlines and points are labelled as such, never as boundaries |
| Photographs only from Wikimedia Commons, open licences, verified subject | An area without a suitable picture shows none rather than a substitute |
| Power BI area medians are blank below 30 records | Tiny samples would otherwise top the area rankings |
