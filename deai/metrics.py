"""评估指标：AUC、Youden's J 阈值、混淆矩阵派生量。"""

from __future__ import annotations

import statistics
from typing import Iterable


def auc(pos: Iterable[float], neg: Iterable[float]) -> float:
    """Mann-Whitney U 形式的 ROC-AUC，平局计 0.5。pos = AI 样本分数。"""
    p, n = list(pos), list(neg)
    if not p or not n:
        return float("nan")
    total = 0.0
    for x in p:
        for y in n:
            total += 1.0 if x > y else (0.5 if x == y else 0.0)
    return total / (len(p) * len(n))


def best_threshold(pos: list[float], neg: list[float]) -> float:
    """在标注集上按 Youden's J (TPR-FPR) 最大选取阈值；仅作探索性校准。"""
    vals = sorted(set(pos + neg))
    cands = ([vals[0] - 1.0] +
             [(vals[i] + vals[i + 1]) / 2 for i in range(len(vals) - 1)] +
             [vals[-1] + 1.0])
    best, bt = -1e9, 0.0
    for t in cands:
        j = (sum(1 for x in pos if x > t) / len(pos)
             - sum(1 for x in neg if x > t) / len(neg))
        if j > best:
            best, bt = j, t
    return bt


def confusion(pos: list[float], neg: list[float], thr: float) -> dict:
    """pos=AI(标签1), neg=人写(标签0), score>thr 判为 AI。"""
    tp = sum(1 for x in pos if x > thr)
    fn = len(pos) - tp
    fp = sum(1 for x in neg if x > thr)
    tn = len(neg) - fp
    tpr = tp / max(1, tp + fn)
    fpr = fp / max(1, fp + tn)
    fnr = fn / max(1, tp + fn)
    prec = tp / max(1, tp + fp)
    f1 = 2 * prec * tpr / max(1e-9, prec + tpr)
    return {
        "threshold": thr, "TP": tp, "FP": fp, "TN": tn, "FN": fn,
        "TPR": round(tpr, 4), "FPR(误报率)": round(fpr, 4),
        "FNR(漏报率)": round(fnr, 4), "accuracy": round((tp + tn) / max(1, len(pos) + len(neg)), 4),
        "precision": round(prec, 4), "F1": round(f1, 4),
    }


def describe(values: list[float]) -> dict:
    return {
        "n": len(values),
        "mean": round(statistics.mean(values), 4),
        "std": round(statistics.pstdev(values), 4) if len(values) > 1 else 0.0,
        "min": round(min(values), 4), "max": round(max(values), 4),
    }
