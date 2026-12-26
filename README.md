# 面向 AI 写作场景「去 AI 味」：文本 AI 检测、去 AI 特征攻防研究

> 课程作业 | **学号 202402140632　贺黄鑫　网安2401班** | 2026-12-26
> 一键复现：`pip install -r requirements.txt && python scripts/run_all.py`

本仓库包含**实验脚本、对照测试数据、对比图表、风险与伦理分析报告、参考文献**，
按作业要求整理为可开源的完整工程。所有实验数值均由本地脚本真实运行产生，
两次运行逐字节一致（已做确定性校验），无人工编造数据。

---

## 1. 一句话结论

> 开源文本 AI 检测器测的是**文体概率分布**而非**作者身份**；「去 AI 味」改写可以低成本削弱统计特征，
> 水印在未破坏时证据力强但对改写/换模型脆弱。
> 因此 **不能仅凭任何检测结果直接认定作弊**，教师端必须走「过程性证据 + 能力核验 + 检测仅作分诊线索」的综合判定。

## 2. 交付物对照表

| 作业要求 | 本仓库位置 |
| --- | --- |
| 调研开源文本 AI 检测器原理 | `docs/01_检测器原理调研.md` |
| 选取测试样本、完成大模型文本检测实验 | `data/corpus.json`、`data/prompts.md`、`scripts/run_experiments.py`、`results/raw_scores.csv`、`results/metrics.json` |
| 调研「去 AI 味」改写，设计对照实验 | `docs/02_实验设计与数据.md`、`docs/03_结果分析.md` §2、`results/evasion_results.csv` |
| 测试规避对检测器、水印识别的影响，记录实验数据 | `results/watermark_results.csv`、`results/summary.json`、`deai/rewriters.py`、`deai/watermark.py` |
| 对比图表 | `charts/` 8 张 PNG + `charts/index.html` |
| 分析检测工具缺陷（误报/漏报/易被绕过） | `docs/03_结果分析.md` §4、`docs/04_风险与伦理分析报告.md` |
| 设计「去 AI 味」辅助工具 | `tool/deai_advisor.py`、`docs/06_去AI味辅助工具设计.md` |
| 技术边界、伦理风险 | `docs/04_风险与伦理分析报告.md` |
| 教师端综合判定思路 | `docs/05_教师端综合判定思路.md` |
| 参考文献 | `docs/REFERENCES.md` |
| 托管至开源仓库 | 本地 Git 仓库已初始化并提交；推送步骤见 `docs/07_开源仓库托管说明.md` |

## 3. 实验速览（真实数据）

**检测器基线**（4 篇人写 vs 4 篇大模型生成，原理性复现）：

| 检测器 | AUC | FPR | FNR | 现象 |
| --- | --- | --- | --- | --- |
| ppl | 0.750 | 0.00 | 0.25 | 部分有效 |
| burstiness | 0.250 | **1.00** | 0.00 | 方向反转 |
| gltr | **0.000** | **1.00** | 0.00 | 方向完全反转（最佳方向 AUC=1.000） |
| detectgpt | 0.500 | 0.00 | 0.50 | 曲率信号被噪声淹没 |
| binoculars | 1.000 | 0.00 | 0.00 | 8 篇小样本完美分离，不可外推 |
| ensemble | 0.750 | 0.00 | 0.25 | 被反向分量拖累 |

**去 AI 味改写**（平均逃逸率）：S0 原始 0.167 → S1 近义替换 0.292 → S2 句式重构 0.375
→ **S3 风格注入 0.833** → S4 回译重述 0.417 → S5 人机混合 0.250。

**水印识别攻防**（γ=0.5, δ=2.0, z>4）：基线 z=13.33 / 检出 100% / 对照组误报 0%；
50% token 替换 → z=3.77 / 检出 50%；换密钥（近似换模型）重述 → z=2.91 / **检出 0%**；
轻度删除/插入/截断/拼接仍 100% 检出。

> ⚠️ 边界声明：本实验是**字符 n-gram 原理性复现 + 4+4 小样本**，用于复现算法机理与攻防规律，
> 绝对分数与 AUC **不代表**生产级检测器性能。详见 `docs/02_实验设计与数据.md` §8。

## 4. 目录结构

```
├── README.md                    # 本文件（作业总入口）
├── LICENSE / CITATION.cff / requirements.txt / .gitignore
├── data/
│   ├── background_corpus.txt    # 64 句背景语料（与测试样本不重叠）
│   ├── corpus.json              # 28 篇对照语料：4 主题 × 7 组
│   ├── watermark_config.json    # 水印参数与 14 种攻击配置
│   └── prompts.md               # 大模型生成提示词与参数记录
├── deai/                        # 零第三方依赖的检测/特征/水印/攻击实现
│   ├── lm.py                     # 字符 n-gram 语言模型（含跨困惑度）
│   ├── features.py               # 可解释文体特征
│   ├── detectors.py             # 6 个原理性检测器 + 集成
│   ├── watermark.py             # Kirchenbauer 绿/红表软水印 + z 检验
│   ├── rewriters.py             # 14 种水印规避/扰动攻击
│   └── metrics.py               # AUC / Youden 阈值 / 混淆矩阵
├── scripts/
│   ├── run_experiments.py       # 主实验（4 组输出）
│   ├── make_charts.py            # 8 张图表 + HTML 汇总页
│   └── run_all.py               # 一键复现
├── tool/deai_advisor.py         # 「去 AI 味」辅助工具（写作自检 / 教师核查）
├── results/                     # 原始分数、指标、规避数据、水印数据、运行日志
├── charts/                       # 8 张对比图 + index.html
└── docs/
    ├── 01_检测器原理调研.md
    ├── 02_实验设计与数据.md
    ├── 03_结果分析.md
    ├── 04_风险与伦理分析报告.md
    ├── 05_教师端综合判定思路.md
    ├── 06_去AI味辅助工具设计.md
    ├── 07_开源仓库托管说明.md
    └── REFERENCES.md
```

## 5. 快速开始

```bash
# 1) 一键复现全部结果与图表
pip install -r requirements.txt
python scripts/run_all.py

# 2) 体验辅助工具
python tool/deai_advisor.py -i your_draft.txt
python tool/deai_advisor.py -i your_draft.txt --teacher     # 教师端证据核查清单
python tool/deai_advisor.py -i your_draft.txt --json

# 3) 查看图表汇总页
#    打开 charts/index.html
```

## 6. 伦理与用途边界（重要）

- 本项目是**网络安全课程的教学性攻防实验**：评估检测器与水印的鲁棒性，帮助理解误报机制。
- `tool/deai_advisor.py` **不自动改写、不承诺降分、不预测能否通过检测**；只给出可解释的文体诊断与写作质量建议。
- 语料全部为作者自撰/自生成的教学示例，**不含真实学生作品、不含个人隐私数据**，实验完全本地离线运行。
- 明确反对将本研究用于掩盖代写或规避学术审查；明确反对**仅凭检测分数、水印判定或本工具输出认定作弊**。
- 完整风险矩阵、公平性分析、隐私合规与程序正义讨论见 `docs/04`、`docs/05`。

## 7. 许可

MIT（见 `LICENSE`），并附加一条伦理条款：禁止用于掩盖代写、规避学术诚信审查，
或仅凭本项目任何检测输出认定他人学术不端。
