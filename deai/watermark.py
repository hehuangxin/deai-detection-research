"""Kirchenbauer et al. (2023) 绿/红表软水印的原理性复现 + z 检验检测器。

与论文的对应关系：
  * 以 hash(密钥 + 前 1 个 token) 作为随机种子划分绿表（γ=0.5）；
  * 生成时对绿表 token 的 logit 加 δ=2.0 后再采样（软水印）；
  * 检测时统计绿表 token 数 G，z=(G-γT)/sqrt(Tγ(1-γ))，z>4 判为带水印。

差异：承载模型是字符 n-gram LM 而非 LLM，token 是汉字而非 BPE 子词，
且为「生成式水印」而非对既有文本后处理。因此绝对 z 值不可与真实 LLM
水印（如 SynthID / AWT）直接比较，但攻击—检测的作用规律可复现。
"""

from __future__ import annotations

import hashlib
import math
import random
from typing import Iterable

from .lm import CharNGramLM, _clean


def _seed(key: str, prev: str) -> int:
    return int(hashlib.sha256(f"{key}|{prev}".encode("utf-8")).hexdigest()[:16], 16)


class WatermarkScheme:
    def __init__(self, vocab: Iterable[str], key: str = "HE-HUANGXIN-202402140632",
                 gamma: float = 0.5, delta: float = 2.0):
        self.vocab = sorted(set(vocab))
        self.key = key
        self.gamma = gamma
        self.delta = delta
        self._cache: dict[str, set[str]] = {}

    def green(self, prev: str) -> set[str]:
        if prev not in self._cache:
            rng = random.Random(_seed(self.key, prev))
            idx = list(range(len(self.vocab)))
            rng.shuffle(idx)
            k = int(self.gamma * len(idx))
            self._cache[prev] = {self.vocab[i] for i in idx[:k]}
        return self._cache[prev]

    def biased(self, items: list[tuple[str, float]], prev: str,
               temperature: float = 1.0) -> list[tuple[str, float]]:
        g = self.green(prev)
        logits = []
        for c, p in items:
            logit = math.log(max(1e-12, p)) / temperature
            logit += self.delta if c in g else 0.0
            logits.append((c, logit))
        mx = max(v for _, v in logits)
        exps = [(c, math.exp(v - mx)) for c, v in logits]
        s = sum(v for _, v in exps)
        return [(c, v / s) for c, v in exps]

    def generate(self, lm: CharNGramLM, prompt: str, n_tokens: int,
                 rng: random.Random, top_k: int = 50,
                 temperature: float = 1.0) -> str:
        hist = _clean(prompt)
        out = []
        for _ in range(n_tokens):
            ctx = lm.context(hist)
            items = lm.topk(ctx, top_k)
            if not items:
                break
            prev = hist[-1] if hist else "^"
            biased = self.biased(items, prev, temperature)
            c = rng.choices([c for c, _ in biased],
                            weights=[w for _, w in biased], k=1)[0]
            out.append(c)
            hist += c
        return "".join(out)

    def detect(self, text: str) -> dict:
        s = _clean(text)
        T = len(s)
        if T == 0:
            return {"T": 0, "G": 0, "green_frac": 0.0, "z": 0.0, "verdict": False}
        G = 0
        for i, c in enumerate(s):
            prev = s[i - 1] if i > 0 else "^"
            if c in self.green(prev):
                G += 1
        z = (G - self.gamma * T) / math.sqrt(T * self.gamma * (1 - self.gamma) + 1e-12)
        # 单尾 p 值（正态近似）
        pval = 0.5 * math.erfc(z / math.sqrt(2))
        return {
            "T": T, "G": G, "green_frac": round(G / T, 4),
            "z": round(z, 4), "p_value": pval,
            "verdict": bool(z > 4.0),
        }
