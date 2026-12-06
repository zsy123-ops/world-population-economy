# 世界人口与经济发展差异分析

课程设计题目一。年份 2000—2024，数据来自世界银行世界发展指标。

**课程验收入口：** [复现说明与 8 张核验截图](reproducibility/README.md) · [已运行的 Notebook](notebook/analysis.executed.ipynb)

## 运行

在本目录打开终端：

```powershell
pip install -r requirements.txt
python -m unittest tests.test_indicators
python -m src.pipeline
```

然后打开 `notebook/analysis.ipynb`，从上到下运行。已经下载的原始文件不会被覆盖。

## 目录

- `src/`：下载、清洗、指标、作图
- `notebook/analysis.ipynb`：按课程要求排列的分析过程
- `data/raw/`：原始数据
- `data/processed/`：清洗后的数据和结论数字
- `data/数据字典.md`：字段说明
- `data/数据来源说明.md`：来源和口径
- `figures/`：图表

课程报告、答辩 PPT 和汇报视频不在本仓库里。

## 分工

张松岩负责把上面的命令和 Notebook 跑通，并核对 `data/raw`、`data/processed`、`figures` 是否生成。姓名和学号还空着的两位同学，以及完整分工，见 `小组成员名单.txt`。
