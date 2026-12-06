"""静态图和 Plotly 交互图。坐标轴注明单位，现价美元不按购买力平价调整。"""

from __future__ import annotations

import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import seaborn as sns
from pathlib import Path

from matplotlib.colors import LogNorm
from matplotlib.lines import Line2D

from .config import (
    COLUMN_ZH,
    CONTINENT_COLORS,
    CONTINENTS,
    FIGURES_DIR,
    FOCUS_CODES,
    SOURCE_NOTE,
    ensure_dirs,
)

HEATMAP_COLUMNS = [
    "population",
    "gdp_current_usd",
    "gdp_per_capita",
    "urban_population_pct",
    "life_expectancy",
    "internet_users_pct",
]


def setup_style() -> str:
    from matplotlib import font_manager

    available = {font.name for font in font_manager.fontManager.ttflist}
    chosen = "DejaVu Sans"
    for candidate in ("Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC"):
        if candidate in available:
            chosen = candidate
            break
    if chosen == "DejaVu Sans":
        print("未找到中文字体，图中的中文可能显示为方框。")
    plt.rcParams["font.sans-serif"] = [chosen, "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    sns.set_theme(
        style="whitegrid",
        rc={"font.sans-serif": [chosen, "DejaVu Sans"], "axes.unicode_minus": False},
    )
    return chosen


def _footer(fig: plt.Figure, note: str) -> None:
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.text(0.01, 0.01, note, ha="left", va="bottom", fontsize=8, color="#555555")


def _save_png(fig: plt.Figure, filename: str) -> str:
    ensure_dirs()
    path = FIGURES_DIR / filename
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return str(path)


def _year_text(snapshot: pd.DataFrame, snapshot_info: dict) -> str:
    if snapshot_info.get("as_of_year"):
        return f"{int(snapshot_info['as_of_year'])}年"
    if snapshot.empty or "as_of_year" not in snapshot.columns:
        return "最近可用年份"
    years = snapshot["as_of_year"].dropna()
    if years.empty:
        return "最近可用年份"
    return f"{int(years.min())}—{int(years.max())}年间各自最近可用年份"


def plot_gdp_index(panel: pd.DataFrame) -> dict:
    fig, ax = plt.subplots(figsize=(10, 5.8))
    plotted = []
    for code in FOCUS_CODES:
        group = panel[panel["country_code"].eq(code)].sort_values("year")
        base_rows = group[group["year"].eq(2000)]
        if base_rows.empty or pd.isna(base_rows["gdp_current_usd"].iloc[0]) or base_rows["gdp_current_usd"].iloc[0] <= 0:
            continue
        base = float(base_rows["gdp_current_usd"].iloc[0])
        series = group.dropna(subset=["gdp_current_usd"]).copy()
        series["index"] = series["gdp_current_usd"] / base * 100
        name = series["display_name"].iloc[0]
        ax.plot(
            series["year"],
            series["index"],
            label=name,
            color=["#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7", "#882255", "#56B4E9"][len(plotted)],
            linewidth=2,
        )
        plotted.append((name, float(series["index"].iloc[-1]), int(series["year"].iloc[-1])))
    ax.axhline(100, color="#888888", linewidth=0.8, linestyle="--")
    ax.set_ylim(bottom=0)
    ax.set_title("重点国家GDP指数（2000年=100）", loc="left", fontsize=14)
    ax.set_xlabel("年份")
    ax.set_ylabel("GDP指数（2000年=100）")
    ax.legend(frameon=False, ncol=2)
    note = f"{SOURCE_NOTE} 纵轴从0起算。样本是各大洲的代表性经济体，不能代表该洲全体。"
    _footer(fig, note)
    path = _save_png(fig, "01_gdp_index.png")
    if plotted:
        leader = max(plotted, key=lambda item: item[1])
        caption = (
            f"到{leader[2]}年，{leader[0]}的GDP指数最高，为2000年的{leader[1]:.0f}。"
            "指数便于比较增速，不表示这些国家的经济总量相同。"
        )
    else:
        caption = "重点国家缺少2000年GDP，本图没有可绘制的折线。"
    return {"id": "trend", "title": "重点国家GDP指数（2000年=100）", "png": path, "caption": caption}


def plot_top10_gdp(snapshot: pd.DataFrame, year_text: str) -> dict:
    top = snapshot.dropna(subset=["gdp_current_usd"]).nlargest(10, "gdp_current_usd")
    top = top.sort_values("gdp_current_usd", ascending=True)
    fig, ax = plt.subplots(figsize=(10, 5.8))
    values = top["gdp_current_usd"] / 1e12
    colors = top["continent"].map(CONTINENT_COLORS).fillna("#4C78A8")
    ax.barh(top["display_name"], values, color=colors)
    for index, value in enumerate(values):
        ax.text(value, index, f" {value:.2f}", va="center", fontsize=8, color="#333333")
    ax.set_xlim(0, float(values.max()) * 1.18 if len(values) else 1)
    ax.set_title(f"GDP总量前10位经济体（{year_text}）", loc="left", fontsize=14)
    ax.set_xlabel("GDP（万亿美元，现价）")
    note = f"{SOURCE_NOTE} 横轴从0起算。颜色表示大洲。"
    _footer(fig, note)
    path = _save_png(fig, "02_top10_gdp.png")
    if top.empty:
        caption = "没有足够的GDP数据，无法排列前10名。"
    else:
        leader = top.iloc[-1]
        tenth = top.iloc[0]
        caption = (
            f"{year_text}{leader['display_name']}的GDP为{leader['gdp_current_usd']/1e12:.2f}万亿美元，"
            f"约是第10名{tenth['display_name']}的{leader['gdp_current_usd']/tenth['gdp_current_usd']:.1f}倍。"
        )
    return {"id": "bar", "title": f"GDP总量前10位（{year_text}）", "png": path, "caption": caption}


def plot_bubble(snapshot: pd.DataFrame, year_text: str) -> dict:
    data = snapshot.dropna(subset=["population", "gdp_per_capita", "gdp_current_usd"]).copy()
    data = data[(data["population"] > 0) & (data["gdp_per_capita"] > 0) & (data["gdp_current_usd"] > 0)]
    data = data[data["continent"].isin(CONTINENTS)]
    fig, ax = plt.subplots(figsize=(10, 6.2))
    if not data.empty:
        size = np.sqrt(data["gdp_current_usd"] / data["gdp_current_usd"].max()) * 700
        ax.scatter(
            data["population"],
            data["gdp_per_capita"],
            s=size,
            c=data["continent"].map(CONTINENT_COLORS),
            alpha=0.75,
            linewidths=0,
        )
        labeled = data[data["country_code"].isin(FOCUS_CODES)]
        for _, row in labeled.iterrows():
            ax.annotate(row["display_name"], (row["population"], row["gdp_per_capita"]), fontsize=8, xytext=(4, 4), textcoords="offset points")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title(f"人口规模、人均GDP与经济总量（{year_text}）", loc="left", fontsize=14)
    ax.set_xlabel("总人口（对数坐标）")
    ax.set_ylabel("人均GDP（现价美元，对数坐标）")
    handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=color, markeredgecolor="none", markersize=8, label=name)
        for name, color in CONTINENT_COLORS.items()
        if name in set(data["continent"])
    ]
    if handles:
        ax.legend(handles=handles, frameon=False, title="大洲")
    note = f"{SOURCE_NOTE} 气泡面积按GDP的平方根缩放，避免最大经济体把其余国家压成一个点。两个坐标都是对数。"
    _footer(fig, note)
    path = _save_png(fig, "03_bubble.png")
    if len(data) >= 10:
        rho = data["population"].corr(data["gdp_current_usd"], method="spearman")
        caption = (
            f"气泡越大，GDP总量越大。人口与GDP总量的等级相关约为{rho:.2f}（n={len(data)}）。"
            "相关只说明排序接近，不能解释为人口增长造成了经济总量增长。"
        )
    else:
        caption = "可用于气泡图的国家不足。"
    return {"id": "bubble", "title": "人口、人均GDP与GDP总量", "png": path, "caption": caption}


def plot_heatmap(snapshot: pd.DataFrame, year_text: str) -> dict:
    columns = [column for column in HEATMAP_COLUMNS if column in snapshot.columns]
    corr = snapshot[columns].corr(method="spearman")
    labels = [COLUMN_ZH.get(column, column) for column in columns]
    corr.index = labels
    corr.columns = labels
    fig, ax = plt.subplots(figsize=(8.2, 6.6))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="vlag", vmin=-1, vmax=1, square=True, ax=ax, linewidths=0.4)
    ax.set_title(f"发展指标的等级相关（{year_text}，每个经济体一条）", loc="left", fontsize=13)
    note = f"{SOURCE_NOTE} 数字是斯皮尔曼等级相关，不是因果关系。"
    _footer(fig, note)
    path = _save_png(fig, "04_correlation.png")
    caption = "热力图颜色表示等级相关的方向和强弱。对角线上的1是指标与自身相比，没有分析意义。"
    if "人均GDP（现价美元）" in corr.index and "预期寿命（岁）" in corr.columns:
        life_r = corr.loc["人均GDP（现价美元）", "预期寿命（岁）"]
        net_r = corr.loc["人均GDP（现价美元）", "互联网使用率（%）"]
        caption = (
            f"人均GDP与预期寿命的等级相关为{life_r:.2f}，与互联网使用率的等级相关为{net_r:.2f}。"
            "二者一起变化，并不能说明是收入提高导致了寿命或上网率变化。"
        )
    return {"id": "heatmap", "title": "指标等级相关", "png": path, "caption": caption}


def plot_boxplot(snapshot: pd.DataFrame, year_text: str) -> dict:
    data = snapshot[snapshot["continent"].isin(CONTINENTS)].dropna(subset=["gdp_per_capita"]).copy()
    data = data[data["gdp_per_capita"] > 0]
    order = [name for name in CONTINENTS if name in set(data["continent"])]
    fig, ax = plt.subplots(figsize=(10, 5.8))
    if not data.empty:
        sns.boxplot(
            data=data,
            x="continent",
            y="gdp_per_capita",
            order=order,
            hue="continent",
            hue_order=order,
            palette=CONTINENT_COLORS,
            legend=False,
            ax=ax,
        )
        ax.set_yscale("log")
    ax.set_title(f"各大洲人均GDP分布（{year_text}）", loc="left", fontsize=14)
    ax.set_xlabel("大洲")
    ax.set_ylabel("人均GDP（现价美元，对数坐标）")
    note = f"{SOURCE_NOTE} 箱子概括该洲各经济体，不是人口加权。纵轴为对数，相等间距表示相同倍数。"
    _footer(fig, note)
    path = _save_png(fig, "06_boxplot_gdp_per_capita.png")
    if data.empty:
        caption = "没有足够的人均GDP数据。"
    else:
        medians = data.groupby("continent")["gdp_per_capita"].median().sort_values(ascending=False)
        caption = (
            f"国家中位数最高的是{medians.index[0]}（{medians.iloc[0]:,.0f}美元），"
            f"最低的是{medians.index[-1]}（{medians.iloc[-1]:,.0f}美元）。箱子里的差异是国家之间的差异。"
        )
    return {"id": "box", "title": "各大洲人均GDP分布", "png": path, "caption": caption}


def plot_slope(panel: pd.DataFrame, snapshot: pd.DataFrame) -> dict:
    start = panel.loc[
        panel["year"].eq(2000),
        ["country_code", "display_name", "continent", "population", "gdp_per_capita"],
    ].dropna(subset=["population", "gdp_per_capita"])
    start = start.rename(columns={"gdp_per_capita": "pc0", "population": "pop0"})
    end = snapshot[["country_code", "gdp_per_capita", "as_of_year"]].dropna(subset=["gdp_per_capita"])
    end = end.rename(columns={"gdp_per_capita": "pc1"})
    both = start.merge(end, on="country_code")
    both = both[both["continent"].isin(CONTINENTS) & both["pc0"].gt(0) & both["pc1"].gt(0)]
    picked_groups = []
    for _, group in both.groupby("continent"):
        picked_groups.append(group.nlargest(min(2, len(group)), "pop0"))
    picked = pd.concat(picked_groups, ignore_index=True) if picked_groups else both.iloc[0:0]
    fig, ax = plt.subplots(figsize=(10, 6.4))
    for _, row in picked.iterrows():
        color = CONTINENT_COLORS.get(row["continent"], "#333333")
        ax.plot([0, 1], [row["pc0"], row["pc1"]], color=color, marker="o", linewidth=1.6)
        ax.text(1.03, row["pc1"], row["display_name"], color=color, va="center", fontsize=8)
    ax.set_yscale("log")
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["2000年", "最近可用年份"])
    ax.set_xlim(-0.1, 1.38)
    ax.set_title("各洲人口最多的两个经济体：人均GDP变化", loc="left", fontsize=14)
    ax.set_ylabel("人均GDP（现价美元，对数坐标）")
    note = f"{SOURCE_NOTE} 每个大洲只取2000年和最近年份都有数、且2000年人口最多的两个经济体。"
    _footer(fig, note)
    path = _save_png(fig, "08_slope_gdp_per_capita.png")
    if picked.empty:
        caption = "没有同时具备2000年和最近年份人均GDP的国家。"
    else:
        picked = picked.copy()
        picked["multiple"] = picked["pc1"] / picked["pc0"]
        leader = picked.loc[picked["multiple"].idxmax()]
        caption = (
            f"在这{len(picked)}个经济体中，{leader['display_name']}的人均GDP变为2000年的{leader['multiple']:.1f}倍。"
            "这是现价美元，包含价格和汇率变化。"
        )
    return {"id": "slope", "title": "人均GDP坡度图", "png": path, "caption": caption}


def plot_map(snapshot: pd.DataFrame, year_text: str, font_name: str) -> dict:
    data = snapshot.dropna(subset=["gdp_per_capita"]).copy()
    data = data[data["gdp_per_capita"] > 0]
    data["log10_gdp_per_capita"] = np.log10(data["gdp_per_capita"])
    fig = px.choropleth(
        data,
        locations="country_code",
        locationmode="ISO-3",
        color="log10_gdp_per_capita",
        hover_name="display_name",
        hover_data={"gdp_per_capita": ":.0f", "as_of_year": True, "income_group": True, "log10_gdp_per_capita": False, "country_code": False},
        color_continuous_scale="Viridis",
        projection="natural earth",
        labels={"log10_gdp_per_capita": "人均GDP（现价美元，log10）"},
    )
    fig.update_layout(
        title=f"各国人均GDP（{year_text}）",
        font={"family": f"{font_name}, Arial", "size": 13},
        margin={"l": 10, "r": 10, "t": 50, "b": 10},
        coloraxis_colorbar={"title": "log10(人均GDP)"},
    )
    ensure_dirs()
    html_path = FIGURES_DIR / "05_gdp_per_capita_map.html"
    fig.write_html(html_path, include_plotlyjs=True)

    scatter_path = _map_scatter_png(data, year_text)
    leader = data.loc[data["gdp_per_capita"].idxmax()] if not data.empty else None
    low = data.loc[data["gdp_per_capita"].idxmin()] if not data.empty else None
    if leader is not None:
        caption = (
            f"颜色越亮，人均GDP越高。{leader['display_name']}为{leader['gdp_per_capita']:,.0f}美元，"
            f"{low['display_name']}为{low['gdp_per_capita']:,.0f}美元。"
            "静态图用经纬度标出位置；交互图是按国家填色的地图。个别代码可能对不上底图。"
        )
    else:
        caption = "没有可以画到地图上的人均GDP。"
    return {
        "id": "map",
        "title": "人均GDP空间分布",
        "png": scatter_path,
        "html": str(html_path),
        "caption": caption,
        "plotly": fig,
    }


def _map_scatter_png(data: pd.DataFrame, year_text: str) -> str:
    located = data.dropna(subset=["longitude", "latitude"])
    fig, ax = plt.subplots(figsize=(11, 5.6))
    if not located.empty:
        low = float(located["gdp_per_capita"].min())
        high = float(located["gdp_per_capita"].max())
        norm = LogNorm(vmin=low, vmax=high) if high > low else None
        points = ax.scatter(
            located["longitude"],
            located["latitude"],
            c=located["gdp_per_capita"],
            norm=norm,
            cmap="viridis",
            s=28,
            alpha=0.9,
            linewidths=0,
        )
        fig.colorbar(points, ax=ax, label="人均GDP（现价美元，对数色标）")
    ax.set_xlim(-180, 180)
    ax.set_ylim(-60, 85)
    ax.set_xlabel("经度")
    ax.set_ylabel("纬度")
    ax.set_title(f"人均GDP的地理分布（{year_text}）", loc="left", fontsize=14)
    ax.set_aspect("equal", adjustable="box")
    note = f"{SOURCE_NOTE} 没有经纬度的经济体不会出现在这张静态图上。"
    _footer(fig, note)
    return _save_png(fig, "05_gdp_per_capita_map.png")


def plot_animated_bubble(panel: pd.DataFrame, font_name: str) -> dict:
    data = panel.dropna(subset=["population", "gdp_per_capita", "gdp_current_usd", "continent"]).copy()
    data = data[data["continent"].isin(CONTINENTS)]
    data = data[(data["population"] > 0) & (data["gdp_per_capita"] > 0) & (data["gdp_current_usd"] > 0)]
    if data.empty:
        return {"id": "interactive", "title": "动态气泡图", "caption": "没有足够数据绘制动态气泡图。"}
    data["year"] = data["year"].astype(int)
    years = sorted(data["year"].unique().tolist())
    fig = px.scatter(
        data,
        x="population",
        y="gdp_per_capita",
        animation_frame="year",
        animation_group="country_code",
        size="gdp_current_usd",
        color="continent",
        hover_name="display_name",
        log_x=True,
        log_y=True,
        size_max=48,
        color_discrete_map=CONTINENT_COLORS,
        category_orders={"continent": CONTINENTS, "year": years},
        labels={
            "population": "总人口（对数）",
            "gdp_per_capita": "人均GDP（现价美元，对数）",
            "continent": "大洲",
        },
    )
    fig.update_layout(
        title="2000—2024年人口、人均GDP与经济总量",
        font={"family": f"{font_name}, Arial", "size": 13},
        legend_title_text="大洲",
    )
    if not data.empty:
        fig.update_xaxes(range=[np.log10(data["population"].min()), np.log10(data["population"].max())])
        fig.update_yaxes(range=[np.log10(data["gdp_per_capita"].min()), np.log10(data["gdp_per_capita"].max())])
    ensure_dirs()
    html_path = FIGURES_DIR / "07_animated_bubble.html"
    fig.write_html(html_path, include_plotlyjs=True)
    caption = "拖动年份可以看各国位置变化。横轴是人口，纵轴是人均GDP，气泡大小是GDP总量。位置变化不是因果关系。"
    return {
        "id": "interactive",
        "title": "动态气泡图",
        "html": str(html_path),
        "caption": caption,
        "plotly": fig,
    }


def make_all_figures(panel: pd.DataFrame, snapshot: pd.DataFrame, snapshot_info: dict) -> list[dict]:
    ensure_dirs()
    font_name = setup_style()
    year_text = _year_text(snapshot, snapshot_info)
    records = [
        plot_gdp_index(panel),
        plot_top10_gdp(snapshot, year_text),
        plot_bubble(snapshot, year_text),
        plot_heatmap(snapshot, year_text),
        plot_map(snapshot, year_text, font_name),
        plot_boxplot(snapshot, year_text),
        plot_animated_bubble(panel, font_name),
        plot_slope(panel, snapshot),
    ]
    public = []
    for record in records:
        item = {key: value for key, value in record.items() if key != "plotly"}
        for key in ("png", "html"):
            if item.get(key):
                item[key] = Path(item[key]).relative_to(FIGURES_DIR).as_posix()
        public.append(item)
    (FIGURES_DIR / "index.json").write_text(json.dumps(public, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# 图注", "", SOURCE_NOTE, ""]
    for index, record in enumerate(public, start=1):
        lines.append(f"## 图{index} {record['title']}")
        lines.append("")
        lines.append(record["caption"])
        lines.append("")
    (FIGURES_DIR / "图注.md").write_text("\n".join(lines), encoding="utf-8")
    return records
