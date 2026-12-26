"""水印规避 / 文本扰动攻击集合（对照实验用）。

所有攻击均为确定性（给定 seed），便于复现。攻击强度 p 表示被改动 token 的比例。
"""

from __future__ import annotations

import random

from .lm import CharNGramLM, _clean

# 形近 / 同音替换候选，模拟人工「换字」与同形字符扰动
HOMOGLYPH = {
    "未": "末", "末": "未", "己": "已", "已": "己", "日": "曰", "曰": "日",
    "人": "入", "入": "人", "大": "太", "太": "大", "土": "士", "士": "土",
    "天": "夫", "夫": "天", "田": "由", "由": "田", "木": "术", "术": "木",
    "干": "千", "千": "干", "贝": "见", "见": "贝", "问": "间", "间": "问",
    "在": "再", "再": "在", "的": "得", "得": "的", "做": "作", "作": "做",
    "他": "她", "她": "他", "那": "哪", "哪": "那", "为": "为了", "为了": "为",
}

ATTACKS = [
    "none", "substitute_10", "substitute_20", "substitute_30", "substitute_50",
    "delete_10", "delete_20", "insert_10", "insert_20",
    "truncate_50", "truncate_25", "splice_50", "homoglyph_20",
    "cross_key_rewrite",
]


def attack(text: str, kind: str, rng: random.Random,
            lm: CharNGramLM | None = None,
            scheme=None,
            human_text: str = "") -> str:
    s = _clean(text)
    n = len(s)

    def frac_from(name: str) -> float:
        return int(name.split("_")[1]) / 100.0

    if kind == "none":
        return s

    if kind.startswith("substitute_"):
        p = frac_from(kind)
        out = list(s)
        for i in range(n):
            if rng.random() < p:
                ctx = lm.context(s, i) if lm else ""
                items = lm.topk(ctx, 40) if lm else []
                if items:
                    out[i] = rng.choices([c for c, _ in items],
                                         weights=[w for _, w in items], k=1)[0]
                else:
                    out[i] = rng.choice(list(HOMOGLYPH.keys()))
        return "".join(out)

    if kind.startswith("delete_"):
        p = frac_from(kind)
        return "".join(c for i, c in enumerate(s) if rng.random() >= p)

    if kind.startswith("insert_"):
        p = frac_from(kind)
        out = []
        for c in s:
            out.append(c)
            if rng.random() < p:
                out.append(rng.choice(list(HOMOGLYPH.keys())))
        return "".join(out)

    if kind.startswith("truncate_"):
        keep = int(kind.split("_")[1]) / 100.0
        return s[: max(1, int(n * keep))]

    if kind.startswith("splice_"):
        p = frac_from(kind)
        ext = _clean(human_text)
        if not ext:
            return s
        k = max(1, int(len(s) * p))
        ext = (ext * (k // len(ext) + 2))[:k]
        cut = rng.randint(0, max(0, len(s) - 1))
        return s[:cut] + ext + s[cut:]

    if kind.startswith("homoglyph_"):
        p = frac_from(kind)
        out = list(s)
        for i, c in enumerate(out):
            if c in HOMOGLYPH and rng.random() < p:
                out[i] = HOMOGLYPH[c]
        return "".join(out)

    if kind == "cross_key_rewrite" and scheme is not None:
        # 模拟「换一个模型/密钥重新表述」：把绿表 token 按另一密钥重新采样替换
        other = type(scheme)(scheme.vocab, key=scheme.key + "-OTHER",
                              gamma=scheme.gamma, delta=scheme.delta)
        out = list(s)
        for i in range(1, n):
            prev = s[i - 1]
            if s[i] in scheme.green(prev) and rng.random() < 0.5:
                # 排序保证跨进程可复现（set 迭代顺序受 PYTHONHASHSEED 影响）
                cand = sorted(c for c in other.green(prev) if c in scheme.vocab)
                if cand:
                    out[i] = rng.choice(cand)
        return "".join(out)

    raise ValueError(f"unknown attack: {kind}")
