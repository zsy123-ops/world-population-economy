"""合并指标、剔除汇总项，并记录缺失值和不可能取值。

不使用均值填补。历史缺失不用后来年份回填。
分析表用长表：一个国家、一个年份一行，方便算增长率和分组。
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from .config import (
    CONTINENTS,
    INCOME_ID_ZH,
    INDICATORS,
    PROCESSED_DIR,
    RAW_DIR,
    REGION_CONTINENT_FALLBACK,
    REGION_ID_ZH,
    YEAR_END,
    YEAR_START,
    ensure_dirs,
)
from .reference import country_table

VALUE_COLUMNS = list(INDICATORS.values())

# 物理上不可能的取值改为缺失，并写入异常日志。可疑但可能真实的值只标记、不删除。
IMPOSSIBLE_RULES = {
    "population": lambda s: s <= 0,
    "gdp_current_usd": lambda s: s < 0,
    "gdp_per_capita": lambda s: s < 0,
    "urban_population_pct": lambda s: (s < 0) | (s > 100),
    "internet_users_pct": lambda s: (s < 0) | (s > 100),
    "life_expectancy": lambda s: (s <= 0) | (s > 120),
}


def _read_one_indicator(code: str, column: str) -> tuple[pd.DataFrame, dict]:
    path = RAW_DIR / f"{code}.csv"
    if not path.exists():
        raise FileNotFoundError(f"缺少原始文件 {path}，请先运行下载。")
    # keep_default_na=False：地区代码和国家代码里的 NA 是真值（汇总项、纳米比亚），不是空值。
    frame = pd.read_csv(path, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    frame["year"] = pd.to_numeric(frame["year"], errors="coerce")
    frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame["country_code"] = frame["country_code"].fillna("").str.strip().str.upper()
    frame["country_iso2"] = frame["country_iso2"].fillna("").str.strip().str.upper()
    frame = frame.dropna(subset=["year"]).copy()
    frame["year"] = frame["year"].astype(int)
    empty_iso3 = int(frame["country_code"].str.len().ne(3).sum())
    frame = frame[frame["country_code"].str.len().eq(3)].copy()
    duplicate_count = int(frame.duplicated(["country_code", "year"]).sum())
    # 同一国家同一年若有多条，保留指标值非空的那条
    frame = frame.sort_values(column, na_position="first").drop_duplicates(["country_code", "year"], keep="last")
    stats = {"indicator": code, "rows_without_iso3": empty_iso3, "duplicate_rows_removed": duplicate_count}
    return frame[["country_code", "country_iso2", "country_name_api", "year", column]], stats


def _read_raw_indicators() -> tuple[pd.DataFrame, list[dict]]:
    pieces = []
    stats = []
    for code, column in INDICATORS.items():
        frame, info = _read_one_indicator(code, column)
        pieces.append(frame)
        stats.append(info)
    merged = pieces[0][["country_code", "year", list(INDICATORS.values())[0]]]
    for frame in pieces[1:]:
        value_col = [col for col in frame.columns if col in VALUE_COLUMNS][0]
        merged = merged.merge(frame[["country_code", "year", value_col]], on=["country_code", "year"], how="outer")
    identity = pd.concat(
        [piece.loc[piece["country_iso2"].ne(""), ["country_code", "country_iso2", "country_name_api"]] for piece in pieces],
        ignore_index=True,
    ).drop_duplicates("country_code", keep="first")
    merged = merged.merge(identity, on="country_code", how="left")
    return merged, stats


def _prepare_metadata() -> pd.DataFrame:
    path = RAW_DIR / "country_metadata.csv"
    meta = pd.read_csv(path, encoding="utf-8-sig", keep_default_na=False)
    meta["longitude"] = pd.to_numeric(meta["longitude"], errors="coerce")
    meta["latitude"] = pd.to_numeric(meta["latitude"], errors="coerce")
    meta["country_iso2"] = meta["country_iso2"].fillna("").astype(str).str.strip().str.upper()
    meta["region_id"] = meta["region_id"].fillna("").astype(str).str.strip().str.upper()
    meta["income_id"] = meta["income_id"].fillna("").astype(str).str.strip().str.upper()
    meta = meta[meta["country_iso2"].str.len() > 0].copy()
    # 汇总项（世界、收入组、地区组）的地区代码是 NA。只按这个字段删，避免误删收入组未分类的经济体。
    meta["is_aggregate"] = meta["region_id"].eq("NA")
    meta["income_group"] = meta["income_id"].map(INCOME_ID_ZH)
    # 接口若直接返回中文收入组，ID 对照失败时保留原文
    meta["income_group"] = meta["income_group"].fillna(meta["income_group_api"])
    meta["wb_region"] = meta["region_id"].map(REGION_ID_ZH).fillna(meta["wb_region_api"])
    meta = meta.drop_duplicates("country_iso2", keep="first")
    return meta


def _attach_continent(panel: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    names = country_table()
    panel = panel.merge(names, on="country_code", how="left")
    missing = panel["continent"].isna()
    panel.loc[missing, "continent"] = panel.loc[missing, "region_id"].map(REGION_CONTINENT_FALLBACK)
    panel["continent_source"] = np.where(
        panel["country_code"].isin(set(names["country_code"])),
        "对照表",
        np.where(panel["continent"].notna(), "按世界银行地区补全", "未分类"),
    )
    # 对照表没覆盖、又不能从地区唯一判断的经济体
    unmapped = (
        panel.loc[panel["continent"].isna(), ["country_code", "country_iso2", "country_name_api", "region_id", "wb_region"]]
        .drop_duplicates()
        .sort_values("country_code")
    )
    panel["continent"] = panel["continent"].fillna("未分类")
    return panel, unmapped


def _screen_impossible(panel: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    logs = []
    cleaned = panel.copy()
    for column, rule in IMPOSSIBLE_RULES.items():
        if column not in cleaned.columns:
            continue
        values = cleaned[column]
        bad = values.notna() & rule(values)
        if bad.any():
            flagged = cleaned.loc[bad, ["country_code", "year", column]].copy()
            flagged["field"] = column
            flagged["value"] = flagged[column]
            flagged["action"] = "改为缺失"
            flagged["reason"] = "不可能取值（负值，或百分比、预期寿命超出物理范围）"
            logs.append(flagged[["country_code", "year", "field", "value", "action", "reason"]])
            cleaned.loc[bad, column] = np.nan
    if logs:
        anomaly = pd.concat(logs, ignore_index=True)
    else:
        anomaly = pd.DataFrame(columns=["country_code", "year", "field", "value", "action", "reason"])
    return cleaned, anomaly


def _missing_table(panel: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for column in VALUE_COLUMNS:
        missing = int(panel[column].isna().sum())
        rows.append(
            {
                "field": column,
                "missing_count": missing,
                "missing_pct": round(missing / len(panel) * 100, 2) if len(panel) else np.nan,
                "non_missing_count": int(panel[column].notna().sum()),
            }
        )
    return pd.DataFrame(rows)


def clean_and_merge() -> dict:
    ensure_dirs()
    raw, read_stats = _read_raw_indicators()
    raw_rows = len(raw)
    with_code = raw.sort_values(["country_code", "year"]).copy()
    duplicated_mask = with_code.duplicated(["country_code", "year"], keep="first")
    duplicate_count = int(duplicated_mask.sum())
    with_code = with_code.loc[~duplicated_mask].copy()

    meta = _prepare_metadata()
    merged = with_code.merge(meta, on="country_iso2", how="left")
    unmatched_meta = merged[merged["region_id"].isna()][
        ["country_code", "country_iso2", "country_name_api"]
    ].drop_duplicates()

    aggregate_mask = merged["is_aggregate"].eq(True)
    # 元数据没匹配上时，不能凭国家名字手工删。只删除元数据明确标成汇总的记录。
    aggregates = merged.loc[aggregate_mask].copy()
    countries = merged.loc[~aggregate_mask].copy()

    countries, unmapped = _attach_continent(countries)
    countries, anomalies = _screen_impossible(countries)

    countries["year"] = countries["year"].astype(int)
    countries = countries[(countries["year"] >= YEAR_START) & (countries["year"] <= YEAR_END)].copy()

    keep_name = countries["name_zh"].where(countries["name_zh"].notna() & countries["name_zh"].ne(""), countries["country_name_api"])
    countries["display_name"] = keep_name.fillna(countries["country_code"])
    countries["country_name"] = countries["country_name_api"].fillna(countries["display_name"])

    ordered = [
        "country_code",
        "country_iso2",
        "country_name",
        "display_name",
        "year",
        *VALUE_COLUMNS,
        "continent",
        "continent_source",
        "income_group",
        "income_id",
        "wb_region",
        "region_id",
        "longitude",
        "latitude",
    ]
    countries = countries[ordered].sort_values(["country_code", "year"]).reset_index(drop=True)

    attribute_cols = [
        "country_iso2",
        "country_name",
        "display_name",
        "continent",
        "continent_source",
        "income_group",
        "income_id",
        "wb_region",
        "region_id",
        "longitude",
        "latitude",
    ]
    attributes = countries.groupby("country_code", as_index=False)[attribute_cols].first()
    grid = pd.MultiIndex.from_product(
        [attributes["country_code"], list(range(YEAR_START, YEAR_END + 1))],
        names=["country_code", "year"],
    ).to_frame(index=False)
    balanced = grid.merge(
        countries[["country_code", "year", *VALUE_COLUMNS]],
        on=["country_code", "year"],
        how="left",
    )
    balanced = balanced.merge(attributes, on="country_code", how="left")
    balanced = balanced[ordered].sort_values(["country_code", "year"]).reset_index(drop=True)

    missing = _missing_table(balanced)
    excluded_aggregates = (
        aggregates.groupby(["country_iso2", "country_code", "country_name_api", "wb_region"], dropna=False)
        .size()
        .reset_index(name="row_count")
        .sort_values("country_name_api")
    )

    country_info = attributes.copy()
    continent_counts = (
        country_info["continent"].value_counts().rename_axis("continent").reset_index(name="country_count")
    )

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    balanced.to_csv(PROCESSED_DIR / "panel_clean.csv", index=False, encoding="utf-8-sig")
    country_info.to_csv(PROCESSED_DIR / "country_info.csv", index=False, encoding="utf-8-sig")
    missing.to_csv(PROCESSED_DIR / "missing_report.csv", index=False, encoding="utf-8-sig")
    anomalies.to_csv(PROCESSED_DIR / "anomaly_log.csv", index=False, encoding="utf-8-sig")
    excluded_aggregates.to_csv(PROCESSED_DIR / "excluded_aggregates.csv", index=False, encoding="utf-8-sig")
    unmapped.to_csv(PROCESSED_DIR / "unmapped_continent.csv", index=False, encoding="utf-8-sig")
    unmatched_meta.to_csv(PROCESSED_DIR / "unmatched_metadata.csv", index=False, encoding="utf-8-sig")

    notes = {
        "raw_rows_after_merge": raw_rows,
        "rows_without_iso3_by_indicator": read_stats,
        "duplicate_country_year_removed": duplicate_count,
        "aggregate_rows_removed": int(len(aggregates)),
        "aggregate_entities_removed": int(excluded_aggregates.shape[0]),
        "countries": int(country_info.shape[0]),
        "panel_rows": int(len(balanced)),
        "year_min": int(balanced["year"].min()),
        "year_max": int(balanced["year"].max()),
        "impossible_values_set_to_missing": int(len(anomalies)),
        "unmapped_continent_countries": int(len(unmapped)),
        "continents_present": sorted(set(country_info["continent"]) & set(CONTINENTS)),
        "format": "分析表按经济体和年份逐行组织；世界银行 API 原始指标文件本身也是逐年记录，保留在 data/raw，没有改写。",
        "missing_policy": "不使用均值或中位数填补，也不用以后年份回填历史缺失。缺哪一年，这一格就空着。",
        "aggregate_policy": "用世界银行国家元数据的 region_id 等于 NA 识别汇总项（世界、收入组、地区组），不靠国家名字手工剔除。",
    }
    (PROCESSED_DIR / "clean_notes.json").write_text(
        json.dumps(notes, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    notes["continent_counts"] = continent_counts
    notes["missing_table"] = missing
    notes["panel"] = balanced
    notes["anomalies"] = anomalies
    notes["excluded_aggregates"] = excluded_aggregates
    notes["unmapped"] = unmapped
    return notes
