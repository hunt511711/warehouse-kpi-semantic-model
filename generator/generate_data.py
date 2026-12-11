"""Generate a fully synthetic dataset for a six-DC wholesale distribution network.

Every name, number and pattern here is invented. The generator is seeded, so
running it again produces byte-identical CSV files.

Usage:
    python generator/generate_data.py            # writes to ./data
    python generator/generate_data.py --out path # writes elsewhere
"""
from __future__ import annotations

import argparse
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 20240630
FY_STARTS = {25: date(2024, 6, 30), 26: date(2025, 6, 29)}  # Sundays; 52-week years
WEEKS_PER_PERIOD = [4, 4, 5] * 4  # 4-4-5 retail calendar

DCS = [
    # key, code, name, region, sq ft, size factor, base lines/hr, yearly productivity drift
    (1, "DC01", "Riverton",     "Central",   820_000, 1.35, 118.0,  0.04),
    (2, "DC02", "Maple Falls",  "East",      610_000, 1.00, 104.0,  0.06),
    (3, "DC03", "Copper Ridge", "West",      540_000, 0.85,  96.0,  0.02),
    (4, "DC04", "Harbor Point", "East",      700_000, 1.15, 110.0, -0.05),  # slipping
    (5, "DC05", "Prairie Glen", "Central",   450_000, 0.70,  88.0,  0.09),  # new, learning curve
    (6, "DC06", "Sunmesa",      "Southwest", 500_000, 0.80,  99.0,  0.01),
]

DEPARTMENTS = [
    # key, name, handling class, share of lines, units per line, cube per unit (cu ft), unit cost
    (1,  "Hardware",            "Each", 0.17,  4.0, 0.05,  3.10),
    (2,  "Fasteners",           "Each", 0.10,  6.0, 0.02,  1.20),
    (3,  "Plumbing",            "Each", 0.11,  3.0, 0.12,  6.80),
    (4,  "Electrical",          "Each", 0.11,  3.5, 0.08,  5.40),
    (5,  "Paint & Sundries",    "Case", 0.09,  5.0, 0.15,  8.90),
    (6,  "Hand & Power Tools",  "Each", 0.07,  1.8, 0.20, 24.50),
    (7,  "Lawn & Garden",       "Case", 0.09,  4.5, 0.45,  9.70),
    (8,  "Outdoor Living",      "Bulk", 0.03,  1.2, 3.20, 61.00),
    (9,  "Housewares",          "Each", 0.08,  3.2, 0.18,  7.30),
    (10, "Seasonal",            "Case", 0.05,  6.0, 0.35,  6.10),
    (11, "Building Materials",  "Bulk", 0.05,  2.5, 1.60, 14.20),
    (12, "Janitorial",          "Case", 0.05,  4.0, 0.30,  5.60),
]

FUNCTIONS = [  # key, name, is direct, share of direct hours
    (1, "Receiving", True, 0.22),
    (2, "Picking",   True, 0.55),
    (3, "Shipping",  True, 0.23),
    (4, "Indirect",  False, None),
]

HOURLY_RATE = {1: 23.5, 2: 21.0, 3: 22.5, 4: 25.0, 5: 20.0, 6: 21.5}  # by DC


def fiscal_attributes(d: date) -> dict:
    """Return fiscal year/quarter/period/week for a date on a 4-4-5 calendar."""
    fy = max(k for k, start in FY_STARTS.items() if d >= start)
    day_of_year = (d - FY_STARTS[fy]).days
    week = day_of_year // 7 + 1
    cumulative, period = 0, 0
    for i, w in enumerate(WEEKS_PER_PERIOD, start=1):
        cumulative += w
        if week <= cumulative:
            period = i
            break
    return {
        "FiscalYearNum": 2000 + fy,
        "FiscalYear": f"FY{fy}",
        "FiscalQuarter": f"Q{(period - 1) // 3 + 1}",
        "FiscalPeriod": period,
        "FiscalPeriodLabel": f"P{period:02d}",
        "FiscalWeek": week,
    }


def build_dim_date() -> pd.DataFrame:
    start, end = FY_STARTS[25], FY_STARTS[26] + timedelta(days=52 * 7 - 1)
    rows = []
    d = start
    while d <= end:
        f = fiscal_attributes(d)
        py = d - timedelta(days=364)  # same fiscal week and weekday last year
        rows.append({
            "DateKey": int(d.strftime("%Y%m%d")),
            "Date": d.isoformat(),
            "Year": d.year,
            "MonthNum": d.month,
            "MonthName": d.strftime("%b"),
            "DayOfWeek": d.strftime("%a"),
            "DayOfWeekNum": (d.weekday() + 1) % 7 + 1,  # Sun=1 .. Sat=7
            "IsWorkday": d.weekday() < 5,
            **f,
            "FiscalYearPeriod": f"{f['FiscalYear']}-{f['FiscalPeriodLabel']}",
            "FiscalYearPeriodSort": f["FiscalYearNum"] * 100 + f["FiscalPeriod"],
            "DateKeyPY": int(py.strftime("%Y%m%d")),
        })
        d += timedelta(days=1)
    return pd.DataFrame(rows)


def seasonality(d: date) -> float:
    """Hardware-style demand curve: spring peak, holiday bump, January trough."""
    doy = d.timetuple().tm_yday
    spring = 0.28 * np.exp(-((doy - 120) / 38) ** 2)
    fall = 0.08 * np.exp(-((doy - 290) / 30) ** 2)
    holiday = 0.06 * np.exp(-((doy - 335) / 15) ** 2)
    trough = -0.12 * np.exp(-((doy - 15) / 20) ** 2)
    return 1.0 + spring + fall + holiday + trough


def main(out: Path) -> None:
    rng = np.random.default_rng(SEED)
    out.mkdir(parents=True, exist_ok=True)

    dim_date = build_dim_date()
    dim_dc = pd.DataFrame([
        {"DCKey": k, "DCCode": c, "DCName": f"{c} {n}", "Region": r, "SquareFeet": sf,
         "ManagerEmail": f"{c.lower()}.manager@example.com",
         "RegionDirectorEmail": f"{r.lower()}.director@example.com"}
        for k, c, n, r, sf, *_ in DCS
    ])
    dim_department = pd.DataFrame([
        {"DeptKey": k, "Department": n, "HandlingClass": h} for k, n, h, *_ in DEPARTMENTS
    ])
    dim_function = pd.DataFrame([
        {"FunctionKey": k, "Function": n, "IsDirect": direct} for k, n, direct, _ in FUNCTIONS
    ])

    outbound, inbound, labor = [], [], []
    workdays = dim_date[dim_date["IsWorkday"]]
    fy_start = FY_STARTS[25]
    for _, drow in workdays.iterrows():
        d = date.fromisoformat(drow["Date"])
        years_in = (d - fy_start).days / 364
        season = seasonality(d)
        weekday_factor = [1.12, 1.04, 1.00, 0.97, 0.87][d.weekday()]
        for key, code, name, region, sf, size, base_lph, drift in DCS:
            # Volume: base lines/day scaled by DC size, season, weekday, growth, noise
            growth = 1 + 0.035 * years_in
            lines_ordered_total = 21_000 * size * season * weekday_factor * growth
            lines_ordered_total *= rng.lognormal(0, 0.06)
            # Service: fill rate dips when volume peaks; DC04 drifts down
            stress = max(season - 1.0, 0)
            fill_rate = 0.975 - 0.05 * stress - (0.012 * years_in if key == 4 else 0)
            on_time = 0.965 - 0.09 * stress - (0.02 * years_in if key == 4 else 0)
            on_time += 0.02 * years_in if key == 5 else 0
            dc_lines_shipped = 0
            dc_cogs = 0.0
            for dk, dname, hclass, share, upl, cube, cost in DEPARTMENTS:
                lo = lines_ordered_total * share * rng.lognormal(0, 0.05)
                lo_i = int(round(lo))
                ls = int(round(lo * min(0.999, fill_rate + rng.normal(0, 0.006))))
                ot = int(round(ls * min(0.999, on_time + rng.normal(0, 0.01))))
                units = int(round(ls * upl * rng.lognormal(0, 0.04)))
                orders = max(1, int(round(ls / rng.uniform(16, 24))))
                ext_cost = round(units * cost * rng.lognormal(0, 0.02), 2)
                outbound.append({
                    "DateKey": drow["DateKey"], "DCKey": key, "DeptKey": dk,
                    "Orders": orders, "LinesOrdered": lo_i, "LinesShipped": ls,
                    "LinesShippedOnTime": ot, "UnitsShipped": units,
                    "CubeShipped": round(units * cube, 1), "ExtCost": ext_cost,
                })
                dc_lines_shipped += ls
                dc_cogs += ext_cost

            # Inbound: receipts track outbound with a lag-free approximation
            lines_received = int(round(dc_lines_shipped * 0.21 * rng.lognormal(0, 0.10)))
            pos = max(1, int(round(lines_received / rng.uniform(28, 40))))
            d2s = 18 + 14 * stress + (6 * years_in if key == 4 else 0) + rng.normal(0, 2.5)
            inbound.append({
                "DateKey": drow["DateKey"], "DCKey": key, "POsReceived": pos,
                "LinesReceived": lines_received,
                "UnitsReceived": int(lines_received * rng.uniform(9, 13)),
                "DockToStockHours": round(max(6, d2s), 1),
            })

            # Labor: direct hours = lines / productivity; productivity drifts by DC
            lph = base_lph * (1 + drift * years_in) * (1 - 0.06 * stress) * rng.lognormal(0, 0.035)
            direct_hours = dc_lines_shipped / lph
            ot_share = min(0.30, 0.04 + 0.45 * stress + rng.normal(0, 0.015))
            ot_share = max(0.0, ot_share)
            rate = HOURLY_RATE[key]
            for fk, fname, is_direct, fshare in FUNCTIONS:
                hours = direct_hours * fshare if is_direct else direct_hours * 0.16
                hours *= rng.lognormal(0, 0.03)
                ot_h = hours * ot_share if is_direct else hours * ot_share * 0.3
                reg_h = hours - ot_h
                labor.append({
                    "DateKey": drow["DateKey"], "DCKey": key, "FunctionKey": fk,
                    "RegularHours": round(reg_h, 2), "OvertimeHours": round(ot_h, 2),
                    "Headcount": int(np.ceil(hours / 8.2)),
                    "LaborCost": round(reg_h * rate + ot_h * rate * 1.5, 2),
                })

    fact_outbound = pd.DataFrame(outbound)
    fact_inbound = pd.DataFrame(inbound)
    fact_labor = pd.DataFrame(labor)

    # Weekly inventory snapshot (Saturday), sized from trailing shipments
    sat = dim_date[dim_date["DayOfWeek"] == "Sat"]["DateKey"].tolist()
    ob = fact_outbound.merge(dim_date[["DateKey", "FiscalWeek", "FiscalYearNum"]], on="DateKey")
    weekly_cogs = ob.groupby(["FiscalYearNum", "FiscalWeek", "DCKey", "DeptKey"])["ExtCost"].sum()
    target_weeks_supply = {1: 9.0, 2: 10.0, 3: 11.0, 4: 13.5, 5: 12.0, 6: 10.5}
    inventory = []
    for sk in sat:
        row = dim_date.loc[dim_date["DateKey"] == sk].iloc[0]
        for key, *_ in DCS:
            for dk, *_ in DEPARTMENTS:
                wc = weekly_cogs.get((row["FiscalYearNum"], row["FiscalWeek"], key, dk), 0.0)
                wos = target_weeks_supply[key] * rng.lognormal(0, 0.08)
                if dk in (8, 10):  # seasonal departments build ahead of spring
                    wos *= 1.4
                on_hand_cost = round(wc * wos, 2)
                inventory.append({
                    "WeekEndDateKey": sk, "DCKey": key, "DeptKey": dk,
                    "OnHandCost": on_hand_cost,
                    "OnHandUnits": int(on_hand_cost / DEPARTMENTS[dk - 1][6]),
                })
    fact_inventory = pd.DataFrame(inventory)

    # Targets by DC and fiscal year
    targets = []
    for key, code, name, region, sf, size, base_lph, drift in DCS:
        for fyn in (2025, 2026):
            bump = 1.0 if fyn == 2025 else 1.05
            targets.append({
                "DCKey": key, "FiscalYearNum": fyn,
                "LinesPerHourTarget": round(base_lph * bump, 1),
                "FillRateTarget": 0.970, "OnTimeTarget": 0.950,
                "OvertimePctTarget": 0.08, "DockToStockHoursTarget": 24.0,
            })
    kpi_target = pd.DataFrame(targets)

    tables = {
        "dim_date": dim_date, "dim_dc": dim_dc, "dim_department": dim_department,
        "dim_function": dim_function, "kpi_target": kpi_target,
        "fact_outbound": fact_outbound, "fact_inbound": fact_inbound,
        "fact_labor": fact_labor, "fact_inventory": fact_inventory,
    }
    for name, df in tables.items():
        df.to_csv(out / f"{name}.csv", index=False)
        print(f"{name:<16} {len(df):>7,} rows")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[1] / "data")
    main(parser.parse_args().out)
