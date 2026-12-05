# Sales & Discount Bleed Executive Report (`manual_compare`)

- **Source Dataset:** `sample_regional_sales.csv`
- **Scope:** Region = `West` | Category = `All`
- **Data Cleaning:** 18 raw -> 17 clean rows (dropped 1, imputed 2)

## Overall KPIs
- **Total Orders:** 5
- **Total Sales:** $1,430.00
- **Total Profit:** $-323.00
- **Average Discount:** 43.0%

## Category Breakdown
| Category | Orders | Sales | Profit |
| :--- | ---: | ---: | ---: |
| Furniture | 1 | $300.00 | $-30.00 |
| Office Supplies | 2 | $330.00 | $-53.00 |
| Technology | 2 | $800.00 | $-240.00 |

## Discount Bleed (>= 20.0% Discount & Negative Profit)
- **Loss-Making Orders:** 3
- **Total Profit Lost:** $-525.00

| Sub-Category | Loss Orders | Sales | Profit Lost | Avg Discount |
| :--- | ---: | ---: | ---: | ---: |
| Machines | 1 | $0.00 | $-400.00 | 100.0% |
| Binders | 1 | $120.00 | $-95.00 | 70.0% |
| Bookcases | 1 | $300.00 | $-30.00 | 25.0% |

## Discount Cap Simulation (Max 15.0%)
- **Orders Affected:** 2 (skipped 1 at 100% discount)
- **Current Profit:** $-323.00
- **Projected Profit:** $-63.00
- **Estimated Profit Recovered:** +$260.00

## Executive Recommendations (`deterministic_fallback`)
- Audit flagged 3 loss-making orders at >= 20.0% discount, costing $525.00 in profit.
- Primary margin leak comes from 'Machines' ($-400.00 net loss across discounted orders).
- Capping discounts at 15.0% across 2 orders projects +$260.00 in recovered profit.
