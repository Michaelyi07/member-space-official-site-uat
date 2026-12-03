#!/usr/bin/env python3
"""一键编排：矩阵 28 格 → 慢网 14 行 → 表单 8 项 → 汇总 CSV/XLSX。
产物已随包提交；本脚本用于复现。运行：python e2e/run_all.py
"""
import pathlib
import runpy
import sys

HERE = pathlib.Path(__file__).resolve().parent

STEPS = ["run_matrix.py", "run_slow3g.py", "run_forms.py", "build_artifacts.py"]

for step in STEPS:
    print(f"=== {step} ===", flush=True)
    runpy.run_path(str(HERE / step), run_name="__main__")
print("all steps done")
