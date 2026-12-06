"""增长率、地区占比、累计变化和排名。

年度增长率只比较相邻年份。上一年缺失或为 0 时，当年增长率记为缺失，
不把跨两年的变化当成年度增长率，也不做填补。
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from .config import PROCESSED_DIR, YEAR_END, ensure_dirs

LATEST_YEAR_MIN = 2020


def add_annual_growth(panel: pd.DataFrame, value_col: str, out_col: str) -> pd.DataFrame:
    """按国家计算相邻年份增长率（%）。分母为 0 或上一年缺失时结果为缺失。"""
    frame = panel.sort_values(["country_code", "year"]).copy()
    previous = frame.groupby("country_code")[value_col].shift(1)
    previous_year = frame.groupby("country_code")["year"].shift(1)
    growth = (frame[value_col] - previous) / previous * 100
    not_adjacent = previous_year.notna() & ((frame["year"] - previous_year) != 1)
    invalid = previous.isna() | frame[value_col].isna() | previous.eq(0) | not_adjacent
    frame[out_col] = growth.mask(invalid)
    frame[out_col] = frame[out_col].where(np.isfinite(frame[out_col]))
    return frame


def add_share(panel: pd.DataFrame, value_col: str, out_col: str) -> pd.DataFrame:
    """各国数值占同一大洲、同一年有数据经济体合计的百分比。"""
    frame = panel.copy()
    usable = frame["continent"].ne("未分类")
    totals = (
        frame.loc[usable]
        .groupby(["continent", "year"])[value_col]
        .sum(min_count=1)
        .rename("_total")
        .reset_index()
    )
    frame = frame.merge(totals, on=["continent", "year"], how="left")
    invalid = (~usable) | frame["_total"].isna() | frame["_total"].eq(0) | frame[value_col].isna()
    frame[out_col] = (frame[value_col] / frame["_total"] * 100).mask(invalid)
    frame[out_col] = frame[out_col].where(np.isfinite(frame[out_col]))
    return frame.drop(columns=["_total"])


def endpoint_change(group: pd.DataFrame, value_col: str, prefix: str) -> dict:
    """研究期内第一个和最后一个非缺失观测之间的累计变化。不填补中间年份。"""
    observed = group.dropna(subset=[value_col]).sort_values("year")
    empty = {
        f"{prefix}_start_year": np.nan,
        f"{prefix}_end_year": np.nan,
        f"{prefix}_start_value": np.nan,
        f"{prefix}_end_value": np.nan,
        f"{prefix}_span_years": np.nan,
        f"{prefix}_cumulative_pct": np.nan,
        f"{prefix}_cagr_pct": np.nan,
    }
    if len(observed) < 2:
        return empty
    start = observed.iloc[0]
    end = observed.iloc[-1]
    span = int(end["year"] - start["year"])
    result = {
        f"{prefix}_start_year": int(start["year"]),
        f"{prefix}_end_year": int(end["year"]),
        f"{prefix}_start_value": float(start[value_col]),
        f"{prefix}_end_value": float(end[value_col]),
        f"{prefix}_span_years": span,
        f"{prefix}_cumulative_pct": np.nan,
        f"{prefix}_cagr_pct": np.nan,
    }
    if span <= 0 or start[value_col] <= 0 or end[value_col] < 0:
        return result
    ratio = float(end[value_col] / start[value_col])
    result[f"{prefix}_cumulative_pct"] = (ratio - 1) * 100
    result[f"{prefix}_cagr_pct"] = (ratio ** (1 / span) - 1) * 100
    return result


def latest_snapshot(panel: pd.DataFrame, value_col: str = "gdp_per_capita") -> tuple[pd.DataFrame, dict]:
    """优先使用单一最新年；若覆盖不足，则每个国家取 2020—2024 中最近有值的一年。"""
    year_counts = (
        panel.dropna(subset=[value_col])
        .groupby("year")["country_code"]
        .nunique()
        .sort_index()
    )
    info = {"rule": "", "as_of_year": None, "coverage_by_year": {int(k): int(v) for k, v in year_counts.items()}}
    if YEAR_END in year_counts.index and int(year_counts.loc[YEAR_END]) >= 150:
        snapshot = panel[(panel["year"] == YEAR_END) & panel[value_col].notna()].copy()
        snapshot = snapshot.rename(columns={"year": "as_of_year"})
        info["rule"] = f"使用 {YEAR_END} 年截面，该年{value_col}有值的经济体不少于 150 个"
        info["as_of_year"] = YEAR_END
        return snapshot, info

    window = panel[panel["year"].between(LATEST_YEAR_MIN, YEAR_END)].dropna(subset=[value_col])
    if window.empty:
        info["rule"] = "2020—2024 年没有可用观测"
        return panel.iloc[0:0].rename(columns={"year": "as_of_year"}), info
    latest_index = window.groupby("country_code")["year"].idxmax()
    snapshot = window.loc[latest_index].copy().rename(columns={"year": "as_of_year"})
    info["rule"] = (
        f"{YEAR_END} 年覆盖不足 150 个经济体，排名和分布图改用 {LATEST_YEAR_MIN}—{YEAR_END} 年"
        "每个国家最近一个有值年份，表中保留 as_of_year"
    )
    return snapshot, info


def _country_summary(panel: pd.DataFrame, snapshot: pd.DataFrame) -> pd.DataFrame:
    rows = []
    snapshot_by_code = snapshot.set_index("country_code")
    for code, group in panel.groupby("country_code"):
        first = group.iloc[0]
        row = {
            "country_code": code,
            "display_name": first["display_name"],
            "continent": first["continent"],
            "income_group": first["income_group"],
            "wb_region": first["wb_region"],
        }
        row.update(endpoint_change(group, "gdp_current_usd", "gdp"))
        row.update(endpoint_change(group, "population", "population"))
        row.update(endpoint_change(group, "gdp_per_capita", "gdp_per_capita"))
        if code in snapshot_by_code.index:
            current = snapshot_by_code.loc[code]
            if isinstance(current, pd.DataFrame):
                current = current.iloc[0]
            row["as_of_year"] = int(current["as_of_year"])
            for column in [
                "population",
                "gdp_current_usd",
                "gdp_per_capita",
                "urban_population_pct",
                "life_expectancy",
                "internet_users_pct",
            ]:
                row[f"{column}_latest"] = current[column]
        rows.append(row)
    summary = pd.DataFrame(rows)
    for column, rank_name in [
        ("gdp_current_usd_latest", "gdp_rank"),
        ("gdp_per_capita_latest", "gdp_per_capita_rank"),
        ("population_latest", "population_rank"),
    ]:
        if column in summary.columns:
            summary[rank_name] = summary[column].rank(ascending=False, method="min")
    return summary.sort_values("gdp_rank", na_position="last").reset_index(drop=True)


def build_indicators(panel: pd.DataFrame) -> dict:
    ensure_dirs()
    enriched = add_annual_growth(panel, "gdp_current_usd", "gdp_growth_pct")
    enriched = add_annual_growth(enriched, "population", "population_growth_pct")
    enriched = add_share(enriched, "gdp_current_usd", "gdp_share_in_continent_pct")
    enriched = add_share(enriched, "population", "population_share_in_continent_pct")

    # 现价美元年度变化超过 100% 多半夹杂汇率或统计口径，保留原值并单独计数
    extreme = enriched["gdp_growth_pct"].abs() > 100
    extreme_counts = (
        enriched.loc[extreme]
        .groupby("country_code")
        .size()
        .rename("gdp_growth_extreme_years")
        .reset_index()
    )

    snapshot, snapshot_info = latest_snapshot(enriched, "gdp_per_capita")
    summary = _country_summary(enriched, snapshot)
    summary = summary.merge(extreme_counts, on="country_code", how="left")
    summary["gdp_growth_extreme_years"] = summary["gdp_growth_extreme_years"].fillna(0).astype(int)

    enriched.to_csv(PROCESSED_DIR / "analysis_panel.csv", index=False, encoding="utf-8-sig")
    summary.to_csv(PROCESSED_DIR / "country_summary.csv", index=False, encoding="utf-8-sig")
    snapshot.to_csv(PROCESSED_DIR / "latest_snapshot.csv", index=False, encoding="utf-8-sig")
    (PROCESSED_DIR / "snapshot_rule.json").write_text(
        json.dumps(snapshot_info, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return {
        "panel": enriched,
        "summary": summary,
        "snapshot": snapshot,
        "snapshot_info": snapshot_info,
    }
