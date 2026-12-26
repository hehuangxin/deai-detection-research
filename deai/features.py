"""可解释的文体特征，用于「去 AI 味」辅助工具的诊断与结果解释。"""

from __future__ import annotations

import re
import statistics

SENT_END = "。！？!?；;…"
PUNCT = "，。、；：？！「」『』（）《》—…,.;:!?()\"'"

# 常见的「模板化」书面连接词，命中率高往往对应生成式文本的说理框架
CONNECTORS = [
    "首先", "其次", "再次", "最后", "此外", "另外", "综上", "综上所述",
    "值得注意的是", "需要注意的是", "一方面", "另一方面", "因此", "总之",
    "不仅", "而且", "然而", "由此可见", "换言之", "总而言之", "与此同时",
    "具有", "旨在", "层面", "维度", "机制", "路径", "闭环", "赋能", "载体",
    "显著", "进一步", "有效", "实现", "提升", "优化", "构建", "形成",
]

# 口语 / 主观痕迹标记
COLLOQUIAL = ["其实", "说实话", "说真的", "我猜", "我觉得", "要我说", "大概",
              "好像", "反正", "挺", "呗", "嘛", "吧？", "怎么", "啥", "有点"]


def split_sentences(text: str) -> list[str]:
    out, buf = [], []
    for ch in text:
        buf.append(ch)
        if ch in SENT_END:
            s = "".join(buf).strip()
            if s:
                out.append(s)
            buf = []
    if "".join(buf).strip():
        out.append("".join(buf).strip())
    return out or [text]


def length_burstiness(text: str) -> float:
    """句长变异系数（GPTZero burstiness 的句长代理量）。"""
    lens = [len(s) for s in split_sentences(text)]
    if len(lens) < 2:
        return 0.0
    m = statistics.mean(lens)
    return statistics.pstdev(lens) / max(1e-9, m)


def type_token_ratio(text: str) -> float:
    chars = [c for c in text if c not in PUNCT and not c.isspace()]
    return len(set(chars)) / max(1, len(chars))


def connector_density(text: str) -> float:
    """每百字命中的模板化连接词次数。"""
    n = sum(text.count(w) for w in CONNECTORS)
    return 100.0 * n / max(1, len(text))


def colloquial_density(text: str) -> float:
    n = sum(text.count(w) for w in COLLOQUIAL)
    return 100.0 * n / max(1, len(text))


def punctuation_entropy(text: str) -> float:
    ps = [c for c in text if c in PUNCT]
    if not ps:
        return 0.0
    from collections import Counter
    import math
    cnt = Counter(ps)
    return -sum((v / len(ps)) * math.log(v / len(ps)) for v in cnt.values())


def digit_specificity(text: str) -> float:
    """具体数字/时间/数量细节密度（人写文本通常更高）。"""
    hits = re.findall(r"[0-9０-９]+|[一二三四五六七八九十百两]+(?:点|分钟|个|块|年|次|人|碗|棵)", text)
    return 100.0 * len(hits) / max(1, len(text))


def feature_report(text: str) -> dict:
    return {
        "char_len": len(text),
        "sent_count": len(split_sentences(text)),
        "mean_sent_len": round(statistics.mean([len(s) for s in split_sentences(text)]), 2),
        "sent_len_cv": round(length_burstiness(text), 4),
        "ttr": round(type_token_ratio(text), 4),
        "connector_density": round(connector_density(text), 3),
        "colloquial_density": round(colloquial_density(text), 3),
        "punct_entropy": round(punctuation_entropy(text), 4),
        "digit_specificity": round(digit_specificity(text), 3),
    }
