#!/usr/bin/env python
"""「去 AI 味」辅助工具 v1.0 —— 写作质量自检 / 教师端证据核查助手。

定位说明（重要）
----------------
本工具 **不是** 检测器绕过器：
  * 不输出「能否通过某检测器」的结论，不承诺任何规避效果；
  * 不自动改写文本，不提供一键降分功能；
  * 只把可解释的文体特征与原理性检测器读数反馈给作者，指向
    「补充具体细节、变化句长、减少套话、加入个人判断」等写作质量改进方向；
  * 教师端模式给出的是多源证据核查清单，并明确「检测结果不能单独作为作弊认定依据」。

用法：
  python tool/deai_advisor.py --input draft.txt
  python tool/deai_advisor.py --input draft.txt --teacher
  python tool/deai_advisor.py --input draft.txt --json
  echo "文本" | python tool/deai_advisor.py
"""

from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from deai.detectors import DETECTOR_INFO, DETECTOR_NAMES, DetectorSuite  # noqa: E402
from deai.features import CONNECTORS, feature_report  # noqa: E402
from deai.lm import load_background  # noqa: E402

ETHICS = """【用途与边界】
本工具用于写作自检与教学讨论：帮助作者发现「套话多、句长过于均匀、缺少具体细节、
缺少个人判断」等可改进之处，帮助教师理解检测器的统计读数有多不可靠。
它不提供规避检测能力，不保证任何检测分数变化，也不代替学术诚信判断。
将工具用于掩盖代写、规避学术审查，与本项目的伦理立场相悖。
"""

TEACHER_CHECKLIST = """【教师端：多源证据核查清单（检测结果仅为线索之一）】
1. 过程性证据：写作提纲、草稿版本历史、修改时间线、课堂写作记录、文献笔记。
2. 口头复核：就文中具体论点、数据、引用来源做简短问答，核对作者理解程度。
3. 内容核查：引用是否真实存在、数据是否可追溯、有无与课程/个人经历一致的细节。
4. 文体一致性：与该生既往作业在术语、句长、错别字、标点习惯上是否连贯。
5. 检测证据：多检测器结果是否一致、分数是否接近阈值、是否落在检测器已知偏向区间。
6. 水印/元数据：仅在确有可信来源与密钥时使用，且须说明水印可被改写破坏。
7. 程序正义：告知学生所依据的证据、给予陈述与申诉机会、由人工作出最终判断。

【红线】不得仅凭任一检测分数、任一水印判定或本工具输出直接认定作弊；
低分不等于人写，高分不等于 AI 生成；对非母语写作者、非目标文体、
神经多样性写作风格及简洁书面语存在已知误报偏向，判定前必须排除这些替代解释。
"""


def advice(fr: dict, text: str) -> list[str]:
    out = []
    if fr["sent_len_cv"] < 0.45:
        out.append("句长偏均匀：可把部分长句拆成短句、把若干短句合并，让节奏有起伏（写作表达层面，非规避技巧）。")
    if fr["connector_density"] > 1.2:
        hits = [w for w in CONNECTORS if w in text]
        out.append(f"模板化连接词偏多（命中 {hits[:6]}）：删去不必需的「首先/其次/综上所述」，让论证顺序靠内容而非标记词承担。")
    if fr["digit_specificity"] < 0.5:
        out.append("缺少具体细节：补充时间、数量、地点、可核对的来源或亲历细节，让论述可追溯。")
    if fr["colloquial_density"] < 0.8:
        out.append("几乎没有个人判断：适度写出自己的限定、犹豫、反驳与判断依据，而不是全知视角的平铺直叙。")
    if fr["ttr"] < 0.42:
        out.append("用词重复度偏高：扩充术语与具体名词，减少抽象名词的反复堆叠。")
    if fr["punct_entropy"] < 1.0:
        out.append("标点种类单一：按表达需要使用破折号、括号、问句等，但不要为了「显得像人」刻意加噪声。")
    if not out:
        out.append("未发现明显的模板化文体特征。仍建议以内容质量（论据、细节、可核查性）为修改重点。")
    out.append("以上均为写作质量建议；本工具不会预测、也不会承诺任何检测器的判定结果。")
    return out


def main():
    ap = argparse.ArgumentParser(description="去 AI 味辅助工具（写作自检 / 教学核查）")
    ap.add_argument("--input", "-i", help="待分析文本文件路径；省略则从 stdin 读取")
    ap.add_argument("--teacher", action="store_true", help="输出教师端多源证据核查清单")
    ap.add_argument("--json", action="store_true", help="以 JSON 输出结构化读数")
    args = ap.parse_args()

    if args.input:
        with open(args.input, "r", encoding="utf-8") as f:
            text = f.read()
    else:
        text = sys.stdin.read()
    text = text.strip()
    if not text:
        print("错误：输入为空。", file=sys.stderr)
        sys.exit(1)
    if len(text) > 20000:
        print("警告：文本较长，仅分析前 20000 字。")
        text = text[:20000]

    bg = load_background(os.path.join(ROOT, "data", "background_corpus.txt"))
    corpus = json.load(open(os.path.join(ROOT, "data", "corpus.json"), encoding="utf-8"))
    suite = DetectorSuite(bg, seed=202402140632)
    suite.calibrate([s["text"] for s in corpus["samples"]])
    z = suite.z_scores(text)
    fr = feature_report(text)
    thr = json.load(open(os.path.join(ROOT, "results", "metrics.json"), encoding="utf-8"))["thresholds"]
    flags = {k: bool(z[k] > thr[k]) for k in DETECTOR_NAMES}

    if args.json:
        print(json.dumps({
            "ethics": ETHICS.strip(), "features": fr,
            "detector_z": {k: round(v, 4) for k, v in z.items()},
            "above_calibrated_threshold": flags,
            "advice": advice(fr, text),
            "note": "阈值为本课程 4+4 小样本校准值，不构成判定结论。",
        }, ensure_ascii=False, indent=2))
        return

    print("=" * 68)
    print("「去 AI 味」辅助工具 v1.0 — 写作质量自检")
    print("=" * 68)
    print(ETHICS)
    print("【文体特征诊断】")
    for k, v in fr.items():
        print(f"  {k:20s} {v}")
    print("\n【原理性检测器读数（z 分数，仅供教学讨论）】")
    for k in DETECTOR_NAMES:
        mark = "高于校准阈值" if flags[k] else "低于校准阈值"
        print(f"  {k:12s} z={z[k]:+7.3f}  [{mark}]  {DETECTOR_INFO[k]}")
    print("  注：阈值来自本课程 4 篇人写 + 4 篇 AI 的小样本校准，")
    print("      AUC/误报漏报数据见 results/metrics.json，读数不具备判定效力。")
    print("\n【写作改进建议】")
    for i, a in enumerate(advice(fr, text), 1):
        print(f"  {i}. {a}")
    if args.teacher:
        print("\n" + TEACHER_CHECKLIST)
    print("=" * 68)


if __name__ == "__main__":
    main()
