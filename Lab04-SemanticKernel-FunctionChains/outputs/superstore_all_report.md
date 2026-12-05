# Sales & Discount Bleed Executive Report (`superstore_all`)

- **Source Dataset:** `superstore.csv`
- **Scope:** Region = `All` | Category = `All`
- **Data Cleaning:** 10800 raw -> 9994 clean rows (dropped 806, imputed 11)

## Overall KPIs
- **Total Orders:** 9,994
- **Total Sales:** $2,297,200.86
- **Total Profit:** $286,397.02
- **Average Discount:** 15.62%

## Category Breakdown
| Category | Orders | Sales | Profit |
| :--- | ---: | ---: | ---: |
| Furniture | 2,121 | $741,999.80 | $18,451.27 |
| Office Supplies | 6,026 | $719,047.03 | $122,490.80 |
| Technology | 1,847 | $836,154.03 | $145,454.95 |

## Discount Bleed (>= 20.0% Discount & Negative Profit)
- **Loss-Making Orders:** 1,850
- **Total Profit Lost:** $-155,773.31

| Sub-Category | Loss Orders | Sales | Profit Lost | Avg Discount |
| :--- | ---: | ---: | ---: | ---: |
| Binders | 613 | $36,140.61 | $-38,510.50 | 74.0% |
| Tables | 203 | $104,978.55 | $-32,412.15 | 37.0% |
| Machines | 44 | $72,456.25 | $-30,118.67 | 58.0% |
| Bookcases | 92 | $42,191.59 | $-11,823.50 | 39.0% |
| Chairs | 231 | $90,482.11 | $-9,851.57 | 26.0% |

## Discount Cap Simulation (Max 15.0%)
- **Orders Affected:** 5,050 (skipped 0 at 100% discount)
- **Current Profit:** $286,397.02
- **Projected Profit:** $589,747.74
- **Estimated Profit Recovered:** +$303,350.71

## Executive Recommendations (`nvidia_nim`)
- 1,850 loss-making orders with discounts ≥20% lost $155,773.31 in profit, primarily from Binders (613 orders, -$38,510.50), Tables (-$32,412.15), and Machines (-$30,118.67).
- Capping discounts at 15% for 5,050 orders is projected to recover $303,350.71 in profit, lifting total profit from $286,397.02 to $589,747.74.
- Immediately enforce the 15% discount cap, prioritize subcategory monitoring for Binders and Tables, and redirect recovered margin toward strategic pricing or cost controls.
