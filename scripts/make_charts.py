"""依据 results/ 下的真实实验数据生成对比图表（英文标签，避免字体缺失）。

用法： python scripts/make_charts.py
"""

from __future__ import annotations

import csv
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from deai.detectors import DETECTOR_NAMES  # noqa: E402

RES = os.path.join(ROOT, "results")
OUT = os.path.join(ROOT, "charts")
os.makedirs(OUT, exist_ok=True)

plt.rcParams.update({
    "figure.dpi": 140, "savefig.dpi": 140, "font.size": 10,
    "axes.grid": True, "grid.alpha": 0.3, "axes.spines.top": False,
    "axes.spines.right": False, "font.family": "DejaVu Sans",
})
C_AI = "#c0392b"
C_HUMAN = "#2471a3"
C_ACC = "#8e44ad"
C_GREY = "#7f8c8d"


def read_csv(name):
    with open(os.path.join(RES, name), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def jload(name):
    with open(os.path.join(RES, name), encoding="utf-8") as f:
        return json.load(f)


def save(fig, name):
    p = os.path.join(OUT, name)
    fig.tight_layout()
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    print("[chart]", name)


def main():
    np.random.seed(2024021406)  # 固定箱线图抖动点位置，保证图表逐字节可复现
    m = jload("metrics.json")
    summ = jload("summary.json")
    scores = read_csv("raw_scores.csv")
    ev = read_csv("evasion_results.csv")
    wm = read_csv("watermark_results.csv")
    wstats = summ["watermark_by_attack"]

    # ---- 1. AUC ----
    a_theory = [m["per_detector"][d]["auc"] for d in DETECTOR_NAMES]
    a_best = [m["per_detector"][d]["auc_best_direction"] for d in DETECTOR_NAMES]
    x = np.arange(len(DETECTOR_NAMES))
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.bar(x - 0.2, a_theory, 0.4, label="AUC (theory direction)", color=C_AI)
    ax.bar(x + 0.2, a_best, 0.4, label="AUC (best direction, diagnostic)", color=C_GREY, alpha=0.75)
    ax.axhline(0.5, ls="--", color="black", lw=1.2, label="random (0.5)")
    for i, (a, b) in enumerate(zip(a_theory, a_best)):
        ax.text(i - 0.2, a + 0.02, f"{a:.2f}", ha="center", fontsize=8)
        ax.text(i + 0.2, b + 0.02, f"{b:.2f}", ha="center", fontsize=8, color=C_GREY)
    ax.set_xticks(x, DETECTOR_NAMES, rotation=15)
    ax.set_ylim(0, 1.12)
    ax.set_ylabel("ROC-AUC (4 human vs 4 AI)")
    ax.set_title("Detector separation: theoretical vs best-direction AUC")
    ax.legend(fontsize=8, loc="upper left")
    save(fig, "fig1_detector_auc.png")

    # ---- 2. 分数分布 ----
    fig, axes = plt.subplots(2, 3, figsize=(10, 6))
    for ax, d in zip(axes.ravel(), DETECTOR_NAMES):
        h = [float(r[f"{d}_z"]) for r in scores if r["group"] == "human"]
        a = [float(r[f"{d}_z"]) for r in scores if r["group"] == "ai"]
        bp = ax.boxplot([h, a], tick_labels=["human", "AI"], patch_artist=True, widths=0.5)
        for patch, c in zip(bp["boxes"], [C_HUMAN, C_AI]):
            patch.set_facecolor(c)
            patch.set_alpha(0.45)
        ax.scatter(np.random.normal(1, 0.04, len(h)), h, s=18, color=C_HUMAN, zorder=3)
        ax.scatter(np.random.normal(2, 0.04, len(a)), a, s=18, color=C_AI, zorder=3)
        ax.axhline(m["thresholds"][d], ls="--", color="black", lw=1, label="Youden thr")
        ax.set_title(f"{d}  (AUC={m['per_detector'][d]['auc']:.2f})", fontsize=10)
        ax.set_ylabel("z-score")
    axes[0, 0].legend(fontsize=7)
    fig.suptitle("Score distributions: human vs AI (z-scores, dashed = calibrated threshold)", y=1.01)
    save(fig, "fig2_score_distributions.png")

    # ---- 3. 误报 / 漏报 ----
    fpr = [m["per_detector"][d]["confusion"]["FPR(误报率)"] for d in DETECTOR_NAMES]
    fnr = [m["per_detector"][d]["confusion"]["FNR(漏报率)"] for d in DETECTOR_NAMES]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.bar(x - 0.2, fpr, 0.4, color="#e67e22", label="FPR (human flagged as AI)")
    ax.bar(x + 0.2, fnr, 0.4, color="#16a085", label="FNR (AI missed)")
    for i, (a, b) in enumerate(zip(fpr, fnr)):
        ax.text(i - 0.2, a + 0.02, f"{a:.2f}", ha="center", fontsize=8)
        ax.text(i + 0.2, b + 0.02, f"{b:.2f}", ha="center", fontsize=8)
    ax.set_xticks(x, DETECTOR_NAMES, rotation=15)
    ax.set_ylim(0, 1.15)
    ax.set_ylabel("rate")
    ax.set_title("False positives and false negatives at Youden-calibrated thresholds")
    ax.legend(fontsize=8)
    save(fig, "fig3_fpr_fnr.png")

    # ---- 4. 规避逃逸率热力图 ----
    order = ["ai", "s1", "s2", "s3", "s4", "s5"]
    lab = {"ai": "S0 raw AI", "s1": "S1 synonym", "s2": "S2 restructure",
           "s3": "S3 style inject", "s4": "S4 paraphrase", "s5": "S5 hybrid"}
    mat = np.array([[float(next(r for r in ev if r["group"] == g and r["detector"] == d)["escape_rate"])
                     for d in DETECTOR_NAMES] for g in order])
    fig, ax = plt.subplots(figsize=(8.4, 4.6))
    im = ax.imshow(mat, cmap="RdYlGn_r", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(len(DETECTOR_NAMES)), DETECTOR_NAMES, rotation=15)
    ax.set_yticks(range(len(order)), [lab[g] for g in order])
    for i in range(len(order)):
        for j in range(len(DETECTOR_NAMES)):
            ax.text(j, i, f"{mat[i, j]:.2f}", ha="center", va="center",
                    fontsize=9, color="black" if 0.25 < mat[i, j] < 0.85 else "white")
    fig.colorbar(im, ax=ax, label="escape rate (score <= threshold)", shrink=0.85)
    ax.set_title("Evasion success rate: rewrite strategy x detector")
    ax.grid(False)
    save(fig, "fig4_evasion_heatmap.png")

    # ---- 5. 规避分数漂移 ----
    ens = [float(next(r for r in ev if r["group"] == g and r["detector"] == "ensemble")["mean_z"])
           for g in order]
    esc = [float(np.mean([float(next(r for r in ev if r["group"] == g and r["detector"] == d)["escape_rate"])
                           for d in DETECTOR_NAMES])) for g in order]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.plot(range(len(order)), ens, "-o", color=C_ACC, lw=2, label="mean ensemble z")
    ax.axhline(m["thresholds"]["ensemble"], ls="--", color="black", lw=1,
               label="ensemble threshold")
    ax.set_xticks(range(len(order)), [lab[g] for g in order], rotation=12)
    ax.set_ylabel("mean ensemble z-score")
    ax2 = ax.twinx()
    ax2.bar(range(len(order)), esc, alpha=0.22, color=C_AI, label="mean escape rate")
    ax2.set_ylim(0, 1.1)
    ax2.set_ylabel("mean escape rate")
    ax.set_title("Effect of 'de-AI' rewriting on detector scores and escape rate")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize=8, loc="upper left")
    ax2.grid(False)
    save(fig, "fig5_evasion_shift.png")

    # ---- 6. 水印 z 值 ----
    atks = [a["id"] for a in json.load(open(os.path.join(ROOT, "data", "watermark_config.json"),
                                            encoding="utf-8"))["attacks"]]
    zs = [wstats[k]["mean_z"] for k in atks]
    rates = [wstats[k]["detect_rate"] for k in atks]
    fig, ax = plt.subplots(figsize=(10.5, 4.6))
    colors = [C_AI if r >= 0.5 else "#f39c12" if r > 0 else C_GREY for r in rates]
    ax.bar(range(len(atks)), zs, color=colors)
    ax.axhline(4.0, ls="--", color="black", lw=1.4, label="z=4 decision threshold")
    for i, (z, r) in enumerate(zip(zs, rates)):
        ax.text(i, z + 0.25, f"{z:.1f}\n{int(r*100)}%", ha="center", fontsize=7.5)
    ax.set_xticks(range(len(atks)), atks, rotation=40, ha="right", fontsize=8.5)
    ax.set_ylabel("mean z-statistic (4 samples)")
    ax.set_title("Watermark z-statistic under evasion attacks (label: mean z / detection rate)")
    ax.legend(fontsize=8)
    save(fig, "fig6_watermark_z.png")

    # ---- 7. 水印攻击权衡曲线 ----
    sub = ["none", "substitute_10", "substitute_20", "substitute_30", "substitute_50"]
    xs = [0, 10, 20, 30, 50]
    zsub = [wstats[k]["mean_z"] for k in sub]
    gf = [wstats[k]["mean_green_frac"] for k in sub]
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    ax.plot(xs, zsub, "-o", color=C_AI, lw=2, label="mean z")
    ax.axhline(4.0, ls="--", color="black", lw=1.2, label="z=4 threshold")
    ax.set_xlabel("substitution rate (%)")
    ax.set_ylabel("mean z-statistic")
    ax2 = ax.twinx()
    ax2.plot(xs, gf, "-s", color=C_HUMAN, lw=1.8, label="green token fraction")
    ax2.set_ylabel("green token fraction")
    ax2.grid(False)
    ax.set_title("Watermark robustness vs substitution strength")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize=8, loc="lower left")
    save(fig, "fig7_watermark_tradeoff.png")

    # ---- 8. 水印攻击对统计检测器的交叉影响 ----
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ez = [float(np.mean([float(r["ensemble_z"]) for r in wm if r["attack"] == k]))
          for k in atks]
    ax.plot(range(len(atks)), ez, "-o", color=C_ACC, lw=1.8)
    ax.axhline(0, ls=":", color=C_GREY)
    ax.set_xticks(range(len(atks)), atks, rotation=40, ha="right", fontsize=8.5)
    ax.set_ylabel("mean ensemble z (AI-likeness)")
    ax.set_title("Cross-effect: watermark attacks on statistical AI-detector score")
    save(fig, "fig8_watermark_cross_effect.png")

    # ---- HTML 汇总页 ----
    imgs = ["fig1_detector_auc.png", "fig2_score_distributions.png", "fig3_fpr_fnr.png",
            "fig4_evasion_heatmap.png", "fig5_evasion_shift.png", "fig6_watermark_z.png",
            "fig7_watermark_tradeoff.png", "fig8_watermark_cross_effect.png"]
    html = ["<!doctype html><html lang='zh-CN'><meta charset='utf-8'>",
            "<title>去 AI 味：检测攻防实验图表</title>",
            "<style>body{font-family:system-ui,'Microsoft YaHei',sans-serif;max-width:1100px;margin:32px auto;padding:0 20px;color:#222}"
            "h1{font-size:24px}h2{font-size:17px;margin-top:36px;border-left:4px solid #c0392b;padding-left:10px}"
            "img{width:100%;border:1px solid #e5e5e5;border-radius:8px;margin:10px 0}"
            "p{color:#555;font-size:14px}code{background:#f3f3f3;padding:2px 5px;border-radius:3px}</style>",
            "<h1>文本 AI 检测 · 去 AI 味攻防实验图表</h1>",
            "<p>全部数据由 <code>scripts/run_experiments.py</code> 真实运行产出，图表由 "
            "<code>scripts/make_charts.py</code> 生成。学号 202402140632 贺黄鑫 网安2401班。</p>"]
    for i, im in enumerate(imgs):
        html.append(f"<h2>图 {i+1}. {im.replace('fig'+str(i+1)+'_','').replace('.png','').replace('_',' ')}</h2>")
        html.append(f"<img src='{im}' alt='{im}'>")
    html.append("<p>说明：本页仅为实验图表汇总，方法、边界与伦理讨论见 docs/ 目录。</p></html>")
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
        f.write("\n".join(html))
    print("[chart] index.html")


if __name__ == "__main__":
    main()
