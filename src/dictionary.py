"""写出和结果表一致的数据字典。"""

from __future__ import annotations

import pandas as pd

from .config import DATA_DIR, INDICATORS, INDICATOR_ZH, YEAR_END, YEAR_START, ensure_dirs

ROWS = [
    ("country_code", "analysis_panel.csv", "ISO3国家代码", "", "合并和分组用的代码"),
    ("country_iso2", "analysis_panel.csv", "ISO2代码", "", "与世界银行国家元数据连接"),
    ("country_name", "analysis_panel.csv", "接口返回的国家名称", "", "可能是中文或英文，取决于接口语言"),
    ("display_name", "analysis_panel.csv", "图和表使用的名称", "", "优先使用对照表里的中文名"),
    ("year", "analysis_panel.csv", "年份", "年", f"{YEAR_START}—{YEAR_END}"),
    ("population", "analysis_panel.csv", "总人口", "人", INDICATOR_ZH["SP.POP.TOTL"]),
    ("gdp_current_usd", "analysis_panel.csv", "GDP", "现价美元", INDICATOR_ZH["NY.GDP.MKTP.CD"]),
    ("gdp_per_capita", "analysis_panel.csv", "人均GDP", "现价美元", INDICATOR_ZH["NY.GDP.PCAP.CD"]),
    ("urban_population_pct", "analysis_panel.csv", "城镇人口占比", "%", INDICATOR_ZH["SP.URB.TOTL.IN.ZS"]),
    ("life_expectancy", "analysis_panel.csv", "出生时预期寿命", "岁", INDICATOR_ZH["SP.DYN.LE00.IN"]),
    ("internet_users_pct", "analysis_panel.csv", "互联网使用率", "%", INDICATOR_ZH["IT.NET.USER.ZS"]),
    ("continent", "analysis_panel.csv", "大洲", "", "六大洲对照表；跨洲国家的归属见数据来源说明"),
    ("continent_source", "analysis_panel.csv", "大洲归属来源", "", "对照表，或按不会混洲的世界银行地区补全"),
    ("income_group", "analysis_panel.csv", "收入组", "", "由世界银行收入组代码翻译"),
    ("wb_region", "analysis_panel.csv", "世界银行地区", "", "不是六大洲"),
    ("gdp_growth_pct", "analysis_panel.csv", "GDP年度增长率", "%", "只比较相邻年份；上一年缺失或为0则为空"),
    ("population_growth_pct", "analysis_panel.csv", "人口年度增长率", "%", "规则同GDP年度增长率"),
    ("gdp_share_in_continent_pct", "analysis_panel.csv", "GDP占所在大洲比例", "%", "分母是同年、同一大洲有数据经济体之和"),
    ("population_share_in_continent_pct", "analysis_panel.csv", "人口占所在大洲比例", "%", "分母规则同上"),
    ("gdp_cumulative_pct", "country_summary.csv", "研究期GDP累计增长率", "%", "期末除以期初再减1，不填补中间年份"),
    ("gdp_cagr_pct", "country_summary.csv", "GDP年均复合增长率", "%", "补充指标，按起止年份的日历跨度计算"),
    ("population_cumulative_pct", "country_summary.csv", "研究期人口累计增长率", "%", "规则同GDP累计增长率"),
    ("gdp_per_capita_cumulative_pct", "country_summary.csv", "研究期人均GDP累计增长率", "%", "规则同GDP累计增长率"),
    ("gdp_rank", "country_summary.csv", "GDP排名", "", "有数据经济体中的名次，1为最高，并列用min"),
    ("gdp_per_capita_rank", "country_summary.csv", "人均GDP排名", "", "规则同GDP排名"),
    ("population_rank", "country_summary.csv", "人口排名", "", "规则同GDP排名"),
    ("as_of_year", "latest_snapshot.csv", "该国进入截面的年份", "年", "单一最新年，或2020—2024中最近有值的一年"),
]


def write_dictionary() -> None:
    ensure_dirs()
    frame = pd.DataFrame(ROWS, columns=["field", "file", "chinese_name", "unit", "notes"])
    frame.to_csv(DATA_DIR / "数据字典.csv", index=False, encoding="utf-8-sig")
    lines = [
        "# 数据字典",
        "",
        f"研究年份：{YEAR_START}—{YEAR_END}。指标代码：",
        "",
    ]
    for code, column in INDICATORS.items():
        lines.append(f"- `{code}` → `{column}`：{INDICATOR_ZH[code]}")
    lines.extend(["", "| 字段 | 文件 | 中文名 | 单位 | 说明 |", "| --- | --- | --- | --- | --- |"])
    for row in ROWS:
        lines.append("| " + " | ".join(row) + " |")
    lines.extend(
        [
            "",
            "原始文件在 `data/raw/`，下载后不覆盖。清洗后的长表是 `data/processed/panel_clean.csv`，",
            "加完派生指标后是 `data/processed/analysis_panel.csv`。",
            "",
        ]
    )
    (DATA_DIR / "数据字典.md").write_text("\n".join(lines), encoding="utf-8")
