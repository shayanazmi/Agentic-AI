# Sales & Discount Bleed Executive Report (`wrapper_smoke_test`)

- **Source Dataset:** `sample_regional_sales.csv`
- **Scope:** Region = `All` | Category = `All`
- **Data Cleaning:** 18 raw -> 17 clean rows (dropped 1, imputed 2)

## Overall KPIs
- **Total Orders:** 17
- **Total Sales:** $5,750.00
- **Total Profit:** $-575.00
- **Average Discount:** 32.65%

## Category Breakdown
| Category | Orders | Sales | Profit |
| :--- | ---: | ---: | ---: |
| Furniture | 6 | $2,345.00 | $-257.00 |
| Office Supplies | 6 | $555.00 | $-123.00 |
| Technology | 5 | $2,850.00 | $-195.00 |

## Discount Bleed (>= 20.0% Discount & Negative Profit)
- **Loss-Making Orders:** 9
- **Total Profit Lost:** $-1,135.00

| Sub-Category | Loss Orders | Sales | Profit Lost | Avg Discount |
| :--- | ---: | ---: | ---: | ---: |
| Machines | 2 | $900.00 | $-620.00 | 75.0% |
| Tables | 2 | $1,120.00 | $-230.00 | 38.0% |
| Binders | 3 | $215.00 | $-210.00 | 70.0% |
| Chairs | 1 | $450.00 | $-45.00 | 30.0% |
| Bookcases | 1 | $300.00 | $-30.00 | 25.0% |

## Discount Cap Simulation (Max 15.0%)
- **Orders Affected:** 9 (skipped 1 at 100% discount)
- **Current Profit:** $-575.00
- **Projected Profit:** $1,026.16
- **Estimated Profit Recovered:** +$1,601.16

## Executive Recommendations (`deterministic_fallback`)
- Audit flagged 9 loss-making orders at >= 20.0% discount, costing $1,135.00 in profit.
- Primary margin leak comes from 'Machines' ($-620.00 net loss across discounted orders).
- Capping discounts at 15.0% across 9 orders projects +$1,601.16 in recovered profit.
