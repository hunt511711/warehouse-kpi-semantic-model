# Measure catalog

Generated from `scripts/build_semantic_model.py`. Every measure lives in the `_Measures` table, grouped by display folder.

## Volume

### Orders

Customer orders shipped.

```dax
SUM ( fact_outbound[Orders] )
```

### Lines Ordered

Order lines requested by customers.

```dax
SUM ( fact_outbound[LinesOrdered] )
```

### Lines Shipped

Order lines picked and shipped.

```dax
SUM ( fact_outbound[LinesShipped] )
```

### Units Shipped

Selling units shipped.

```dax
SUM ( fact_outbound[UnitsShipped] )
```

### Cube Shipped

Cubic feet shipped.

```dax
SUM ( fact_outbound[CubeShipped] )
```

### Lines Received

Purchase order lines received.

```dax
SUM ( fact_inbound[LinesReceived] )
```

### COGS Shipped

Extended cost of goods shipped.

```dax
SUM ( fact_outbound[ExtCost] )
```

## Service

### Fill Rate %

Share of ordered lines that shipped. Line fill rate.

```dax
DIVIDE ( [Lines Shipped], [Lines Ordered] )
```

### On-Time Ship %

Share of shipped lines that left on the scheduled day.

```dax
DIVIDE ( SUM ( fact_outbound[LinesShippedOnTime] ), [Lines Shipped] )
```

### Dock to Stock Hrs

Hours from receipt to putaway, weighted by lines received.

```dax
DIVIDE (
    SUMX ( fact_inbound, fact_inbound[DockToStockHours] * fact_inbound[LinesReceived] ),
    [Lines Received]
)
```

## Labor

### Total Hours

All paid hours.

```dax
SUM ( fact_labor[RegularHours] ) + SUM ( fact_labor[OvertimeHours] )
```

### Direct Hours

Hours in receiving, picking and shipping.

```dax
CALCULATE ( [Total Hours], dim_function[IsDirect] = TRUE () )
```

### Overtime Hours

Paid overtime hours.

```dax
SUM ( fact_labor[OvertimeHours] )
```

### Overtime %

Overtime share of paid hours.

```dax
DIVIDE ( [Overtime Hours], [Total Hours] )
```

### Labor Cost

Wages including overtime premium.

```dax
SUM ( fact_labor[LaborCost] )
```

### Avg Daily Headcount

Average people scheduled per working day.

```dax
AVERAGEX ( VALUES ( dim_date[DateKey] ), CALCULATE ( SUM ( fact_labor[Headcount] ) ) )
```

## Productivity

### Lines per Direct Hour

Headline productivity KPI: shipped lines per direct labor hour.

```dax
DIVIDE ( [Lines Shipped], [Direct Hours] )
```

### Units per Direct Hour

Units per direct hour.

```dax
DIVIDE ( [Units Shipped], [Direct Hours] )
```

### Labor Cost per Line

All labor cost per shipped line.

```dax
DIVIDE ( [Labor Cost], [Lines Shipped] )
```

## Inventory

### Avg Inventory Cost

Average of weekly on-hand snapshots in the period.

```dax
AVERAGEX (
    VALUES ( fact_inventory[WeekEndDateKey] ),
    CALCULATE ( SUM ( fact_inventory[OnHandCost] ) )
)
```

### Inventory Turns

Annualized COGS divided by average inventory at cost.

```dax
VAR _days = COUNTROWS ( dim_date )
VAR _annualCOGS = DIVIDE ( [COGS Shipped] * 364, _days )
RETURN
    DIVIDE ( _annualCOGS, [Avg Inventory Cost] )
```

### Weeks of Supply

52 weeks divided by turns.

```dax
DIVIDE ( 52, [Inventory Turns] )
```

## Targets

### Lines per Hour Target

Target lines per direct hour, weighted by each DC's hours so roll-ups stay fair.

```dax
VAR _fy = MAX ( dim_date[FiscalYearNum] )
VAR _weighted =
    SUMX (
        VALUES ( dim_dc[DCKey] ),
        [Direct Hours]
            * CALCULATE ( MAX ( kpi_target[LinesPerHourTarget] ), kpi_target[FiscalYearNum] = _fy )
    )
RETURN
    DIVIDE ( _weighted, [Direct Hours] )
```

### Lines per Hour vs Target %

How far productivity is above (+) or below (-) target.

```dax
DIVIDE ( [Lines per Direct Hour], [Lines per Hour Target] ) - 1
```

### Fill Rate Target

Line fill rate goal.

```dax
VAR _fy = MAX ( dim_date[FiscalYearNum] )
RETURN
    CALCULATE ( AVERAGE ( kpi_target[FillRateTarget] ), kpi_target[FiscalYearNum] = _fy )
```

### Overtime % Target

Overtime ceiling.

```dax
VAR _fy = MAX ( dim_date[FiscalYearNum] )
RETURN
    CALCULATE ( AVERAGE ( kpi_target[OvertimePctTarget] ), kpi_target[FiscalYearNum] = _fy )
```

### Productivity Status

Text status for scorecards: On target, Watch (within 5%), Below target.

```dax
VAR _v = [Lines per Hour vs Target %]
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( _v ), BLANK (),
        _v >= 0, "On target",
        _v >= -0.05, "Watch",
        "Below target"
    )
```

## Time Intelligence

### Lines Shipped PY

Same fiscal days last year (364 days back), so weekdays line up.

```dax
CALCULATE (
    [Lines Shipped],
    REMOVEFILTERS ( dim_date ),
    TREATAS ( VALUES ( dim_date[DateKeyPY] ), dim_date[DateKey] )
)
```

### Lines Shipped YoY %

Year-over-year change in lines shipped.

```dax
DIVIDE ( [Lines Shipped] - [Lines Shipped PY], [Lines Shipped PY] )
```

### Lines per Direct Hour PY

Productivity for the same fiscal days last year.

```dax
CALCULATE (
    [Lines per Direct Hour],
    REMOVEFILTERS ( dim_date ),
    TREATAS ( VALUES ( dim_date[DateKeyPY] ), dim_date[DateKey] )
)
```

### Lines per Direct Hour YoY

Change in lines per hour versus last year.

```dax
[Lines per Direct Hour] - [Lines per Direct Hour PY]
```

### Lines Shipped FYTD

Fiscal year to date on the 4-4-5 calendar.

```dax
VAR _fy = MAX ( dim_date[FiscalYearNum] )
VAR _last = MAX ( dim_date[Date] )
RETURN
    CALCULATE (
        [Lines Shipped],
        REMOVEFILTERS ( dim_date ),
        dim_date[FiscalYearNum] = _fy,
        dim_date[Date] <= _last
    )
```

### Lines per Direct Hour FYTD

Fiscal-year-to-date productivity.

```dax
VAR _fy = MAX ( dim_date[FiscalYearNum] )
VAR _last = MAX ( dim_date[Date] )
RETURN
    CALCULATE (
        [Lines per Direct Hour],
        REMOVEFILTERS ( dim_date ),
        dim_date[FiscalYearNum] = _fy,
        dim_date[Date] <= _last
    )
```

## Row-level security

- **DC Manager:** Sees only the DC they manage. Filter on `dim_dc`: `[ManagerEmail] = USERPRINCIPALNAME ()`
- **Regional Director:** Sees every DC in their region. Filter on `dim_dc`: `[RegionDirectorEmail] = USERPRINCIPALNAME ()`
