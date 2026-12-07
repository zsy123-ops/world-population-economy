# 世界人口与经济发展差异分析｜第32组

《数据分析与可视化实践》题目一。使用世界银行世界发展指标（WDI），研究 2000—2024 年的人口、经济总量、人均发展、城镇化、预期寿命及互联网普及差异。

## 阅读与验收

| 材料 | 入口 |
| --- | --- |
| 分析报告 | [PDF](report/分析报告.pdf) · [可编辑 Word](report/分析报告.docx) |
| 答辩 PPT | [PDF](presentation/答辩PPT.pdf) · [可编辑 PowerPoint](presentation/答辩PPT.pptx) |
| Notebook | [保留输出的版本](notebook/analysis.executed.ipynb) · [可重跑的原始版本](notebook/analysis.ipynb) |
| 数据与图表 | [数据来源](data/数据来源说明.md) · [数据字典](data/数据字典.md) · [图注](figures/图注.md) |
| 交互图 | [人均 GDP 地图](figures/05_gdp_per_capita_map.html) · [动态气泡图](figures/07_animated_bubble.html)。请下载 HTML 后在浏览器打开；地图底图可能需要联网。 |
| 核验与分工 | [复现说明和 8 张核验截图](reproducibility/README.md) · [小组成员名单](小组成员名单.txt) · [正式分工](分工.txt) |
| 项目录屏 | [VS Code 逐步操作与照读台词](reproducibility/第32组-VS%20Code项目演示操作与台词.docx) |

录制同学可点击 GitHub 的 **Code → Download ZIP**，解压后用 VS Code 打开直接包含 `src` 的目录。不需要开 PPT。试跑后查看 [缺失值表](data/processed/missing_report.csv)，再用浏览器打开 [动态气泡图 HTML](figures/07_animated_bubble.html)。HTML 请从解压目录本地打开。

## 如何复现

在项目根目录运行以下命令：

```powershell
python -m pip install -r requirements.txt
python -m unittest discover
python -m src.pipeline
```

然后用 Jupyter 打开 `notebook/analysis.ipynb`，选择 Python 3 内核，重启内核并全部运行。仅使用仓库已有的原始 CSV 就能重跑数据分析；成功运行不会覆盖这些 CSV，下载日志会更新。作图和导出的路径见 [复现说明](reproducibility/README.md)。

## 提交前

第32组成员：张松岩、李昀朗、范一辰。全组统一提交一份：请在提交给老师的副本里填齐真实学号、确认分工，放入 5–6 分钟、1080P 的汇报视频后再打包。公开仓库不存学号，本次未包含视频。
