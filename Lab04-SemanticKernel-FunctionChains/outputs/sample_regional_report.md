# Sales & Discount Bleed Executive Report (`sample_regional`)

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

## Discount Cap Simulation (Max 15.0%)
- **Orders Affected:** 9 (skipped 1 at 100% discount)
- **Current Profit:** $-575.00
- **Projected Profit:** $1,026.16
- **Estimated Profit Recovered:** +$1,601.16

## Executive Recommendations (`nvidia_nim`)
- 9 of 17 orders lost money, producing -$575 profit on $5,750 sales with a 32.65% average discount.
- Machines, Tables, and Binders drove $620, $230, and $210 in profit loss respectively, with average discounts of 75%, 38%, and 70%.
- Capping discounts at 15% would affect 9 orders, skip 1 full-discount order, and recover $1,601.16 in profit, shifting net result from -$575 to +$1,026.16.
