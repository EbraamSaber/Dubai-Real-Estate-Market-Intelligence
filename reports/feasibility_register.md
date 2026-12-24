# Feasibility Register

Updated 24 December 2026 after profiling the full data.

| Feature | Class | Reason |
|---|---|---|
| Sales volume, value, median price | Supported | 1,122,208 residential sales since 2004 |
| Price per sq ft, apartments | Supported | Size basis stable |
| Price per sq ft, villas | Partial | Size basis changed in 2026; not compared over time |
| Apartment versus villa | Supported | Villa group may include townhouses |
| Townhouse analysis | Not feasible | Only stacked townhouses are labelled |
| Ready versus off-plan (sales) | Supported | Field present |
| Bedroom segmentation | Supported | Missing for under 0.1% of homes |
| Median rent, rental trends | Partial | One publisher, no contract ID, lease start dates |
| Gross rental yield | Partial | 57 area and home-type rows have a matched segment |
| Price and rent history | Supported | Sales usable from 2009-2010; rents from about 2012 |
| Clustering | Partial | Runs, but structure is weak (silhouette 0.23) |
| Sale-price forecast | Partial | Market level failed; a few areas passed |
| Rent forecast | Partial | Market 6-month and some areas passed |
| Opportunity Score | Partial | 53 rows have all five parts; villa ranks unstable |
| Community maps | Partial | 108 of 193 areas with a shape (89 boundaries, 19 residential outlines), 82.7% of sales; 27 more as points |
| Projects and supply | Not used | Only a third-party summary list obtained; not analysed |
| Units and buildings enrichment | Not feasible | No file obtained |
| Official price index | Not feasible | No file obtained |
| Net yield | Not feasible | No cost data |
| Property-level price prediction | Not feasible | Floor, view, condition and unit identity absent |
