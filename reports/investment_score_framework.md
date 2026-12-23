# Investment Opportunity Score

## Definition

Score = 0.30 G + 0.25 Y + 0.20 A + 0.15 V + 0.10 R

| Part | Measure | Better when | Weight |
|---|---|---|---:|
| G price growth | Like-for-like year-on-year change | Higher | 30% |
| Y yield | Matched-segment gross yield, ready homes | Higher | 25% |
| A rent growth | Like-for-like year-on-year change | Higher | 20% |
| V activity | Sales in the last 12 months | Higher | 15% |
| R stability | Spread of monthly price changes over 36 months | Lower | 10% |

The weights are assumptions from the project blueprint, not findings.

- **Unit scored:** one area and home type.
- **Normalisation:** percentile position from 0 to 100 within the home type.
- **Eligibility:** all five parts present and at least 30 sales.
- **Missing data:** never zero-filled or re-weighted. 53 rows are scored and 217 show "Insufficient data".

## Sensitivity

| Test | Result |
|---|---|
| Each weight raised or lowered by half; equal weights; min-max scaling | Rank correlation with baseline at least 0.958; largest move 9 places |
| 5,000 random weight sets around the baseline | Published as the "likely rank range" (5th to 95th percentile) |
| Same method on the window ending May 2026 | Rank correlation 0.75 for apartments, 0.49 for villas |

## Reading a score

Ranking is more sensitive to **when** it is measured than to the weights. Villa rankings should not be relied on. A score compares areas with each other; it does not say any area is a good purchase.
