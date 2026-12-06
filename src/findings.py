"""根据结果表写结论。数字都从数据计算，不另填。相关关系不写成因果关系。"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from .config import CONTINENTS, PROCESSED_DIR, YEAR_END, YEAR_START

INCOME_ORDER = ["高收入", "中高收入", "中低收入", "低收入"]


def _fmt_pct(value: float, digits: int = 1) -> str:
    if value is None or pd.isna(value):
        return "缺失"
    return f"{value:.{digits}f}%"


def _fmt_people(value: float) -> str:
    if pd.isna(value):
        return "缺失"
    if abs(value) >= 1e8:
        return f"{value / 1e8:.2f}亿人"
    return f"{value / 1e4:.0f}万人"


def _fmt_usd(value: float) -> str:
    if pd.isna(value):
        return "缺失"
    sign = "-" if value < 0 else ""
    magnitude = abs(value)
    if magnitude >= 1e12:
        return f"{sign}{magnitude / 1e12:.2f}万亿美元"
    if magnitude >= 1e8:
        return f"{sign}{magnitude / 1e8:.1f}亿美元"
    return f"{sign}{magnitude:,.0f}美元"


def _names(frame: pd.DataFrame, limit: int = 8) -> str:
    names = frame["display_name"].head(limit).tolist()
    if not names:
        return ""
    return "、".join(names)


def _choose_end_year(panel: pd.DataFrame, column: str) -> int:
    counts = panel.dropna(subset=[column]).groupby("year")["country_code"].nunique()
    if counts.empty:
        return YEAR_END
    peak = int(counts.max())
    eligible = counts[(counts.index >= 2018) & (counts >= peak * 0.75)]
    if eligible.empty:
        return int(counts.idxmax())
    return int(eligible.index.max())


def _pair(panel: pd.DataFrame, column: str, start: int, end: int) -> pd.DataFrame:
    left = panel.loc[panel["year"].eq(start), ["country_code", column]].dropna()
    right = panel.loc[panel["year"].eq(end), ["country_code", column]].dropna()
    return left.merge(right, on="country_code", suffixes=("_start", "_end"))


def _spearman(frame: pd.DataFrame, left: str, right: str) -> tuple[float, int]:
    subset = frame[[left, right]].dropna()
    if len(subset) < 10 or subset[left].nunique() < 2 or subset[right].nunique() < 2:
        return np.nan, int(len(subset))
    return float(subset[left].corr(subset[right], method="spearman")), int(len(subset))


def build_findings(panel: pd.DataFrame, summary: pd.DataFrame, snapshot: pd.DataFrame, snapshot_info: dict) -> list[dict]:
    findings: list[dict] = []
    end_year = _choose_end_year(panel, "gdp_current_usd")

    population = _pair(panel, "population", YEAR_START, end_year)
    gdp = _pair(panel, "gdp_current_usd", YEAR_START, end_year)
    if len(population) >= 30 and population["population_start"].sum() > 0:
        pop_change = (population["population_end"].sum() / population["population_start"].sum() - 1) * 100
        pop_text = (
            f"在{YEAR_START}年和{end_year}年都有人口数的{len(population)}个经济体中，人口合计从"
            f"{_fmt_people(population['population_start'].sum())}变为{_fmt_people(population['population_end'].sum())}，"
            f"累计变化{_fmt_pct(pop_change)}。"
        )
    else:
        pop_text = "人口合计无法在同一批国家上比较。"
    gdp = gdp[gdp["gdp_current_usd_start"] > 0]
    if len(gdp) >= 30 and gdp["gdp_current_usd_start"].sum() > 0:
        gdp_change = (gdp["gdp_current_usd_end"].sum() / gdp["gdp_current_usd_start"].sum() - 1) * 100
        gdp_text = (
            f"在两年都有GDP的{len(gdp)}个经济体中，现价美元GDP合计从"
            f"{_fmt_usd(gdp['gdp_current_usd_start'].sum())}变为{_fmt_usd(gdp['gdp_current_usd_end'].sum())}，"
            f"累计变化{_fmt_pct(gdp_change)}。这是各国相加，不是世界银行的世界汇总数，也没有剔除价格和汇率。"
        )
    else:
        gdp_text = "GDP合计无法在同一批国家上比较。"
    findings.append({"kind": "趋势", "text": pop_text + gdp_text})

    section = panel[
        panel["year"].eq(end_year) & panel["continent"].isin(CONTINENTS)
    ].dropna(subset=["population", "gdp_current_usd"])
    if not section.empty and section["population"].sum() > 0 and section["gdp_current_usd"].sum() > 0:
        grouped = section.groupby("continent")[["population", "gdp_current_usd"]].sum()
        grouped["pop_share"] = grouped["population"] / grouped["population"].sum() * 100
        grouped["gdp_share"] = grouped["gdp_current_usd"] / grouped["gdp_current_usd"].sum() * 100
        grouped["gap"] = grouped["gdp_share"] - grouped["pop_share"]
        higher = grouped["gap"].idxmax()
        lower = grouped["gap"].idxmin()
        findings.append(
            {
                "kind": "趋势",
                "text": (
                    f"{end_year}年，{higher}的GDP占有数据经济体的{grouped.loc[higher, 'gdp_share']:.1f}%，"
                    f"人口占{grouped.loc[higher, 'pop_share']:.1f}%。"
                    f"{lower}的GDP占{grouped.loc[lower, 'gdp_share']:.1f}%，人口占{grouped.loc[lower, 'pop_share']:.1f}%。"
                    "经济份额和人口份额不一致，表示人均产出不同，不能据此说某个大洲“导致”了另一大洲的发展。"
                ),
            }
        )

    income = snapshot[snapshot["income_group"].isin(INCOME_ORDER)].dropna(subset=["gdp_per_capita"])
    if not income.empty:
        medians = income.groupby("income_group")["gdp_per_capita"].median().reindex(INCOME_ORDER).dropna()
        pieces = [f"{name}{_fmt_usd(value)}" for name, value in medians.items()]
        ratio_text = ""
        if "高收入" in medians.index and "低收入" in medians.index and medians["低收入"] > 0:
            ratio_text = f"高收入组中位数约是低收入组的{medians['高收入'] / medians['低收入']:.1f}倍。"
        findings.append(
            {
                "kind": "趋势",
                "text": (
                    "最近可用年份，各组人均GDP的国家中位数为"
                    + "，".join(pieces)
                    + "。"
                    + ratio_text
                    + "这是国家中位数，不是按人口加权，也不能说明收入分组本身造成了差距。"
                ),
            }
        )

    rho_size, n_size = _spearman(snapshot, "population", "gdp_current_usd")
    rho_urban, n_urban = _spearman(snapshot, "gdp_per_capita", "urban_population_pct")
    findings.append(
        {
            "kind": "关系",
            "text": (
                f"最近截面上，人口与GDP总量的等级相关为{_fmt_num(rho_size)}（n={n_size}），"
                f"人均GDP与城镇化率的等级相关为{_fmt_num(rho_urban)}（n={n_urban}）。"
                "等级相关只表示排序是否一起变化。不能写成人口增长导致GDP增长，也不能写成城市化带来了人均收入。"
            ),
        }
    )
    rho_life, n_life = _spearman(snapshot, "gdp_per_capita", "life_expectancy")
    rho_net, n_net = _spearman(snapshot, "gdp_per_capita", "internet_users_pct")
    findings.append(
        {
            "kind": "关系",
            "text": (
                f"人均GDP与预期寿命的等级相关为{_fmt_num(rho_life)}（n={n_life}），"
                f"与互联网使用率的等级相关为{_fmt_num(rho_net)}（n={n_net}）。"
                "健康和上网率与收入水平大体同向，但还受公共支出、年龄结构、基础设施和统计口径影响。"
            ),
        }
    )

    work = summary.dropna(subset=["gdp_cumulative_pct", "gdp_per_capita_latest", "gdp_cagr_pct", "gdp_span_years"]).copy()
    work = work[work["continent"].isin(CONTINENTS) & work["gdp_span_years"].ge(15)]
    sane = work[work["gdp_cagr_pct"].abs().le(25)]
    base = sane if len(sane) >= 40 else work
    if len(base) >= 20:
        high_growth = base["gdp_cumulative_pct"] >= base["gdp_cumulative_pct"].quantile(0.75)
        low_level = base["gdp_per_capita_latest"] <= base["gdp_per_capita_latest"].median()
        picked = base.loc[high_growth & low_level].sort_values("gdp_cumulative_pct", ascending=False)
        if picked.empty:
            text = "按“累计增速前四分之一、最近人均GDP不高于中位数”筛选后，没有同时满足的经济体。"
        else:
            text = (
                f"现价美元GDP累计增速处在前四分之一、但最近人均GDP仍不高于中位数的经济体包括{_names(picked)}。"
                "经济总量变大，不等于人均水平已经高。这里用的是现价美元，含价格和汇率变化。"
            )
        findings.append({"kind": "异常", "text": text})
    extreme = work[work["gdp_cagr_pct"].abs().gt(25)].sort_values("gdp_cagr_pct", ascending=False)
    if not extreme.empty:
        findings.append(
            {
                "kind": "异常",
                "text": (
                    f"{_names(extreme, 5)}的现价美元GDP年均复合变化绝对值超过25%。"
                    "这类数字往往夹杂币值、价格或统计修订，不能直接当成真实产出的增长速度。"
                ),
            }
        )

    mismatch = work.dropna(subset=["population_cumulative_pct", "gdp_per_capita_cumulative_pct", "population_span_years"])
    mismatch = mismatch[mismatch["population_span_years"].ge(15)]
    if len(mismatch) >= 20:
        flagged = mismatch[
            mismatch["population_cumulative_pct"].ge(mismatch["population_cumulative_pct"].quantile(0.75))
            & mismatch["gdp_per_capita_cumulative_pct"].le(mismatch["gdp_per_capita_cumulative_pct"].quantile(0.25))
        ].sort_values("population_cumulative_pct", ascending=False)
        if not flagged.empty:
            findings.append(
                {
                    "kind": "异常",
                    "text": (
                        f"人口累计增幅处在前四分之一、同时人均GDP累计增幅处在后四分之一的经济体包括{_names(flagged)}。"
                        "人口增长和人均经济水平的变化可以不同步。"
                    ),
                }
            )

    country_count = int(panel["country_code"].nunique())
    covered = int(panel.loc[panel["year"].eq(YEAR_END) & panel["gdp_per_capita"].notna(), "country_code"].nunique())
    coverage = covered / country_count * 100 if country_count else np.nan
    findings.append(
        {
            "kind": "局限",
            "text": (
                f"{YEAR_END}年有人均GDP记录的经济体为{covered}个，占分析样本{country_count}个的{_fmt_pct(coverage)}。"
                f"截面规则：{snapshot_info.get('rule', '见 snapshot_rule.json')}。"
                "缺失值没有用均值填补，也没有用后来的年份回填。GDP是现价美元，不是不变价，也不是购买力平价。"
                "删除汇总项之后，各国相加不等于世界银行公布的世界合计。"
            ),
        }
    )
    findings.append(
        {
            "kind": "展望",
            "text": "后续可以把2008年和2020年前后分开，改用不变价或购买力平价GDP，并继续把相关关系和因果关系分开写。",
        }
    )

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    (PROCESSED_DIR / "findings.json").write_text(json.dumps(findings, ensure_ascii=False, indent=2), encoding="utf-8")
    return findings


def _fmt_num(value: float) -> str:
    if value is None or pd.isna(value):
        return "无法计算"
    return f"{value:.2f}"
