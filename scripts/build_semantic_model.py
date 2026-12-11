"""Write the Power BI semantic model as TMDL (PBIP format) from one Python spec.

Keeping the model as code means every table, relationship, measure and role
is reviewable in a pull request. Run from the repo root:

    python scripts/build_semantic_model.py
"""
from __future__ import annotations

import json
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "WarehouseKPI"
SM = ROOT / "powerbi" / f"{NAME}.SemanticModel"
RPT = ROOT / "powerbi" / f"{NAME}.Report"
NS = uuid.UUID("6f1c2d3e-0000-4000-8000-000000000001")  # stable lineage tags

T = "\t"

# column spec: (name, tmdl dataType, M type, extra props)
TABLES: dict[str, dict] = {
    "dim_date": {
        "dataCategory": "Time",
        "columns": [
            ("DateKey", "int64", "Int64.Type", {"isHidden": True}),
            ("Date", "dateTime", "type date", {"isKey": True, "formatString": "yyyy-mm-dd"}),
            ("Year", "int64", "Int64.Type", {}),
            ("MonthNum", "int64", "Int64.Type", {"isHidden": True}),
            ("MonthName", "string", "type text", {"sortByColumn": "MonthNum"}),
            ("DayOfWeek", "string", "type text", {"sortByColumn": "DayOfWeekNum"}),
            ("DayOfWeekNum", "int64", "Int64.Type", {"isHidden": True}),
            ("IsWorkday", "boolean", "type logical", {}),
            ("FiscalYearNum", "int64", "Int64.Type", {"isHidden": True}),
            ("FiscalYear", "string", "type text", {"sortByColumn": "FiscalYearNum"}),
            ("FiscalQuarter", "string", "type text", {}),
            ("FiscalPeriod", "int64", "Int64.Type", {"isHidden": True}),
            ("FiscalPeriodLabel", "string", "type text", {"sortByColumn": "FiscalPeriod"}),
            ("FiscalWeek", "int64", "Int64.Type", {}),
            ("FiscalYearPeriod", "string", "type text", {"sortByColumn": "FiscalYearPeriodSort"}),
            ("FiscalYearPeriodSort", "int64", "Int64.Type", {"isHidden": True}),
            ("DateKeyPY", "int64", "Int64.Type", {"isHidden": True}),
        ],
    },
    "dim_dc": {
        "columns": [
            ("DCKey", "int64", "Int64.Type", {"isHidden": True}),
            ("DCCode", "string", "type text", {}),
            ("DCName", "string", "type text", {}),
            ("Region", "string", "type text", {}),
            ("SquareFeet", "int64", "Int64.Type", {"formatString": "#,0"}),
            ("ManagerEmail", "string", "type text", {"isHidden": True}),
            ("RegionDirectorEmail", "string", "type text", {"isHidden": True}),
        ],
    },
    "dim_department": {
        "columns": [
            ("DeptKey", "int64", "Int64.Type", {"isHidden": True}),
            ("Department", "string", "type text", {}),
            ("HandlingClass", "string", "type text", {}),
        ],
    },
    "dim_function": {
        "columns": [
            ("FunctionKey", "int64", "Int64.Type", {"isHidden": True}),
            ("Function", "string", "type text", {}),
            ("IsDirect", "boolean", "type logical", {}),
        ],
    },
    "kpi_target": {
        "isHidden": True,
        "columns": [
            ("DCKey", "int64", "Int64.Type", {}),
            ("FiscalYearNum", "int64", "Int64.Type", {}),
            ("LinesPerHourTarget", "double", "type number", {}),
            ("FillRateTarget", "double", "type number", {}),
            ("OnTimeTarget", "double", "type number", {}),
            ("OvertimePctTarget", "double", "type number", {}),
            ("DockToStockHoursTarget", "double", "type number", {}),
        ],
    },
    "fact_outbound": {
        "columns": [
            ("DateKey", "int64", "Int64.Type", {"isHidden": True}),
            ("DCKey", "int64", "Int64.Type", {"isHidden": True}),
            ("DeptKey", "int64", "Int64.Type", {"isHidden": True}),
            ("Orders", "int64", "Int64.Type", {"isHidden": True}),
            ("LinesOrdered", "int64", "Int64.Type", {"isHidden": True}),
            ("LinesShipped", "int64", "Int64.Type", {"isHidden": True}),
            ("LinesShippedOnTime", "int64", "Int64.Type", {"isHidden": True}),
            ("UnitsShipped", "int64", "Int64.Type", {"isHidden": True}),
            ("CubeShipped", "double", "type number", {"isHidden": True}),
            ("ExtCost", "double", "Currency.Type", {"isHidden": True}),
        ],
    },
    "fact_inbound": {
        "columns": [
            ("DateKey", "int64", "Int64.Type", {"isHidden": True}),
            ("DCKey", "int64", "Int64.Type", {"isHidden": True}),
            ("POsReceived", "int64", "Int64.Type", {"isHidden": True}),
            ("LinesReceived", "int64", "Int64.Type", {"isHidden": True}),
            ("UnitsReceived", "int64", "Int64.Type", {"isHidden": True}),
            ("DockToStockHours", "double", "type number", {"isHidden": True}),
        ],
    },
    "fact_labor": {
        "columns": [
            ("DateKey", "int64", "Int64.Type", {"isHidden": True}),
            ("DCKey", "int64", "Int64.Type", {"isHidden": True}),
            ("FunctionKey", "int64", "Int64.Type", {"isHidden": True}),
            ("RegularHours", "double", "type number", {"isHidden": True}),
            ("OvertimeHours", "double", "type number", {"isHidden": True}),
            ("Headcount", "int64", "Int64.Type", {"isHidden": True}),
            ("LaborCost", "double", "Currency.Type", {"isHidden": True}),
        ],
    },
    "fact_inventory": {
        "columns": [
            ("WeekEndDateKey", "int64", "Int64.Type", {"isHidden": True}),
            ("DCKey", "int64", "Int64.Type", {"isHidden": True}),
            ("DeptKey", "int64", "Int64.Type", {"isHidden": True}),
            ("OnHandCost", "double", "Currency.Type", {"isHidden": True}),
            ("OnHandUnits", "int64", "Int64.Type", {"isHidden": True}),
        ],
    },
}

RELATIONSHIPS = [
    ("fact_outbound.DateKey", "dim_date.DateKey"),
    ("fact_outbound.DCKey", "dim_dc.DCKey"),
    ("fact_outbound.DeptKey", "dim_department.DeptKey"),
    ("fact_inbound.DateKey", "dim_date.DateKey"),
    ("fact_inbound.DCKey", "dim_dc.DCKey"),
    ("fact_labor.DateKey", "dim_date.DateKey"),
    ("fact_labor.DCKey", "dim_dc.DCKey"),
    ("fact_labor.FunctionKey", "dim_function.FunctionKey"),
    ("fact_inventory.WeekEndDateKey", "dim_date.DateKey"),
    ("fact_inventory.DCKey", "dim_dc.DCKey"),
    ("fact_inventory.DeptKey", "dim_department.DeptKey"),
    ("kpi_target.DCKey", "dim_dc.DCKey"),
]

# (display folder, name, DAX, format string, description)
MEASURES = [
    # ---- Volume
    ("1 Volume", "Orders", "SUM ( fact_outbound[Orders] )", "#,0", "Customer orders shipped."),
    ("1 Volume", "Lines Ordered", "SUM ( fact_outbound[LinesOrdered] )", "#,0", "Order lines requested by customers."),
    ("1 Volume", "Lines Shipped", "SUM ( fact_outbound[LinesShipped] )", "#,0", "Order lines picked and shipped."),
    ("1 Volume", "Units Shipped", "SUM ( fact_outbound[UnitsShipped] )", "#,0", "Selling units shipped."),
    ("1 Volume", "Cube Shipped", "SUM ( fact_outbound[CubeShipped] )", "#,0", "Cubic feet shipped."),
    ("1 Volume", "Lines Received", "SUM ( fact_inbound[LinesReceived] )", "#,0", "Purchase order lines received."),
    ("1 Volume", "COGS Shipped", "SUM ( fact_outbound[ExtCost] )", "$#,0", "Extended cost of goods shipped."),
    # ---- Service
    ("2 Service", "Fill Rate %", "DIVIDE ( [Lines Shipped], [Lines Ordered] )", "0.0%",
     "Share of ordered lines that shipped. Line fill rate."),
    ("2 Service", "On-Time Ship %", "DIVIDE ( SUM ( fact_outbound[LinesShippedOnTime] ), [Lines Shipped] )", "0.0%",
     "Share of shipped lines that left on the scheduled day."),
    ("2 Service", "Dock to Stock Hrs",
     "DIVIDE (\n\tSUMX ( fact_inbound, fact_inbound[DockToStockHours] * fact_inbound[LinesReceived] ),\n\t[Lines Received]\n)",
     "0.0", "Hours from receipt to putaway, weighted by lines received."),
    # ---- Labor
    ("3 Labor", "Total Hours", "SUM ( fact_labor[RegularHours] ) + SUM ( fact_labor[OvertimeHours] )", "#,0", "All paid hours."),
    ("3 Labor", "Direct Hours", "CALCULATE ( [Total Hours], dim_function[IsDirect] = TRUE () )", "#,0",
     "Hours in receiving, picking and shipping."),
    ("3 Labor", "Overtime Hours", "SUM ( fact_labor[OvertimeHours] )", "#,0", "Paid overtime hours."),
    ("3 Labor", "Overtime %", "DIVIDE ( [Overtime Hours], [Total Hours] )", "0.0%", "Overtime share of paid hours."),
    ("3 Labor", "Labor Cost", "SUM ( fact_labor[LaborCost] )", "$#,0", "Wages including overtime premium."),
    ("3 Labor", "Avg Daily Headcount",
     "AVERAGEX ( VALUES ( dim_date[DateKey] ), CALCULATE ( SUM ( fact_labor[Headcount] ) ) )", "#,0",
     "Average people scheduled per working day."),
    # ---- Productivity
    ("4 Productivity", "Lines per Direct Hour", "DIVIDE ( [Lines Shipped], [Direct Hours] )", "0.0",
     "Headline productivity KPI: shipped lines per direct labor hour."),
    ("4 Productivity", "Units per Direct Hour", "DIVIDE ( [Units Shipped], [Direct Hours] )", "0.0", "Units per direct hour."),
    ("4 Productivity", "Labor Cost per Line", "DIVIDE ( [Labor Cost], [Lines Shipped] )", "$0.000", "All labor cost per shipped line."),
    # ---- Inventory
    ("5 Inventory", "Avg Inventory Cost",
     "AVERAGEX (\n\tVALUES ( fact_inventory[WeekEndDateKey] ),\n\tCALCULATE ( SUM ( fact_inventory[OnHandCost] ) )\n)",
     "$#,0", "Average of weekly on-hand snapshots in the period."),
    ("5 Inventory", "Inventory Turns",
     "VAR _days = COUNTROWS ( dim_date )\nVAR _annualCOGS = DIVIDE ( [COGS Shipped] * 364, _days )\nRETURN\n\tDIVIDE ( _annualCOGS, [Avg Inventory Cost] )",
     "0.0", "Annualized COGS divided by average inventory at cost."),
    ("5 Inventory", "Weeks of Supply", "DIVIDE ( 52, [Inventory Turns] )", "0.0", "52 weeks divided by turns."),
    # ---- Targets
    ("6 Targets", "Lines per Hour Target",
     "VAR _fy = MAX ( dim_date[FiscalYearNum] )\nVAR _weighted =\n\tSUMX (\n\t\tVALUES ( dim_dc[DCKey] ),\n\t\t[Direct Hours]\n\t\t\t* CALCULATE ( MAX ( kpi_target[LinesPerHourTarget] ), kpi_target[FiscalYearNum] = _fy )\n\t)\nRETURN\n\tDIVIDE ( _weighted, [Direct Hours] )",
     "0.0", "Target lines per direct hour, weighted by each DC's hours so roll-ups stay fair."),
    ("6 Targets", "Lines per Hour vs Target %", "DIVIDE ( [Lines per Direct Hour], [Lines per Hour Target] ) - 1", "+0.0%;-0.0%;0.0%",
     "How far productivity is above (+) or below (-) target."),
    ("6 Targets", "Fill Rate Target",
     "VAR _fy = MAX ( dim_date[FiscalYearNum] )\nRETURN\n\tCALCULATE ( AVERAGE ( kpi_target[FillRateTarget] ), kpi_target[FiscalYearNum] = _fy )",
     "0.0%", "Line fill rate goal."),
    ("6 Targets", "Overtime % Target",
     "VAR _fy = MAX ( dim_date[FiscalYearNum] )\nRETURN\n\tCALCULATE ( AVERAGE ( kpi_target[OvertimePctTarget] ), kpi_target[FiscalYearNum] = _fy )",
     "0.0%", "Overtime ceiling."),
    ("6 Targets", "Productivity Status",
     "VAR _v = [Lines per Hour vs Target %]\nRETURN\n\tSWITCH (\n\t\tTRUE (),\n\t\tISBLANK ( _v ), BLANK (),\n\t\t_v >= 0, \"On target\",\n\t\t_v >= -0.05, \"Watch\",\n\t\t\"Below target\"\n\t)",
     None, "Text status for scorecards: On target, Watch (within 5%), Below target."),
    # ---- Time intelligence on the custom 4-4-5 calendar
    ("7 Time Intelligence", "Lines Shipped PY",
     "CALCULATE (\n\t[Lines Shipped],\n\tREMOVEFILTERS ( dim_date ),\n\tTREATAS ( VALUES ( dim_date[DateKeyPY] ), dim_date[DateKey] )\n)",
     "#,0", "Same fiscal days last year (364 days back), so weekdays line up."),
    ("7 Time Intelligence", "Lines Shipped YoY %", "DIVIDE ( [Lines Shipped] - [Lines Shipped PY], [Lines Shipped PY] )", "+0.0%;-0.0%;0.0%",
     "Year-over-year change in lines shipped."),
    ("7 Time Intelligence", "Lines per Direct Hour PY",
     "CALCULATE (\n\t[Lines per Direct Hour],\n\tREMOVEFILTERS ( dim_date ),\n\tTREATAS ( VALUES ( dim_date[DateKeyPY] ), dim_date[DateKey] )\n)",
     "0.0", "Productivity for the same fiscal days last year."),
    ("7 Time Intelligence", "Lines per Direct Hour YoY",
     "[Lines per Direct Hour] - [Lines per Direct Hour PY]", "+0.0;-0.0;0.0", "Change in lines per hour versus last year."),
    ("7 Time Intelligence", "Lines Shipped FYTD",
     "VAR _fy = MAX ( dim_date[FiscalYearNum] )\nVAR _last = MAX ( dim_date[Date] )\nRETURN\n\tCALCULATE (\n\t\t[Lines Shipped],\n\t\tREMOVEFILTERS ( dim_date ),\n\t\tdim_date[FiscalYearNum] = _fy,\n\t\tdim_date[Date] <= _last\n\t)",
     "#,0", "Fiscal year to date on the 4-4-5 calendar."),
    ("7 Time Intelligence", "Lines per Direct Hour FYTD",
     "VAR _fy = MAX ( dim_date[FiscalYearNum] )\nVAR _last = MAX ( dim_date[Date] )\nRETURN\n\tCALCULATE (\n\t\t[Lines per Direct Hour],\n\t\tREMOVEFILTERS ( dim_date ),\n\t\tdim_date[FiscalYearNum] = _fy,\n\t\tdim_date[Date] <= _last\n\t)",
     "0.0", "Fiscal-year-to-date productivity."),
]

ROLES = [
    ("DC Manager", "dim_dc", "[ManagerEmail] = USERPRINCIPALNAME ()",
     "Sees only the DC they manage."),
    ("Regional Director", "dim_dc", "[RegionDirectorEmail] = USERPRINCIPALNAME ()",
     "Sees every DC in their region."),
]


def tag(*parts: str) -> str:
    return str(uuid.uuid5(NS, "/".join(parts)))


def quote(name: str) -> str:
    return f"'{name}'" if any(c in name for c in " -%&/()") else name


def indent_expr(expr: str, level: int) -> str:
    return "\n".join(T * level + line for line in expr.split("\n"))


def m_source(table: str, cols: list) -> str:
    types = ", ".join(f'{{"{c}", {mtype}}}' for c, _, mtype, _ in cols)
    return (
        "let\n"
        f'    Source = Csv.Document ( File.Contents ( DataFolder & "{table}.csv" ), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv] ),\n'
        "    Promoted = Table.PromoteHeaders ( Source, [PromoteAllScalars = true] ),\n"
        f"    Typed = Table.TransformColumnTypes ( Promoted, {{{types}}}, \"en-US\" )\n"
        "in\n"
        "    Typed"
    )


def table_tmdl(name: str, spec: dict) -> str:
    out = [f"table {name}", f"{T}lineageTag: {tag(name)}"]
    if spec.get("dataCategory"):
        out.append(f"{T}dataCategory: {spec['dataCategory']}")
    if spec.get("isHidden"):
        out.append(f"{T}isHidden")
    out.append("")
    for col, dtype, _, props in spec["columns"]:
        out.append(f"{T}column {quote(col)}")
        out.append(f"{T*2}dataType: {dtype}")
        if props.get("isKey"):
            out.append(f"{T*2}isKey")
        if props.get("isHidden"):
            out.append(f"{T*2}isHidden")
        if props.get("formatString"):
            out.append(f"{T*2}formatString: {props['formatString']}")
        out.append(f"{T*2}lineageTag: {tag(name, col)}")
        out.append(f"{T*2}summarizeBy: none")
        out.append(f"{T*2}sourceColumn: {col}")
        if props.get("sortByColumn"):
            out.append(f"{T*2}sortByColumn: {props['sortByColumn']}")
        out.append("")
    out.append(f"{T}partition {name} = m")
    out.append(f"{T*2}mode: import")
    out.append(f"{T*2}source =")
    out.append(indent_expr(m_source(name, spec["columns"]), 4))
    out.append("")
    return "\n".join(out)


def measures_tmdl() -> str:
    out = ["table _Measures", f"{T}lineageTag: {tag('_Measures')}", ""]
    for folder, name, dax, fmt, desc in MEASURES:
        out.append(f"{T}/// {desc}")
        if "\n" in dax:
            out.append(f"{T}measure {quote(name)} =")
            out.append(indent_expr(dax, 3))
        else:
            out.append(f"{T}measure {quote(name)} = {dax}")
        if fmt:
            out.append(f"{T*2}formatString: {fmt}")
        out.append(f"{T*2}displayFolder: {folder}")
        out.append(f"{T*2}lineageTag: {tag('_Measures', name)}")
        out.append("")
    # A measure-only table still needs one column and a partition
    out += [
        f"{T}column Placeholder",
        f"{T*2}dataType: int64",
        f"{T*2}isHidden",
        f"{T*2}lineageTag: {tag('_Measures', 'Placeholder')}",
        f"{T*2}summarizeBy: none",
        f"{T*2}sourceColumn: Placeholder",
        "",
        f"{T}partition _Measures = m",
        f"{T*2}mode: import",
        f"{T*2}source =",
        indent_expr('let\n    Source = #table ( type table [Placeholder = Int64.Type], {} )\nin\n    Source', 4),
        "",
    ]
    return "\n".join(out)


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def main() -> None:
    d = SM / "definition"
    write(d / "database.tmdl", "database\n\tcompatibilityLevel: 1567\n")
    write(d / "model.tmdl", "\n".join([
        "model Model",
        f"{T}culture: en-US",
        f"{T}defaultPowerBIDataSourceVersion: powerBI_V3",
        f"{T}discourageImplicitMeasures",
        f"{T}sourceQueryCulture: en-US",
        "",
        *[f"ref table {t}" for t in ["_Measures", *TABLES]],
        "",
    ]))
    write(d / "expressions.tmdl", "\n".join([
        "/// Folder that holds the CSV files. Keep the trailing backslash.",
        'expression DataFolder = "C:\\\\portfolio\\\\warehouse-kpi-semantic-model\\\\data\\\\" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]',
        f"{T}lineageTag: {tag('DataFolder')}",
        "",
    ]))
    rel = []
    for frm, to in RELATIONSHIPS:
        rel += [f"relationship {tag('rel', frm, to)}", f"{T}fromColumn: {frm}", f"{T}toColumn: {to}", ""]
    write(d / "relationships.tmdl", "\n".join(rel))
    for name, spec in TABLES.items():
        write(d / "tables" / f"{name}.tmdl", table_tmdl(name, spec))
    write(d / "tables" / "_Measures.tmdl", measures_tmdl())
    for role, table, expr, desc in ROLES:
        write(d / "roles" / f"{role}.tmdl", "\n".join([
            f"/// {desc}",
            f"role '{role}'",
            f"{T}modelPermission: read",
            "",
            f"{T}tablePermission {table} = {expr}",
            "",
        ]))
    write(SM / "definition.pbism", json.dumps({"version": "4.0", "settings": {}}, indent=2) + "\n")

    write(RPT / "definition.pbir", json.dumps(
        {"version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}}, indent=2) + "\n")
    report = {
        "config": json.dumps({"version": "5.43", "activeSectionIndex": 0}),
        "layoutOptimization": 0,
        "resourcePackages": [],
        "sections": [
            {"config": "{}", "displayName": name, "displayOption": 1, "filters": "[]",
             "height": 720.0, "width": 1280.0, "name": f"Section{i}", "ordinal": i, "visualContainers": []}
            for i, name in enumerate(["Network Scorecard", "DC Detail", "Labor & Overtime"])
        ],
    }
    write(RPT / "report.json", json.dumps(report, indent=2) + "\n")
    write(ROOT / "powerbi" / f"{NAME}.pbip", json.dumps(
        {"version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
         "settings": {"enableAutoRecovery": True}}, indent=2) + "\n")
    write(ROOT / "powerbi" / ".gitignore", "**/.pbi/localSettings.json\n**/.pbi/cache.abf\n")
    print(f"Wrote {len(TABLES) + 1} tables, {len(MEASURES)} measures, "
          f"{len(RELATIONSHIPS)} relationships, {len(ROLES)} roles")


if __name__ == "__main__":
    main()
