"""字符级 n-gram 语言模型。

设计说明
--------
生产级检测器（GPTZero / GLTR / DetectGPT / Binoculars）依赖 GPT-2、LLaMA 等
大模型的 token 概率。本实验需要在无 GPU、无外网的普通机房环境中完全可复现，
因此用「字符级 n-gram + 加性平滑」替代大模型：统计形态（条件概率分布、
困惑度、token 排名、扰动曲率）与主流检测器一致，绝对数值不可与真实 LLM 检测
结果直接比较。这一简化在所有文档中均有明确标注。
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from typing import Iterable

PAD = "^"
UNK = "<UNK>"


def _clean(text: str) -> str:
    """去除空白与换行，保留中文标点；统一全角/半角空格。"""
    return "".join(ch for ch in text if not ch.isspace())


class CharNGramLM:
    """带 Laplace（加性）平滑的 n-gram 字符语言模型。

    context 为前 n-1 个字符，左侧用 PAD 补齐；词表额外含 UNK，
    保证任意测试文本都有定义良好的概率与排名。
    """

    def __init__(self, texts: Iterable[str], n: int = 3, alpha: float = 0.1):
        assert n >= 2
        self.n = n
        self.alpha = alpha
        self.counts: dict[str, Counter] = defaultdict(Counter)
        self.vocab: set[str] = {UNK}
        for text in texts:
            s = _clean(text)
            if not s:
                continue
            self.vocab.update(s)
            padded = PAD * (n - 1) + s
            for i in range(n - 1, len(padded)):
                ctx = padded[i - n + 1 : i]
                self.counts[ctx][padded[i]] += 1
        self.vocab_list = sorted(self.vocab - {UNK})
        self.V = len(self.vocab_list) + 1  # 含 UNK
        self._dist_cache: dict[str, dict[str, float]] = {}
        self._order_cache: dict[str, list[str]] = {}

    # ---------- 基础概率 ----------
    def context(self, history: str, pos: int | None = None) -> str:
        if pos is None:
            tail = history[-(self.n - 1) :]
        else:
            tail = history[max(0, pos - self.n + 1) : pos]
        return PAD * (self.n - 1 - len(tail)) + tail

    def distribution(self, ctx: str) -> dict[str, float]:
        """返回词表上的完整条件概率分布（含 UNK）。"""
        if ctx in self._dist_cache:
            return self._dist_cache[ctx]
        c = self.counts.get(ctx, Counter())
        denom = sum(c.values()) + self.alpha * self.V
        out = {UNK: self.alpha / denom}
        for ch in self.vocab_list:
            out[ch] = (c.get(ch, 0) + self.alpha) / denom
        self._dist_cache[ctx] = out
        return out

    def logprob(self, ch: str, ctx: str) -> float:
        return math.log(self.distribution(ctx).get(ch, self.distribution(ctx)[UNK]))

    def token_logprobs(self, text: str) -> list[float]:
        s = _clean(text)
        padded = PAD * (self.n - 1) + s
        return [self.logprob(padded[i], padded[i - self.n + 1 : i])
                for i in range(self.n - 1, len(padded))]

    def loglikelihood(self, text: str) -> float:
        return float(sum(self.token_logprobs(text)))

    def log_ppl(self, text: str) -> float:
        lp = self.token_logprobs(text)
        return -sum(lp) / max(1, len(lp))

    def ppl(self, text: str) -> float:
        return math.exp(self.log_ppl(text))

    # ---------- 排名 / 采样 ----------
    def rank(self, ch: str, ctx: str) -> int:
        """GLTR 式 token 排名：按条件概率降序的 1-based 名次。"""
        if ctx not in self._order_cache:
            d = self.distribution(ctx)
            self._order_cache[ctx] = sorted(self.vocab_list + [UNK],
                                           key=lambda c: (-d[c], c))
        order = self._order_cache[ctx]
        return order.index(ch if ch in self.vocab_list + [UNK] else UNK) + 1

    def topk(self, ctx: str, k: int = 50) -> list[tuple[str, float]]:
        d = self.distribution(ctx)
        items = sorted(((c, p) for c, p in d.items() if c != UNK),
                       key=lambda x: (-x[1], x[0]))[:k]
        total = sum(p for _, p in items)
        return [(c, p / total) for c, p in items] if total > 0 else []

    def sample(self, ctx: str, rng, top_k: int = 50, temperature: float = 1.0):
        """按 top-k 截断后按温度调整的分布采样，供水印生成器使用。"""
        items = self.topk(ctx, top_k)
        if not items:
            return "的"
        weights = [p ** (1.0 / temperature) for _, p in items]
        s = sum(weights)
        r = rng.random() * s
        acc = 0.0
        for (c, _), w in zip(items, weights):
            acc += w
            if r <= acc:
                return c
        return items[-1][0]

    # ---------- 跨困惑度（Binoculars 用） ----------
    def cross_entropy_under(self, text: str, observer: "CharNGramLM",
                            top_k: int = 50) -> float:
        """近似 cross-perplexity 的分子：Σ_v P_self(v|ctx) * (-log P_observer(v|ctx))。

        以 self（performer）的 top-k 分布作为参考分布，observer 提供预测概率，
        对应 Hans et al. (2024) 的 X-PPL 定义；top-k 截断是本实验的近似。
        """
        s = _clean(text)
        padded = PAD * (max(self.n, observer.n) - 1) + s
        total, ntok = 0.0, 0
        for i in range(max(self.n, observer.n) - 1, len(padded)):
            ctx_p = self.context(padded, i)
            ctx_o = observer.context(padded, i)
            items = self.topk(ctx_p, top_k)
            if not items:
                continue
            mass = sum(p for _, p in items)
            ce = 0.0
            for c, p in items:
                ce += (p / mass) * (-observer.logprob(c, ctx_o))
            total += ce
            ntok += 1
        return total / max(1, ntok)


def load_background(path: str) -> list[str]:
    with open(path, "r", encoding="utf-8") as f:
        return [ln.strip() for ln in f
                if ln.strip() and not ln.lstrip().startswith("#")]
