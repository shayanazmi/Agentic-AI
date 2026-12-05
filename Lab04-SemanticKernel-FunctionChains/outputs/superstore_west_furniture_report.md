# Sales & Discount Bleed Executive Report (`superstore_west_furniture`)

- **Source Dataset:** `superstore.csv`
- **Scope:** Region = `West` | Category = `Furniture`
- **Data Cleaning:** 10800 raw -> 9994 clean rows (dropped 806, imputed 11)

## Overall KPIs
- **Total Orders:** 707
- **Total Sales:** $252,612.74
- **Total Profit:** $11,504.95
- **Average Discount:** 13.14%

## Category Breakdown
| Category | Orders | Sales | Profit |
| :--- | ---: | ---: | ---: |
| Furniture | 707 | $252,612.74 | $11,504.95 |

## Discount Bleed (>= 20.0% Discount & Negative Profit)
- **Loss-Making Orders:** 138
- **Total Profit Lost:** $-12,329.23

| Sub-Category | Loss Orders | Sales | Profit Lost | Avg Discount |
| :--- | ---: | ---: | ---: | ---: |
| Tables | 49 | $23,883.84 | $-5,956.67 | 31.0% |
| Bookcases | 15 | $2,459.38 | $-3,894.94 | 70.0% |
| Chairs | 67 | $21,361.21 | $-2,390.38 | 20.0% |

## Discount Cap Simulation (Max 15.0%)
- **Orders Affected:** 361 (skipped 0 at 100% discount)
- **Current Profit:** $11,504.95
- **Projected Profit:** $30,510.18
- **Estimated Profit Recovered:** +$19,005.23

## Executive Recommendations (`deterministic_fallback`)
- Audit flagged 138 loss-making orders at >= 20.0% discount, costing $12,329.23 in profit.
- Primary margin leak comes from 'Tables' ($-5,956.67 net loss across discounted orders).
- Capping discounts at 15.0% across 361 orders projects +$19,005.23 in recovered profit.
