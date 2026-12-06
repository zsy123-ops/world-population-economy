"""按顺序下载、清洗、计算指标、作图并写出结论。"""

from __future__ import annotations

from .clean import clean_and_merge
from .config import CONTINENTS, ensure_dirs
from .dictionary import write_dictionary
from .fetch import download_all
from .findings import build_findings
from .indicators import build_indicators
from .plots import make_all_figures


def main() -> None:
    ensure_dirs()
    print("1/5 下载原始数据（已有文件不覆盖）")
    download_all()
    print("2/5 清洗并合并")
    notes = clean_and_merge()
    print(f"保留经济体 {notes['countries']} 个，面板 {notes['panel_rows']} 行，{notes['year_min']}—{notes['year_max']}")
    print(notes["continent_counts"].to_string(index=False))
    if notes["unmapped_continent_countries"]:
        print("以下经济体没有分到六大洲，需要补对照表：")
        print(notes["unmapped"].to_string(index=False))
    print("3/5 计算指标")
    built = build_indicators(notes["panel"])
    print(built["snapshot_info"]["rule"])
    print("4/5 作图")
    figures = make_all_figures(built["panel"], built["snapshot"], built["snapshot_info"])
    print("5/5 生成结论")
    findings = build_findings(built["panel"], built["summary"], built["snapshot"], built["snapshot_info"])
    write_dictionary()

    missing_continents = [name for name in CONTINENTS if name not in set(notes["continents_present"])]
    print("--- 自检 ---")
    print(f"经济体不少于30个：{'通过' if notes['countries'] >= 30 else '未通过'}（{notes['countries']}）")
    print(f"六大洲都有国家：{'通过' if not missing_continents else '未通过 ' + '、'.join(missing_continents)}")
    print(f"图表 {len(figures)} 幅")
    print(f"结论 {len(findings)} 条")
    for item in findings:
        print(f"【{item['kind']}】{item['text']}")


if __name__ == "__main__":
    main()
