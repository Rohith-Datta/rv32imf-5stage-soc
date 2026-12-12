#!/usr/bin/env python3
"""Full board-level UART/clock-gating and trace-capture simulation runner."""

from pathlib import Path
import os
import subprocess

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)

SIM_DIR = ROOT / "build" / "sim"
SIM_DIR.mkdir(parents=True, exist_ok=True)

IV = os.environ.get("IVERILOG", "iverilog")
VVP = os.environ.get("VVP", "vvp")
FLAGS = ["-g2012", "-Irtl/include"]
if os.environ.get("IVERILOG_BASE"):
    FLAGS += ["-B", os.environ["IVERILOG_BASE"]]

FILES = sorted(map(str, Path("rtl").rglob("*.v"))) + sorted(map(str, Path("fpga/rtl").glob("*.v")))

for name in ["tb_board_verbose", "tb_board_full"]:
    out = SIM_DIR / f"{name}.vvp"
    subprocess.run([IV, *FLAGS, "-s", name, "-o", str(out), *FILES, f"tb/board/{name}.v"], check=True)
    with open(SIM_DIR / f"{name}.log", "w") as log:
        subprocess.run([VVP, str(out)], stdout=log, stderr=subprocess.STDOUT, check=True)
    print(f"[PASS] {name}", flush=True)
