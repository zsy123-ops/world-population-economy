"""路径、年份、指标和字段中文名。"""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
FIGURES_DIR = PROJECT_ROOT / "figures"
NOTEBOOK_PATH = PROJECT_ROOT / "notebook" / "analysis.ipynb"

YEAR_START = 2000
YEAR_END = 2024

# 必选 4 项 + 题目附录最推荐的 2 个自选指标
INDICATORS = {
    "SP.POP.TOTL": "population",
    "NY.GDP.MKTP.CD": "gdp_current_usd",
    "NY.GDP.PCAP.CD": "gdp_per_capita",
    "SP.URB.TOTL.IN.ZS": "urban_population_pct",
    "SP.DYN.LE00.IN": "life_expectancy",
    "IT.NET.USER.ZS": "internet_users_pct",
}

INDICATOR_ZH = {
    "SP.POP.TOTL": "总人口",
    "NY.GDP.MKTP.CD": "GDP（现价美元）",
    "NY.GDP.PCAP.CD": "人均GDP（现价美元）",
    "SP.URB.TOTL.IN.ZS": "城镇人口占总人口比例",
    "SP.DYN.LE00.IN": "出生时预期寿命",
    "IT.NET.USER.ZS": "使用互联网的人口比例",
}

COLUMN_ZH = {
    "population": "总人口",
    "gdp_current_usd": "GDP（现价美元）",
    "gdp_per_capita": "人均GDP（现价美元）",
    "urban_population_pct": "城镇人口占比（%）",
    "life_expectancy": "预期寿命（岁）",
    "internet_users_pct": "互联网使用率（%）",
    "gdp_growth_pct": "GDP年度增长率（%）",
    "population_growth_pct": "人口年度增长率（%）",
    "gdp_share_in_continent_pct": "GDP占所在大洲比例（%）",
    "population_share_in_continent_pct": "人口占所在大洲比例（%）",
}

# 每个大洲一个代表性经济体，只用于趋势图，不能代表该洲全体
FOCUS_CODES = ["CHN", "IND", "DEU", "NGA", "USA", "BRA", "AUS"]

INCOME_ID_ZH = {
    "HIC": "高收入",
    "UMC": "中高收入",
    "LMC": "中低收入",
    "LIC": "低收入",
    "NC": "未分类",
    "NA": "汇总",
}

# 地区代码以世界银行返回值为准；中东地区代码在不同版本里可能是 MEA 或 MNA
REGION_ID_ZH = {
    "EAS": "东亚与太平洋",
    "ECS": "欧洲与中亚",
    "LCN": "拉丁美洲与加勒比",
    "MEA": "中东与北非",
    "MNA": "中东与北非",
    "NAC": "北美洲",
    "SAS": "南亚",
    "SSF": "撒哈拉以南非洲",
    "NA": "汇总",
}

# 只有不会和另一大洲混在一起的地区，才允许在对照表缺代码时自动补大洲
REGION_CONTINENT_FALLBACK = {
    "SAS": "亚洲",
    "SSF": "非洲",
    "NAC": "北美洲",
}

CONTINENTS = ["亚洲", "欧洲", "非洲", "北美洲", "南美洲", "大洋洲"]

CONTINENT_COLORS = {
    "亚洲": "#0072B2",
    "欧洲": "#E69F00",
    "非洲": "#009E73",
    "北美洲": "#CC79A7",
    "南美洲": "#D55E00",
    "大洋洲": "#56B4E9",
}

SOURCE_NOTE = "数据来源：世界银行《世界发展指标》（WDI）。GDP为现价美元，未经购买力平价调整。"

API_ROOT = "https://api.worldbank.org/v2"
API_LANG = "zh"


def ensure_dirs() -> None:
    for path in (RAW_DIR, PROCESSED_DIR, FIGURES_DIR, NOTEBOOK_PATH.parent):
        path.mkdir(parents=True, exist_ok=True)
