"""五类开源检测器原理的轻量复现 + 集成检测器。

约定：所有 detector 的 raw 分数均统一为「越大越像 AI」，便于直接比较 AUC。

复现映射（严格标注为原理性复现，非生产实现）：
  ppl           <- GPTZero 的 perplexity 分量 (Tian 2023)
  burstiness    <- GPTZero 的 burstiness 分量 (Tian 2023)
  gltr          <- GLTR 的 Top-k 词排名直方图 (Gehrmann et al. 2019)
  detectgpt     <- DetectGPT 的概率曲率 / 扰动差异 (Mitchell et al. 2023)
  binoculars    <- Binoculars 的跨困惑度比值 (Hans et al. 2024)
  ensemble      <- 上述五者在语料上 z-score 标准化后的等权平均
"""

from __future__ import annotations

import random
import statistics

from .lm import PAD, CharNGramLM, _clean
from .features import split_sentences

DETECTOR_NAMES = ["ppl", "burstiness", "gltr", "detectgpt", "binoculars", "ensemble"]

DETECTOR_INFO = {
    "ppl": "困惑度（GPTZero 分量）",
    "burstiness": "句级困惑度突发性（GPTZero 分量）",
    "gltr": "Top-10 词排名占比（GLTR）",
    "detectgpt": "扰动曲率（DetectGPT）",
    "binoculars": "跨困惑度比值取负（Binoculars）",
    "ensemble": "五检测器 z-score 等权集成",
}


def _sent_log_ppl(lm: CharNGramLM, text: str) -> list[float]:
    return [lm.log_ppl(s) for s in split_sentences(text) if _clean(s)]


class DetectorSuite:
    def __init__(self, background_texts: list[str], seed: int = 202402140632):
        self.lm3 = CharNGramLM(background_texts, n=3, alpha=0.1)
        self.lm2 = CharNGramLM(background_texts, n=2, alpha=0.1)
        self.seed = seed
        self._calib: dict[str, tuple[float, float]] = {}

    # ---------------- 单个检测器 ----------------
    def d_ppl(self, text: str) -> float:
        """-log(PPL)：困惑度越低越像 AI。"""
        return -self.lm3.log_ppl(text)

    def d_burstiness(self, text: str) -> float:
        """句级 log-PPL 变异系数取负：越均匀越像 AI。"""
        vals = _sent_log_ppl(self.lm3, text)
        if len(vals) < 2:
            return 0.0
        m = statistics.mean(vals)
        return -(statistics.pstdev(vals) / max(1e-9, abs(m)))

    def d_gltr(self, text: str) -> float:
        """Top-10 排名 token 占比：生成式文本更偏好高概率词。"""
        s = _clean(text)
        padded = PAD * 2 + s
        ranks = [self.lm3.rank(padded[i], padded[i - 2 : i])
                for i in range(2, len(padded))]
        if not ranks:
            return 0.0
        return sum(1 for r in ranks if r <= 10) / len(ranks)

    def _perturb(self, text: str, rng: random.Random, frac: float = 0.12) -> str:
        """用较弱的 bigram 模型做 mask-and-infill 近似（DetectGPT 用 T5 填空）。"""
        s = _clean(text)
        k = max(1, int(len(s) * frac))
        idxs = rng.sample(range(len(s)), k)
        out = list(s)
        for i in idxs:
            ctx = self.lm2.context(s, i)
            out[i] = self.lm2.sample(ctx, rng, top_k=30, temperature=1.2)
        return "".join(out)

    def d_detectgpt(self, text: str, n_pert: int = 20) -> float:
        """归一化扰动差异：AI 文本位于对数概率的局部极大（曲率为正）。"""
        rng = random.Random(self.seed + len(text) * 7 + sum(map(ord, text[:8])))
        ll_x = self.lm3.loglikelihood(text)
        lls = [self.lm3.loglikelihood(self._perturb(text, rng))
               for _ in range(n_pert)]
        sd = statistics.pstdev(lls)
        return (ll_x - statistics.mean(lls)) / max(1e-6, sd)

    def d_binoculars(self, text: str) -> float:
        """-B(x)，B = log PPL_performer / X-PPL_{performer,observer}；低 B 对应机器文本。

        performer = bigram，observer = trigram；X-PPL 用 performer top-50 分布近似。
        """
        log_ppl_p = self.lm2.log_ppl(text)
        x_ce = self.lm2.cross_entropy_under(text, self.lm3, top_k=50)
        # log(PPL_performer) 与 X-PPL 的对数形式之比值即 B(x)
        b = log_ppl_p / max(1e-6, x_ce)
        return -b

    # ---------------- 批量与集成 ----------------
    def raw_all(self, text: str) -> dict[str, float]:
        return {
            "ppl": self.d_ppl(text),
            "burstiness": self.d_burstiness(text),
            "gltr": self.d_gltr(text),
            "detectgpt": self.d_detectgpt(text),
            "binoculars": self.d_binoculars(text),
        }

    def calibrate(self, texts: list[str]) -> None:
        """用全部无标签语料估计每个检测器的均值与标准差（仅用于标准化，不使用标签）。"""
        cols = {k: [] for k in DETECTOR_NAMES if k != "ensemble"}
        for t in texts:
            for k, v in self.raw_all(t).items():
                cols[k].append(v)
        self._calib = {k: (statistics.mean(v), max(1e-9, statistics.pstdev(v)))
                       for k, v in cols.items()}

    def z_scores(self, text: str) -> dict[str, float]:
        raw = self.raw_all(text)
        z = {k: (v - self._calib[k][0]) / self._calib[k][1] for k, v in raw.items()}
        z["ensemble"] = statistics.mean(z.values())
        return z

    def scores(self, text: str) -> dict[str, float]:
        """返回 raw 与 z 两套分数：raw 用于 AUC，z 用于集成与可视化。"""
        raw = self.raw_all(text)
        z = self.z_scores(text)
        out = {f"{k}_raw": v for k, v in raw.items()}
        out.update({f"{k}_z": v for k, v in z.items()})
        return out

    def detect(self, text: str, thresholds: dict[str, float]) -> dict[str, int]:
        z = self.z_scores(text)
        return {k: int(z[k] > thresholds[k]) for k in DETECTOR_NAMES}
