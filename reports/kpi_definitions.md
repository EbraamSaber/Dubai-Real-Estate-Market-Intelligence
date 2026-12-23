# KPI Definitions (draft)

One definition set for SQL, Python, Power BI and the web dashboard. All KPIs use residential records that pass quality rules. Minimum samples are starting values, to be tested in Phase 4.

| KPI | Formula | Unit | Date used | Minimum sample |
|---|---|---|---|---|
| Total Sales Volume | Count of qualifying sales | sales | Registration date | none |
| Total Sales Value | Sum of price_aed | AED | Registration date | none |
| Median Sale Price | Median of price_aed | AED | Registration date | 30 |
| Median Price per Sq Ft | Median of price_aed / size in sq ft | AED per sq ft | Registration date | 30 |
| Median Annual Rent | Median of annual_aed, single-unit contracts | AED per year | Lease start | 30 |
| Gross Rental Yield | Median annual rent / median **ready-home** sale price x 100, within the same segment | % | Same 12-month window | 30 sales and 30 rents |
| YoY Price Growth | Median price per sq ft, period / same period a year earlier - 1 | % | Registration date | 30 in each |
| YoY Rent Growth | Median annual rent, period / same period a year earlier - 1 | % | Lease start | 30 in each |
| Off-plan Share | Off-plan sales / all qualifying sales | % | Registration date | 30 |
| Market Activity | Qualifying sales in the last 12 months; also shown per month | sales | Registration date | none |

**Segment:** area + home type + bedrooms + size band (apartments only; villa size records are not comparable), over a stated window. Segments that are too small are left out. An area with no qualifying segment shows no yield.

**Growth:** compared within bedrooms (and ready or off-plan for prices), weighted by current volume. Apartments use price per sq ft; villas use price.

**Area-level yield:** weighted average of segment yields by sales count, so that a change in property mix does not distort it.

**Aggregation:** medians are calculated from records, never by averaging other medians.

Gross yield excludes maintenance, service charges, management, vacancy, insurance, financing, taxes and transaction costs. It is not a net return.

## Investment Opportunity Score (baseline)

Score = 0.30 Price Growth + 0.25 Gross Yield + 0.20 Rent Growth + 0.15 Activity + 0.10 Stability

The weights are initial assumptions. Each part is normalised to 0 to 100 with higher meaning better. Stability is proposed as the inverse of the volatility of monthly median price per sq ft. An area missing any part shows "Insufficient data" and is not ranked.
