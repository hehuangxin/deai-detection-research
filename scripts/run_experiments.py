"""主实验：检测器基线 / 去 AI 味规避对照 / 水印识别攻防。

用法： python scripts/run_experiments.py
输出： results/*.csv, results/*.json, results/experiment_log.md
"""

from __future__ import annotations

import csv
import json
import os
import platform
import random
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from deai.detectors import DETECTOR_NAMES, DETECTOR_INFO, DetectorSuite  # noqa: E402
from deai.lm import load_background  # noqa: E402
from deai.metrics import auc, best_threshold, confusion, describe  # noqa: E402
from deai.rewriters import ATTACKS, attack  # noqa: E402
from deai.watermark import WatermarkScheme  # noqa: E402

DATA = os.path.join(ROOT, "data")
RES = os.path.join(ROOT, "results")
os.makedirs(RES, exist_ok=True)


def jload(p):
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def write_csv(path, rows, fields):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main():
    corpus = jload(os.path.join(DATA, "corpus.json"))
    samples = corpus["samples"]
    wm_cfg = jload(os.path.join(DATA, "watermark_config.json"))
    cfg = wm_cfg["meta"]
    seed = cfg["seed"]
    bg = load_background(os.path.join(DATA, "background_corpus.txt"))

    suite = DetectorSuite(bg, seed=seed)
    suite.calibrate([s["text"] for s in samples])

    # ---------- 1. 全量打分 ----------
    rows = []
    for s in samples:
        sc = suite.scores(s["text"])
        row = {
            "id": s["id"], "topic": s["topic"], "group": s["group"],
            "strategy": s["strategy"], "source": s["source"],
            "char_len": len(s["text"]),
        }
        row.update({k: round(v, 5) for k, v in sc.items()})
        rows.append(row)
    fields = ["id", "topic", "group", "strategy", "source", "char_len"] + \
             [f"{k}_raw" for k in DETECTOR_NAMES if k != "ensemble"] + \
             [f"{k}_z" for k in DETECTOR_NAMES]
    write_csv(os.path.join(RES, "raw_scores.csv"), rows, fields)

    # ---------- 2. 检测器基线指标（human vs ai） ----------
    human = [s for s in samples if s["group"] == "human"]
    ai = [s for s in samples if s["group"] == "ai"]
    metrics = {}
    thresholds = {}
    for name in DETECTOR_NAMES:
        pos = [suite.z_scores(a["text"])[name] for a in ai]
        neg = [suite.z_scores(h["text"])[name] for h in human]
        thr = best_threshold(pos, neg)
        thresholds[name] = thr
        # AUC 用 z 分数（与各检测器的 raw 只差仿射变换，AUC 等价，便于复核）
        a = auc(pos, neg)
        metrics[name] = {
            "原理": DETECTOR_INFO[name],
            "auc": round(a, 4),
            "auc_best_direction": round(max(a, 1 - a), 4),
            "direction_flipped": bool(a < 0.5),
            "pos_z": describe(pos), "neg_z": describe(neg),
            "confusion": confusion(pos, neg, thr),
        }

    with open(os.path.join(RES, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump({"note": "阈值由 4 篇人写 + 4 篇 AI 标注样本按 Youden's J 校准，样本量小，仅供探索性比较；AUC 为 Mann-Whitney 估计。",
                   "thresholds": {k: round(v, 5) for k, v in thresholds.items()},
                   "per_detector": metrics}, f, ensure_ascii=False, indent=2)

    # ---------- 3. 去 AI 味规避对照实验 ----------
    groups = ["ai", "s1", "s2", "s3", "s4", "s5"]
    labels = {"ai": "S0 原始 AI", "s1": "S1 近义替换", "s2": "S2 句式重构",
              "s3": "S3 风格注入", "s4": "S4 回译式重述", "s5": "S5 人机混合"}
    ev_rows = []
    ev_summary = {}
    for g in groups:
        ss = [s for s in samples if s["group"] == g]
        for name in DETECTOR_NAMES:
            zs = [suite.z_scores(s["text"])[name] for s in ss]
            esc = sum(1 for z in zs if z <= thresholds[name]) / len(zs)
            ev_rows.append({
                "group": g, "strategy": labels[g], "detector": name,
                "n": len(zs), "mean_z": round(sum(zs) / len(zs), 4),
                "escape_rate": round(esc, 4),
                "threshold": round(thresholds[name], 4),
                "flagged_as_AI": int(len(zs) - sum(1 for z in zs if z <= thresholds[name])),
            })
        ev_summary[g] = {"label": labels[g], "n": len(ss)}
    base = {r["detector"]: r["mean_z"] for r in ev_rows if r["group"] == "ai"}
    for r in ev_rows:
        r["delta_vs_baseline"] = round(r["mean_z"] - base[r["detector"]], 4)
    write_csv(os.path.join(RES, "evasion_results.csv"), ev_rows,
              ["group", "strategy", "detector", "n", "mean_z",
               "delta_vs_baseline", "threshold", "flagged_as_AI", "escape_rate"])

    # ---------- 4. 水印识别攻防实验 ----------
    vocab = set("".join(bg) + "".join(s["text"] for s in samples))
    scheme = WatermarkScheme(vocab, key=cfg["key"], gamma=cfg["gamma"], delta=cfg["delta"])
    prompts = cfg["prompts"]
    human_texts = [h["text"] for h in human]
    wm_rows = []
    for i, prompt in enumerate(prompts):
        rng = random.Random(seed + i * 977)
        wm = scheme.generate(suite.lm3, prompt, cfg["generated_tokens"], rng,
                              top_k=cfg["top_k"], temperature=cfg["temperature"])
        for j, kind in enumerate(ATTACKS):
            arng = random.Random(seed + i * 10007 + j * 131)
            txt = attack(wm, kind, arng, lm=suite.lm2, scheme=scheme,
                         human_text=human_texts[i % len(human_texts)])
            d = scheme.detect(txt)
            wm_rows.append({
                "sample": f"W{i+1:02d}", "attack": kind,
                "T": d["T"], "G": d["G"], "green_frac": d["green_frac"],
                "z": d["z"], "p_value": f"{d['p_value']:.3e}",
                "verdict_z4": int(d["verdict"]),
                "ensemble_z": round(suite.z_scores(txt)["ensemble"], 4),
                "char_len": len(txt),
            })
    # 对照组：无水印文本（同一密钥检测）
    for s in human + ai:
        d = scheme.detect(s["text"])
        wm_rows.append({
            "sample": s["id"], "attack": "control_no_watermark",
            "T": d["T"], "G": d["G"], "green_frac": d["green_frac"],
            "z": d["z"], "p_value": f"{d['p_value']:.3e}",
            "verdict_z4": int(d["verdict"]),
            "ensemble_z": round(suite.z_scores(s["text"])["ensemble"], 4),
            "char_len": len(s["text"]),
        })
    write_csv(os.path.join(RES, "watermark_results.csv"), wm_rows,
              ["sample", "attack", "T", "G", "green_frac", "z", "p_value",
               "verdict_z4", "ensemble_z", "char_len"])

    # 水印攻击汇总
    wm_summary = {}
    for kind in ATTACKS:
        rs = [r for r in wm_rows if r["attack"] == kind]
        zs = [r["z"] for r in rs]
        wm_summary[kind] = {
            "n": len(rs), "mean_z": round(sum(zs) / len(zs), 4),
            "min_z": round(min(zs), 4), "max_z": round(max(zs), 4),
            "detect_rate": round(sum(r["verdict_z4"] for r in rs) / len(rs), 4),
            "mean_green_frac": round(sum(r["green_frac"] for r in rs) / len(rs), 4),
        }
    ctrl = [r for r in wm_rows if r["attack"] == "control_no_watermark"]
    wm_summary["control_no_watermark"] = {
        "n": len(ctrl), "mean_z": round(sum(r["z"] for r in ctrl) / len(ctrl), 4),
        "false_positive_rate": round(sum(r["verdict_z4"] for r in ctrl) / len(ctrl), 4),
    }

    with open(os.path.join(RES, "summary.json"), "w", encoding="utf-8") as f:
        json.dump({
            "n_samples": len(samples), "n_background_sentences": len(bg),
            "vocab_size": len(vocab), "detectors": DETECTOR_NAMES,
            "thresholds": {k: round(v, 5) for k, v in thresholds.items()},
            "evasion_baseline_z": {k: round(v, 4) for k, v in base.items()},
            "watermark_by_attack": wm_summary,
        }, f, ensure_ascii=False, indent=2)

    # ---------- 5. 运行日志 ----------
    with open(os.path.join(RES, "experiment_log.md"), "w", encoding="utf-8") as f:
        f.write(f"""# 实验运行日志

- 运行时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- Python：{platform.python_version()} / {platform.system()} {platform.release()}
- 依赖：仅标准库 + numpy + matplotlib（检测器本身零第三方依赖）
- 随机种子：{seed}
- 背景语料句数：{len(bg)}；词表规模（字符）：{len(vocab)}
- 测试样本：{len(samples)} 篇（人写 {len(human)} / 原始 AI {len(ai)} / 规避改写 20 / 人机混合计入其中）
- 检测器：{', '.join(DETECTOR_NAMES)}
- 水印：γ={cfg['gamma']}, δ={cfg['delta']}, h={cfg['context_width_h']}, 每篇生成 {cfg['generated_tokens']} 字符
- 水印攻击：{len(ATTACKS)} 种 × {len(prompts)} 篇 = {len(ATTACKS)*len(prompts)} 条记录；对照组 {len(ctrl)} 条
- 复现命令：`python scripts/run_all.py`

## 关键结果速览

| 检测器 | AUC | Youden 阈值(z) | 误报率 | 漏报率 |
| --- | --- | --- | --- | --- |
""" + "\n".join(
            f"| {n} | {metrics[n]['auc']:.3f} | {thresholds[n]:.3f} | "
            f"{metrics[n]['confusion']['FPR(误报率)']:.3f} | {metrics[n]['confusion']['FNR(漏报率)']:.3f} |"
            for n in DETECTOR_NAMES
        ) + f"""

水印基线（无攻击）平均 z = {wm_summary['none']['mean_z']:.3f}，检出率 {wm_summary['none']['detect_rate']:.0%}；
对照组误报率 {wm_summary['control_no_watermark']['false_positive_rate']:.0%}。

> 说明：本实验为原理性复现，数值仅供方法学比较，不代表任何生产级检测器的真实性能。
""")

    print(f"[OK] {len(rows)} 条样本打分 -> results/raw_scores.csv")
    print(f"[OK] {len(DETECTOR_NAMES)} 个检测器指标 -> results/metrics.json")
    print(f"[OK] {len(ev_rows)} 条规避对照 -> results/evasion_results.csv")
    print(f"[OK] {len(wm_rows)} 条水印攻防 -> results/watermark_results.csv")
    for n in DETECTOR_NAMES:
        print(f"  {n:12s} AUC={metrics[n]['auc']:.3f}  FPR={metrics[n]['confusion']['FPR(误报率)']:.2f}  FNR={metrics[n]['confusion']['FNR(漏报率)']:.2f}")
    print(f"  水印基线 z={wm_summary['none']['mean_z']:.2f}  检出率={wm_summary['none']['detect_rate']:.0%}")


if __name__ == "__main__":
    main()
