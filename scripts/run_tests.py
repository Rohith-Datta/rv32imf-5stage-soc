#!/usr/bin/env python3
"""Master RTL simulation and host verification regression runner."""

from pathlib import Path
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)

SIM_DIR = ROOT / "build" / "sim"
SIM_DIR.mkdir(parents=True, exist_ok=True)

IV = os.environ.get("IVERILOG", "iverilog")
VVP = os.environ.get("VVP", "vvp")
FLAGS = ["-g2012", "-Irtl/include"]
if os.environ.get("IVERILOG_BASE"):
    FLAGS += ["-B", os.environ["IVERILOG_BASE"]]

CORE = sorted(map(str, Path("rtl").rglob("*.v")))
ARITH = sorted(map(str, Path("rtl/arith").glob("*.v")))
FPGA_RTL = sorted(map(str, Path("fpga/rtl").glob("*.v")))

TESTS = [
    ("tb_bp_bypass",          ["rtl/stages/fetch_stage.v", "rtl/branch/btb_branch_pred.v", "tb/unit/tb_bp_bypass.v"], "."),
    ("tb_integrated_core",    CORE + ["tb/core/memory_model.v", "tb/core/tb_integrated_core.v"], "tb/core"),
    ("tb_fpu_edges",          ["rtl/arith/fpu_single_core.v", "tb/unit/tb_fpu_edges.v"], "."),
    ("tb_fpu_vectors",        ["rtl/arith/fpu_single_core.v", "tb/unit/tb_fpu_vectors.v"], "."),
    ("tb_pack_equivalence",   ["rtl/arith/fpu_single_core.v", "tb/unit/tb_pack_equivalence.v"], "."),
    ("tb_zbb_observer",       CORE + ["tb/unit/tb_zbb_observer.v"], "."),
    ("tb_alu_audit",          ["rtl/arith/alu_zbb.v", "tb/unit/tb_alu_audit.v"], "."),
    ("tb_integer_edges",      ARITH + ["tb/unit/tb_integer_edges.v"], "."),
    ("tb_cache_bypass_store", ["rtl/cache/dcache_controller.v", "tb/unit/tb_cache_bypass_store.v"], "."),
    ("tb_cache_toggle",       ["rtl/cache/dcache_controller.v", "tb/unit/tb_cache_toggle.v"], "."),
    ("tb_cache_latency",      ["rtl/cache/dcache_controller.v", "rtl/cache/icache_controller.v", "tb/unit/tb_cache_latency.v"], "."),
    ("tb_trace_transport",    ["fpga/rtl/uart_tx.v", "fpga/rtl/uart_trace_transport.v", "tb/board/tb_trace_transport.v"], "."),
    ("tb_uart",               ["fpga/rtl/uart_tx.v", "tb/board/tb_uart.v"], "."),
    ("tb_display",            ["fpga/rtl/nexys_a7_io_controller.v", "tb/board/tb_display.v"], "."),
]

for name, files, cwd in TESTS:
    out = SIM_DIR / f"{name}.vvp"
    subprocess.run([IV, *FLAGS, "-s", name, "-o", str(out), *files], check=True)
    with open(SIM_DIR / f"{name}.log", "w") as log:
        subprocess.run([VVP, str(out)], cwd=cwd, stdout=log, stderr=subprocess.STDOUT, check=True)
    print(f"[PASS] {name}", flush=True)

subprocess.run([sys.executable, "tb/host/test_dashboard.py"], check=True)
print("[PASS] test_dashboard (29 host tests)", flush=True)

subprocess.run([IV, *FLAGS, "-s", "nexys_a7_top", "-o", str(SIM_DIR / "board.vvp"), *CORE, *FPGA_RTL], check=True)
print("[PASS] nexys_a7_top elaboration", flush=True)

subprocess.run([IV, *FLAGS, "-s", "tb_firmware", "-o", str(SIM_DIR / "firmware.vvp"), *CORE, "tb/board/tb_firmware.v"], check=True)
print("[PASS] tb_firmware build", flush=True)
