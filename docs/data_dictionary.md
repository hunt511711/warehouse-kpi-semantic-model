# Data dictionary

All data is synthetic, produced by `generator/generate_data.py` (seed `20240630`). The network, DC names, departments and every number are invented.

## Calendar

| Table | Grain | Notes |
|---|---|---|
| `dim_date` | 1 row per day, FY25 to FY26 | Retail 4-4-5 fiscal calendar. FY starts on the Sunday on or before July 1. `DateKeyPY` points to the same fiscal day last year (364 days back) and drives the prior-year measures. |

## Dimensions

| Table | Rows | Key | Notes |
|---|---:|---|---|
| `dim_dc` | 6 | `DCKey` | Distribution centers, region, size, and the manager and regional director emails used by row-level security. |
| `dim_department` | 12 | `DeptKey` | Product departments and handling class (Each, Case, Bulk). |
| `dim_function` | 4 | `FunctionKey` | Labor functions. `IsDirect` separates receiving, picking and shipping from indirect work. |
| `kpi_target` | 12 | `DCKey` + `FiscalYearNum` | Annual goals per DC: lines per hour, fill rate, on-time, overtime, dock to stock. |

## Facts

| Table | Grain | Measures it feeds |
|---|---|---|
| `fact_outbound` | day x DC x department | Orders, lines ordered and shipped, on-time lines, units, cube, cost of goods shipped |
| `fact_inbound` | day x DC | POs and lines received, units received, dock-to-stock hours |
| `fact_labor` | day x DC x function | Regular and overtime hours, headcount, labor cost |
| `fact_inventory` | week (Saturday) x DC x department | On-hand cost and units, for turns and weeks of supply |

## Patterns built into the data

So the model has something to find, the generator plants a few stories:

- **Spring peak:** volume rises about 25% in April and May. Fill rate, on-time and productivity all dip when it does.
- **Improving DCs:** Prairie Glen (a newer site on a learning curve) and Maple Falls gain productivity every period.
- **A slipping DC:** Harbor Point loses about 5% productivity a year, its on-time rate falls, and dock-to-stock time grows.
- **Seasonal inventory:** Outdoor Living and Seasonal carry roughly 40% more weeks of supply, so their turns are lowest.
