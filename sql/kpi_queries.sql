-- Warehouse KPI queries (ANSI SQL, tested on SQLite, ports to Fabric Warehouse / SQL Server
-- with only the date helpers changing). Each query mirrors a DAX measure in the model,
-- so the SQL doubles as a reconciliation check for the Power BI numbers.

-- Q1. Network scorecard by DC and fiscal year
WITH outbound AS (
    SELECT d.FiscalYear, o.DCKey,
           SUM(o.LinesOrdered)        AS lines_ordered,
           SUM(o.LinesShipped)        AS lines_shipped,
           SUM(o.LinesShippedOnTime)  AS lines_on_time
    FROM fact_outbound o
    JOIN dim_date d ON d.DateKey = o.DateKey
    GROUP BY d.FiscalYear, o.DCKey
),
labor AS (
    SELECT d.FiscalYear, l.DCKey,
           SUM(CASE WHEN f.IsDirect = 'True' THEN l.RegularHours + l.OvertimeHours END) AS direct_hours,
           SUM(l.RegularHours + l.OvertimeHours) AS total_hours,
           SUM(l.OvertimeHours)                  AS overtime_hours,
           SUM(l.LaborCost)                      AS labor_cost
    FROM fact_labor l
    JOIN dim_date d     ON d.DateKey = l.DateKey
    JOIN dim_function f ON f.FunctionKey = l.FunctionKey
    GROUP BY d.FiscalYear, l.DCKey
)
SELECT o.FiscalYear,
       dc.DCName,
       ROUND(1.0 * o.lines_shipped / l.direct_hours, 1)              AS lines_per_direct_hour,
       t.LinesPerHourTarget                                          AS lph_target,
       ROUND(100.0 * o.lines_shipped / o.lines_ordered, 1)           AS fill_rate_pct,
       ROUND(100.0 * o.lines_on_time / o.lines_shipped, 1)           AS on_time_pct,
       ROUND(100.0 * l.overtime_hours / l.total_hours, 1)            AS overtime_pct,
       ROUND(l.labor_cost / o.lines_shipped, 3)                      AS labor_cost_per_line
FROM outbound o
JOIN labor l      ON l.FiscalYear = o.FiscalYear AND l.DCKey = o.DCKey
JOIN dim_dc dc    ON dc.DCKey = o.DCKey
JOIN kpi_target t ON t.DCKey = o.DCKey AND t.FiscalYearNum = 2000 + CAST(SUBSTR(o.FiscalYear, 3, 2) AS INTEGER)
ORDER BY o.FiscalYear, dc.DCCode;

-- Q2. Productivity by fiscal period, with same-period-last-year comparison
WITH period AS (
    SELECT d.FiscalYearNum, d.FiscalPeriod, o.DCKey,
           SUM(o.LinesShipped) AS lines_shipped
    FROM fact_outbound o
    JOIN dim_date d ON d.DateKey = o.DateKey
    GROUP BY d.FiscalYearNum, d.FiscalPeriod, o.DCKey
),
hours AS (
    SELECT d.FiscalYearNum, d.FiscalPeriod, l.DCKey,
           SUM(l.RegularHours + l.OvertimeHours) AS direct_hours
    FROM fact_labor l
    JOIN dim_date d     ON d.DateKey = l.DateKey
    JOIN dim_function f ON f.FunctionKey = l.FunctionKey AND f.IsDirect = 'True'
    GROUP BY d.FiscalYearNum, d.FiscalPeriod, l.DCKey
),
lph AS (
    SELECT p.FiscalYearNum, p.FiscalPeriod, p.DCKey,
           1.0 * p.lines_shipped / h.direct_hours AS lph
    FROM period p
    JOIN hours h USING (FiscalYearNum, FiscalPeriod, DCKey)
)
SELECT cur.FiscalYearNum, cur.FiscalPeriod, dc.DCCode,
       ROUND(cur.lph, 1)                AS lph,
       ROUND(py.lph, 1)                 AS lph_py,
       ROUND(cur.lph - py.lph, 1)       AS lph_change
FROM lph cur
LEFT JOIN lph py
       ON py.DCKey = cur.DCKey
      AND py.FiscalPeriod = cur.FiscalPeriod
      AND py.FiscalYearNum = cur.FiscalYearNum - 1
JOIN dim_dc dc ON dc.DCKey = cur.DCKey
ORDER BY cur.FiscalYearNum, cur.FiscalPeriod, dc.DCCode;

-- Q3. Inventory turns by department, FY26 (annualized COGS / average weekly on-hand)
WITH cogs AS (
    SELECT o.DeptKey, SUM(o.ExtCost) AS cogs, COUNT(DISTINCT d.DateKey) AS days_with_sales
    FROM fact_outbound o
    JOIN dim_date d ON d.DateKey = o.DateKey AND d.FiscalYearNum = 2026
    GROUP BY o.DeptKey
),
inv AS (
    SELECT i.DeptKey, AVG(week_total) AS avg_on_hand
    FROM (
        SELECT DeptKey, WeekEndDateKey, SUM(OnHandCost) AS week_total
        FROM fact_inventory i
        JOIN dim_date d ON d.DateKey = i.WeekEndDateKey AND d.FiscalYearNum = 2026
        GROUP BY DeptKey, WeekEndDateKey
    ) i
    GROUP BY i.DeptKey
)
SELECT dp.Department,
       ROUND(c.cogs / 1e6, 1)                     AS cogs_musd,
       ROUND(i.avg_on_hand / 1e6, 1)              AS avg_inventory_musd,
       ROUND(c.cogs / i.avg_on_hand, 1)           AS inventory_turns,
       ROUND(52.0 / (c.cogs / i.avg_on_hand), 1)  AS weeks_of_supply
FROM cogs c
JOIN inv i USING (DeptKey)
JOIN dim_department dp USING (DeptKey)
ORDER BY inventory_turns;
