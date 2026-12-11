"""Render the README charts from the synthetic data (same logic as the DAX measures)."""
from __future__ import annotations

from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd

matplotlib.use("Agg")
ROOT = Path(__file__).resolve().parents[1]
DATA, IMG = ROOT / "data", ROOT / "images"
BLUE, ORANGE, INK, INK2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID,
    "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
})


def load() -> pd.DataFrame:
    d = pd.read_csv(DATA / "dim_date.csv")
    o = pd.read_csv(DATA / "fact_outbound.csv").merge(d, on="DateKey")
    lab = (pd.read_csv(DATA / "fact_labor.csv").merge(d, on="DateKey")
           .merge(pd.read_csv(DATA / "dim_function.csv")))
    lab = lab[lab["IsDirect"]].assign(hours=lambda x: x.RegularHours + x.OvertimeHours)
    keys = ["FiscalYearNum", "FiscalPeriod", "FiscalYearPeriodSort", "DCKey"]
    ob = o.groupby(keys)[["LinesShipped", "LinesOrdered", "LinesShippedOnTime"]].sum()
    hrs = lab.groupby(keys)["hours"].sum()
    df = ob.join(hrs).reset_index()
    return df.merge(pd.read_csv(DATA / "dim_dc.csv")[["DCKey", "DCName"]])


def scorecard(df: pd.DataFrame, tgt: pd.DataFrame) -> None:
    fy = df[df.FiscalYearNum == 2026].groupby(["DCKey", "DCName"])[["LinesShipped", "hours"]].sum()
    fy["lph"] = fy.LinesShipped / fy.hours
    fy = fy.reset_index().merge(tgt[tgt.FiscalYearNum == 2026], on="DCKey")
    fy["vs"] = fy.lph / fy.LinesPerHourTarget - 1
    fy = fy.sort_values("vs")
    fig, ax = plt.subplots(figsize=(8, 4.6), dpi=150)
    y = range(len(fy))
    ax.barh(list(y), fy.lph, height=0.55, color=BLUE, label="Lines per direct hour")
    ax.scatter(fy.LinesPerHourTarget, list(y), marker="|", s=420, linewidths=2.5, color=INK, zorder=3, label="Target")
    for i, r in enumerate(fy.itertuples()):
        mark = "▲" if r.vs >= 0 else "▼"
        ax.text(max(r.lph, r.LinesPerHourTarget) + 2, i, f"{r.lph:.0f}  {mark} {r.vs:+.1%} vs target",
                va="center", color=INK, fontsize=9)
    ax.set_yticks(list(y), fy.DCName)
    ax.set_xlim(0, 175)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Lines shipped per direct labor hour, FY26")
    ax.set_title("FY26 productivity vs target: Harbor Point is 12% behind", loc="left", color=INK, fontsize=12)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2, frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(IMG / "fy26_productivity_vs_target.png")


def trend_small_multiples(df: pd.DataFrame, tgt: pd.DataFrame) -> None:
    df = df.copy()
    df["lph"] = df.LinesShipped / df.hours
    df = df.merge(tgt[["DCKey", "FiscalYearNum", "LinesPerHourTarget"]], on=["DCKey", "FiscalYearNum"])
    df = df.sort_values("FiscalYearPeriodSort")
    df["idx"] = (df.FiscalYearNum - 2025) * 12 + df.FiscalPeriod
    fig, axes = plt.subplots(2, 3, figsize=(10, 5.4), dpi=150, sharex=True, sharey=True)
    for ax, (name, g) in zip(axes.flat, df.groupby("DCName")):
        ax.step(g.idx, g.LinesPerHourTarget, where="mid", color=INK2, lw=1.2, ls="--")
        ax.plot(g.idx, g.lph, color=BLUE, lw=2)
        ax.set_title(name, loc="left", fontsize=10, color=INK)
        ax.set_xticks([1, 7, 13, 19, 24], ["FY25 P1", "P7", "FY26 P1", "P7", "P12"], fontsize=8)
    axes[0, 0].set_ylabel("Lines / direct hr")
    axes[1, 0].set_ylabel("Lines / direct hr")
    fig.suptitle("Lines per direct hour by fiscal period (solid) vs target (dashed)", x=0.01, ha="left",
                 color=INK, fontsize=12)
    fig.tight_layout()
    fig.savefig(IMG / "lph_trend_by_dc.png")


def service(df: pd.DataFrame) -> None:
    net = df.groupby(["FiscalYearPeriodSort", "FiscalYearNum", "FiscalPeriod"])[
        ["LinesShipped", "LinesOrdered", "LinesShippedOnTime"]].sum().reset_index()
    net["idx"] = (net.FiscalYearNum - 2025) * 12 + net.FiscalPeriod
    net["fill"] = net.LinesShipped / net.LinesOrdered
    net["ontime"] = net.LinesShippedOnTime / net.LinesShipped
    fig, ax = plt.subplots(figsize=(8, 3.8), dpi=150)
    ax.plot(net.idx, net.fill * 100, color=BLUE, lw=2, marker="o", ms=4)
    ax.plot(net.idx, net.ontime * 100, color=ORANGE, lw=2, marker="o", ms=4)
    last = net.iloc[-1]
    ax.text(last.idx + 0.4, last.fill * 100, "Fill rate", va="center", color=INK, fontsize=9)
    ax.text(last.idx + 0.4, last.ontime * 100, "On-time ship", va="center", color=INK, fontsize=9)
    ax.axvspan(9.5, 12.5, color=GRID, alpha=0.6, lw=0)
    ax.axvspan(21.5, 24.5, color=GRID, alpha=0.6, lw=0)
    for x in (11, 23):
        ax.text(x, 0.03, "spring peak", ha="center", color=INK2, fontsize=8, transform=ax.get_xaxis_transform())
    ax.set_xticks([1, 7, 13, 19, 24], ["FY25 P1", "P7", "FY26 P1", "P7", "P12"])
    ax.set_xlim(0.5, 27)
    ax.set_ylabel("% of lines")
    ax.set_title("Network service dips every spring peak", loc="left", color=INK, fontsize=12)
    fig.tight_layout()
    fig.savefig(IMG / "network_service_trend.png")


if __name__ == "__main__":
    IMG.mkdir(exist_ok=True)
    data = load()
    targets = pd.read_csv(DATA / "kpi_target.csv")
    scorecard(data, targets)
    trend_small_multiples(data, targets)
    service(data)
    print("charts written to", IMG)
