# 题目一｜程序复现与产物核验

**项目：** 世界人口与经济发展差异分析
**个人分工：** 张松岩，依赖安装、程序与 Notebook 复现、生成文件核对。
**核验记录：** 8 张截图采集于 2026-12-06，Windows / Python 3.12.10，基于提交 `9f42dba`。2026-12-07 按第32组整合版重新运行程序和 Notebook，核对结果一致：4 项单元测试通过、7 个代码单元顺序完成且无错误、7 个原始 CSV 的 SHA-256 不变。图表索引现使用相对于 `figures/` 的路径。

## 老师可以直接看什么

- [已运行的 Notebook](../notebook/analysis.executed.ipynb)：保留 7 个代码单元的执行输出、表格和静态图。原始可运行版本见 [analysis.ipynb](../notebook/analysis.ipynb)。
- [交互气泡图](../figures/07_animated_bubble.html)：下载 HTML 后用浏览器打开，播放动画、拖动年份滑块或悬停查看点位。GitHub 的 HTML 文件预览不会运行页面脚本。
- [数据字典](../data/数据字典.md)与[数据来源](../data/数据来源说明.md)：说明字段、缺失处理和世界银行数据来源。

## 复现步骤

从项目根目录运行以下命令。使用 Windows 时，也可将 `python` 换为 `py`。运行前后不要删除 `data/raw`；使用仓库自带数据可以保持与本次核验相同的输入。

```powershell
python -m pip install -r requirements.txt
python -m unittest discover
python -m src.pipeline
```

然后在 Jupyter 界面打开 `notebook/analysis.ipynb`，选择 Python 3 内核，重启内核并执行全部单元。需要启动 JupyterLab 时，可执行 `python -m pip install jupyterlab`，再在项目根目录运行 `python -m jupyterlab`。

## 核验结果

| 核对项 | 本次结果 |
|---|---|
| 单元测试 | 4 项通过 |
| 数据覆盖 | 2000–2024 年，217 个经济体、六大洲，面板数据 5,425 行 |
| Notebook | 新 Python 内核顺序执行 7 个代码单元，错误输出 0 |
| 原始数据 | `data/raw` 里 7 个 CSV 未改动；下载日志会更新时间 |
| 处理产物 | `data/processed` 生成 13 个文件，包括分析面板、缺失报告及截面规则 |
| 图表和结论 | 程序生成 8 幅图表和 9 条结论。一个图的 PNG、HTML 不重复计数 |

本次验证使用仓库已有的世界银行原始数据，没有测试空目录下重新联网下载。图里的 GDP 是现价美元，不等同于扣除通胀后的实际增长；相关性也不能说明因果。

## 截图索引

| 图 | 可核对内容 |
|---|---|
| [01 程序运行结果](screenshots/01_pipeline.png) | 五步运行、六大洲覆盖、图表和结论数量 |
| [02 Notebook 顺序执行](screenshots/02_notebook.png) | 执行编号、零错误、真实输出节选 |
| [03 产物目录](screenshots/03_artifacts.png) | 三个目录、文件清单、原始 CSV 核对 |
| [04 缺失值统计](screenshots/04_missing_data.png) | 清洗后各指标的缺失数量和比例 |
| [05 GDP 走势](screenshots/05_gdp_trend.png) | 现价美元 GDP 指数的变化 |
| [06 相关性热力图](screenshots/06_correlation.png) | 指标间等级相关性 |
| [07 交互气泡图](screenshots/07_interactive_bubble.png) | 浏览器渲染效果、播放按钮与年份滑块 |
| [08 单元测试](screenshots/08_tests.png) | 测试命令及通过结果 |

截图 01–06 和 08 取自真实输出并整理为阅读版；截图 07 是本地 HTML 在浏览器中渲染的画面。本目录是个人分工材料，不替代全组分析报告、答辩 PPT、视频或完整成员名单。
