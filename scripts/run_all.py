"""一键复现：实验 -> 图表。用法： python scripts/run_all.py"""

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

for s in ("run_experiments.py", "make_charts.py"):
    p = os.path.join(ROOT, "scripts", s)
    print(f"\n>>> {s}")
    r = subprocess.run([sys.executable, p], cwd=ROOT)
    if r.returncode != 0:
        sys.exit(r.returncode)
print("\n全部完成：results/ 与 charts/ 已更新。")
