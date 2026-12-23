# Business Requirements Document

**Project:** Dubai Real Estate Market Intelligence
**Owner:** Ebraam Saber
**Date:** 23 December 2026
**Status:** Draft for approval

## 1. Business problem

Investors and real estate companies need to know where opportunities exist in Dubai's residential market, how prices and rents differ by area and home type, and what risks sit behind each comparison. Raw transaction records do not answer this directly.

## 2. Users and stakeholders

| User | Decision supported |
|---|---|
| Individual and institutional investors | Where to look first, and which home types to compare |
| Developers and real estate companies | Where demand and price movement are strongest |
| Market research analysts | Evidence, definitions and limitations for reports |

Stakeholders: project owner (approves scope and results); the users above; data publishers (attribution and licence conditions).

## 3. Objectives

1. Compare sale prices, rents and activity across areas and home types.
2. Calculate gross rental yield on matched segments.
3. Group areas into investment profiles.
4. Forecast prices or rents only where history supports it.
5. Provide a transparent Investment Opportunity Score.
6. Deliver the findings in Power BI, a web dashboard, a report and an HTML presentation.

## 4. Scope

**In:** Dubai registered residential sales and rent contracts for apartments, villas, and townhouses where the source identifies them.

**Out:** commercial, office, retail, industrial and hospitality property; land; whole non-residential buildings; labour camps; asking prices used as transaction prices; net-return calculations without cost data.

Ambiguous records are quarantined and counted.

## 5. Assumptions

- Republished DLD records reflect the official register closely enough for market-level analysis. To be checked against official figures.
- AED is the only currency. Areas are stored in square metres and reported per square foot (1 sq m = 10.7639 sq ft).
- A lease start date is an acceptable time stamp for rents.

## 6. Success criteria

- Every published figure traces to a source file, a filter and a formula.
- KPIs agree across SQL, Python and Power BI, or differences are explained.
- Forecasts beat a simple baseline, or are reported as not reliable.
- A user can see what was calculated, how, and with what limits.
- Self-review target of 9.5/10, never reached by inflating a score.

## 7. Question backlog

Class: **S** supported, **P** partially supported, **N** not feasible. All classes are provisional until the full data is profiled. Pages: 1 Overview, 2 Sales, 3 Rental, 4 Investment, 5 Forecast, M Methodology, R report.

### A. Users and decisions (resolved)

| Question | Answer |
|---|---|
| Primary user? | Investors, investment companies, developers, analysts |
| Help choose property, or help companies expand? | Both, at area and segment level, not single properties |
| Residential or commercial? | Residential only |
| Whole market or apartments and villas first? | Apartments and villas first |
| Current opportunities or history? | Current opportunities, supported by history |
| What decision should the dashboard support? | Which areas and home types to shortlist for due diligence |

### B. Sales market

| ID | Question | Method | Page | Class |
|---|---|---|---|---|
| B1 | Which areas have the most sales? | Count by area | 1, 2 | S |
| B2 | Highest median sale prices? | Median by area and type | 2 | S |
| B3 | Lowest median price per sq ft? | Median by area and type | 2 | P: villa area definition unconfirmed |
| B4 | Are apartment prices growing faster than villa prices? | Year-over-year medians | 2 | S, villas may include townhouses |
| B5 | Ready versus off-plan differences? | Segment comparison, tests | 2 | S |
| B6 | Strongest year-over-year growth? | Growth with minimum sample | 2, 4 | S |
| B7 | Is volume associated with price? | Rank correlation | R | S, association only |
| B8 | High price but low activity? | Quadrant view | 2 | S |
| B9 | Which areas declined? | Year-over-year and trend | 2 | S |
| B10 | Price by bedrooms and type? | Segment medians | 2 | P: bedrooms missing on some records |

### C. Rental market

| ID | Question | Method | Page | Class |
|---|---|---|---|---|
| C1 | Highest annual rents? | Median by area and segment | 3 | P: single source, no contract ID |
| C2 | Fastest rental growth? | Year-over-year medians, new and renewed separated | 3 | P |
| C3 | Apartment or villa gross yields? | Matched segments | 3, 4 | P |
| C4 | Do rents and prices move together? | Time-series comparison | R | P |
| C5 | Do cheaper areas yield more? | Scatter and correlation | 4 | P |
| C6 | Rents by bedroom count? | Segment medians | 3 | P |
| C7 | High rent but few contracts? | Quadrant view | 3 | P |

### D. Investment

| ID | Question | Method | Page | Class |
|---|---|---|---|---|
| D1 | Highest gross yields? | Matched-segment yield | 4 | P |
| D2 | Is highest yield the best investment? | Yield against growth, stability, activity | 4, R | P |
| D3 | Yield combined with price growth? | Scatter and score | 4 | P |
| D4 | Emerging versus established areas? | Documented age and activity rule | 4 | P: rule to be defined |
| D5 | Apartment or villa by objective? | Segment profiles | 4, R | P |
| D6 | Opportunity relative to price level? | Score within price bands | 4 | P |
| D7 | High growth with higher volatility? | Volatility of monthly medians | 4 | S |
| D8 | Areas for long-term investors? | Cluster and stability profile | 4, R | P: not advice |
| D9 | Areas for rental income? | Yield and rental activity profile | 4, R | P: not advice |

### E. Statistics and machine learning

| ID | Question | Method | Page | Class |
|---|---|---|---|---|
| E1 | Can areas be segmented? | K-Means, hierarchical | 4 | S, quality to be tested |
| E2 | Forecast sale prices 6 or 12 months? | Baseline, statistical and ML models | 5 | P until backtested |
| E3 | Forecast rents? | Same | 5 | P until backtested |
| E4 | Factors associated with price? | Regression, SHAP | R | P: few property attributes |
| E5 | Rent growth related to price growth? | Lagged correlation | R | P |
| E6 | Unusual market behaviour? | Outlier and break detection | 4, 5 | S |
| E7 | Transparent opportunity score? | Weighted framework | 4 | P |
| E8 | Predict a single property's price? | Not planned | R | N: no floor, view, condition or unit identity |

### F. Data quality

| ID | Question | Method | Page | Class |
|---|---|---|---|---|
| F1 | Missing values and distribution? | Full profiling | M | S |
| F2 | Duplicates? | Key and row checks | M | P: rents have no ID |
| F3 | Implausible values? | Rules and distributions | M | S |
| F4 | Ready and off-plan separable? | Registration type | M | S for sales |
| F5 | Same geography and classes in both? | Mapping and match rate | M | P: untested |
| F6 | History long and consistent enough? | Coverage checks | M, 5 | P: untested |
| F7 | Registered or advertised? | Source lineage | M | S: registered |

### G. Product

| Question | Answer |
|---|---|
| One dashboard or focused pages? | Five Power BI pages plus methodology |
| Select and compare areas? | Yes |
| Interactive map? | Yes, if area names can be matched to boundaries |
| Forecasts beside actuals? | Yes, visibly distinct |
| Show the opportunity score? | Yes, with components and "Insufficient data" |
| Executive report? | Yes, plus an HTML presentation at the end |

## 8. KPIs

Defined in [kpi_definitions.md](kpi_definitions.md).

## 9. Data requirements

Sales: date, value, area, home type, size, bedrooms, ready or off-plan, project. Rents: start date, annual amount, area, home type, size, bedrooms, new or renewal, units. Geography: community boundaries and a name mapping. Details in [data_dictionary.md](data_dictionary.md).

## 10. Risks and limitations

| Risk | Response |
|---|---|
| Official files stay unavailable | Use documented republications; keep the source swappable |
| Third-party files change or vanish | Store dated copies with checksums |
| Classification schema changes | Versioned mapping rules and tests per period |
| Rent duplicates cannot be proven | Flag and run sensitivity checks |
| Area names do not match across sources | Explicit mapping table, report the match rate |
| Users read scores as advice | State that scores are comparison aids, not guarantees |

High yield does not mean a good investment. Costs, vacancy, liquidity, volatility and financing matter. Historical relationships and forecasts do not prove causation.
