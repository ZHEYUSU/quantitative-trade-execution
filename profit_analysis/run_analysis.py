"""Run all analysis steps and write the results, figures and report into output/."""

from pathlib import Path
import os
import subprocess
import sys

folder = Path(__file__).resolve().parent
os.environ.setdefault("MPLBACKEND", "Agg")  # Save figures without opening many windows.

for script in ["prepare_orders.py", "build_features.py", "analyze_performance.py", "regression_analysis.py", "write_report.py"]:
    print(f"\nRunning {script}", flush=True)
    subprocess.run([sys.executable, "-B", str(folder / script)], check=True)

print(f"\nFinished. Open {folder / 'output' / 'report.html'}")
