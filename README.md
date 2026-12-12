# RV32IMF + Zbb 5-Stage Pipelined RISC-V SoC

<p align="left">
  <img src="https://img.shields.io/badge/ISA-RV32IMF%20%2B%20Zbb%20%2B%20Zicsr-0f172a?style=flat-square" alt="ISA">
  <img src="https://img.shields.io/badge/FPGA-Xilinx%20Artix--7%20(XC7A100T)-1d4ed8?style=flat-square" alt="FPGA">
  <img src="https://img.shields.io/badge/Timing-40%20MHz%20Closed%20(%2B0.433%20ns%20WNS)-15803d?style=flat-square" alt="Timing">
  <img src="https://img.shields.io/badge/RTL-Synthesizable%20Verilog-b45309?style=flat-square" alt="RTL">
  <img src="https://img.shields.io/badge/Verification-14%20RTL%20%2B%2029%20Host%20Suites-6d28d9?style=flat-square" alt="Verification">
  <img src="https://img.shields.io/badge/License-MIT-334155?style=flat-square" alt="License">
</p>

A synthesizable **5-stage pipelined RISC-V processor core (`RV32IMF_Zicsr_Zbb`)** and complete **FPGA SoC** targeting the **Digilent Nexys A7-100T (Artix-7)**, featuring split direct-mapped L1 caches, a 32-entry Branch Target Buffer, single-precision IEEE-754 FPU, hardware cycle-accurate UART trace engine, bare-metal avionics telemetry firmware, and a real-time Python verification dashboard.

![RV32IMF+Zbb 5-Stage Processor Architecture](docs/architecture.svg)

---

## Highlights

- **Full-System 5-Stage Pipeline (`IF → ID → EX → MEM → WB`)**: Dual-distance RAW forwarding (`EX/MEM` and `MEM/WB`), load-use interlocks, multi-cycle accelerator stalls, and branch misprediction flush recovery.
- **Rich ISA Extensions**: Base `RV32I`, `RV32M` (DSP48E1 / Radix-4 Booth multiplier & 32-cycle Radix-2 restoring divider), `RV32F` (IEEE-754 single-precision `FADD.S`, `FSUB.S`, `FMUL.S`, `FDIV.S` with dedicated `f0–f31` register file and RNE rounding), `Zbb` bit-manipulation (`CLZ`, `CTZ`, `CPOP`, `MIN/MAX`, `ROL/ROR`, `REV8`, `ANDN/ORN/XNOR`), and `Zicsr` 64-bit hardware performance counters.
- **Split L1 Cache Hierarchy + Shared Bus Arbiter**: 2 KB direct-mapped L1 I-Cache and 2 KB direct-mapped L1 D-Cache with single-cycle hit latency, 9-cycle burst refill FSM, runtime cache bypass mode, and bypass-store invalidation coherency.
- **Timing-Closed on Artix-7 at 40 MHz**: Routed in Vivado (`xc7a100tcsg324-1`) with **+0.433 ns setup WNS**, **+0.020 ns hold WHS**, **0 failing endpoints** across 47,944 paths, and **0 latches** (`22.14%` LUTs, `10.75%` FFs, `16` BRAMs, `6` DSP48E1 slices).
- **Hardware-in-the-Loop Observability**: Cycle-accurate UART trace transport (`uart_trace_transport.v`) freezes the core clock during serial transmission for lossless cycle capture, paired with a live Python/CustomTkinter dashboard that validates every packet against an independent software golden model.

---

## Microarchitecture Summary

| Subsystem | Implementation Details |
| :--- | :--- |
| **Pipeline & Hazards** | 5-stage synchronous pipeline (`IF`, `ID`, `EX`, `MEM`, `WB`); 6-bit unified integer/FP register addressing (`x0–x31`, `f0–f31`); dual-distance forwarding & centralized stall/flush controller |
| **Branch Prediction** | 32-entry direct-mapped Branch Target Buffer (BTB) with runtime bypass toggle (`SW9`) for live A/B IPC benchmarking |
| **Integer Math (`RV32M` + `Zbb`)** | Configurable DSP48E1 / Radix-4 Booth multiplier; 32-cycle Radix-2 restoring divider; single-cycle Zbb ALU (`CLZ`, `CTZ`, `CPOP`, `MIN/MAX/MINU/MAXU`, `ROL/ROR`, `REV8`, `ORC.B`, `ANDN/ORN/XNOR`) |
| **Floating-Point (`RV32F`)** | Single-precision IEEE-754 FPU (`FADD.S`, `FSUB.S`, `FMUL.S`, `FDIV.S`) with RNE rounding, NaN/Inf/`-0.0` handling, `FFLAGS`/`FRM`/`FCSR` CSRs, and 6-level binary-search result normalizer |
| **Memory Hierarchy** | 2 KB L1 I-Cache + 2 KB L1 D-Cache (128 lines × 16 B, 1-cycle hit, 9-cycle cold miss penalty) over a 64 KiB unified synchronous BRAM with shared bus arbiter |
| **Performance Counters (`Zicsr`)** | 64-bit `cycle` (`0xC00`/`0xC80`), `instret` (`0xC02`/`0xC82`), D/I-cache hit & miss counters (`0xC03`, `0xC04`, `0xC09`, `0xC0A`), pipeline stalls (`0xC05`), total/mispredicted branches (`0xC07`/`0xC06`), and WB snapshot (`0xC08`) |

---

## Measured Performance & Benchmarks

### Branch Prediction Impact (Avionics EMA Firmware Workload)

Measured directly via hardware `cycle` and `instret` CSRs across the complete bare-metal workload (57 startup self-tests + 100 telemetry packets, excluding UART clock-gating pauses):

| Workload | BTB Prediction | Active Cycles | Retired Instructions | Measured IPC | Speedup |
| :--- | :---: | ---: | ---: | ---: | ---: |
| **Flight EMA** (`0x2032` vs `0x2232`) | **ON** | 287,423 | 243,649 | **0.848** | **+22.9% IPC** |
| **Flight EMA** (`0x2032` vs `0x2232`) | BYPASS | 353,185 | 243,649 | 0.690 | baseline |
| **Profiler Board/UART** (`0x6032` vs `0x6232`) | **ON** | 288,068 | 243,929 | **0.847** | **-65,762 cycles** |
| **Profiler Board/UART** (`0x6032` vs `0x6232`) | BYPASS | 353,830 | 243,929 | 0.689 | baseline |

### Hardware Execution Latencies (CSR Profiler Windows)

| Operation | Measured Latency (Cycles) | Notes |
| :--- | ---: | :--- |
| `Zbb REV8` | 1 | Single-cycle combinational bit-manipulation ALU |
| L1 D-Cache Hit | 1 | Direct-mapped 16-byte line service |
| L1 D-Cache Cold Miss Penalty | 9 | 4-word burst refill + 1 service cycle (10 cycles occupancy) |
| `FMUL.S` (IEEE-754) | 4 | Pipelined mantissa multiply + binary-search RNE packer |
| `FDIV.S` (IEEE-754) | 15 | Iterative floating-point division + RNE rounding |
| `DIV` / `REM` (RV32M) | 32 | Radix-2 restoring integer divider |

---

## FPGA Implementation (Xilinx Artix-7 `xc7a100tcsg324-1`)

Routed post-implementation results from Vivado (`fpga/reports/timing_summary_40mhz.rpt`, `fpga/reports/utilization_40mhz.rpt`, `fpga/reports/drc_40mhz.rpt`):

| Metric | Routed Result | Available / Target | Utilization / Status |
| :--- | ---: | ---: | :---: |
| **System Clock (MMCM)** | 40.0 MHz | 25.0 ns period | **Timing Closed** |
| **Worst Negative Slack (Setup WNS)** | **+0.433 ns** | ≥ 0.000 ns | **0 / 47,944 failing** |
| **Worst Hold Slack (Hold WHS)** | **+0.020 ns** | ≥ 0.000 ns | **0 / 47,944 failing** |
| **Slice LUTs** | 14,037 | 63,400 | 22.14% |
| **Slice Registers (Flip-Flops)** | 13,627 | 126,800 | 10.75% (**0 latches**) |
| **Block RAM (RAMB36E1)** | 16 | 135 | 11.85% |
| **DSP48E1 Slices** | 6 | 240 | 2.50% |
| **Routed DRC Errors** | 0 | 0 | **PASS** |

---

## Verification Suite

The repository includes an automated RTL and host verification harness:

- **14 Directed & Differential RTL Regressions** (`make sim`):
  - Full core integration (`tb_integrated_core`)
  - 1,920+ directed ALU & Zbb corner-case audit (`tb_alu_audit`)
  - 2,784 differential IEEE-754 FPU test vectors (`tb_fpu_vectors`) + edge cases (`tb_fpu_edges`)
  - 20,000 randomized FPU result-packer equivalence vectors (`tb_pack_equivalence`)
  - RV32M integer edge cases, BTB bypass, Zbb retirement observer, L1 cache latency/bypass/coherency, UART trace transport, and 7-segment display controller
- **Multi-Mode Firmware & Board Regressions** (`make board-sim`, `make modes`):
  - 57 on-chip hardware self-tests + 100 avionics telemetry packets verified bit-for-bit against the Python `HostGoldenModel` across flight, cache-bypass, latency-profiler, cache-conflict stress, and 11 diagnostic corner-case modes
- **29 Host Dashboard Unit Tests** (`tb/host/test_dashboard.py`): Protocol parsing, golden EMA/IEEE-754/Zbb verification, and A/B BTB comparison logic.

---

## Repository Structure

```text
rv32imf-5stage-soc/
├── rtl/                 # Synthesizable RV32IMF+Zbb processor RTL (core, stages, arith, cache, branch, csr, hazard)
├── fpga/                # Nexys A7-100T SoC wrapper, UART hardware tracer, XDC constraints, Vivado script & 40 MHz reports
├── firmware/            # Bare-metal RV32IMF+Zbb avionics EMA, latency profiler & 57-check self-test firmware
├── tb/                  # Directed/differential RTL testbenches (core, unit, board) & Python host verification scripts
├── dashboard/           # Live CustomTkinter + Matplotlib UART telemetry & pipeline trace dashboard
├── scripts/             # Regression runners, binary-to-mem converter, ALU test generator & Yosys lint scripts
├── docs/                # Architecture diagram (SVG), microarchitecture specification & FPGA timing closure notes
├── Makefile             # Unified build, simulation, synthesis & dashboard entry points
└── requirements.txt     # Host Python dependencies
```

---

## Quick Start

### Prerequisites
- **RTL Simulation**: Icarus Verilog (`iverilog` / `vvp`)
- **Host Dashboard & Scripts**: Python 3.10+ (`pip install -r requirements.txt`)
- **Firmware Rebuild (optional — prebuilt `avionics_demo.mem` included)**: `riscv64-unknown-elf-gcc` / `binutils`
- **FPGA Synthesis (optional)**: AMD/Xilinx Vivado (tested with 2025.2)

### Run Simulations & Verification
```bash
# 1. Run all 14 RTL unit/core regressions + 29 host tests + board elaboration
make sim

# 2. Run full board-level UART/clock-gating & cycle-trace simulations
make board-sim

# 3. Run multi-mode firmware regression against the Python golden model
make modes

# 4. (Optional) Structural RTL lint with Yosys
make lint
```

### Build Firmware & FPGA Bitstream
```bash
# Rebuild bare-metal RV32IMF+Zbb firmware image
make firmware

# Synthesize, route, verify timing closure, and generate bitstream at 40 MHz
make vivado FREQ=40
```

### Launch Live Hardware Telemetry Dashboard
```bash
pip install -r requirements.txt
make dashboard
```
Connect to the Nexys A7 USB-UART port at **115200 baud, 8N1**, set the board switches (e.g., `0x2032` for Flight EMA or `0x6032` for Latency Profiler), and press `CPU_RESETN` to stream live cycle traces, self-test checks, and telemetry packets.

---

## Hardware Demo Switch Map (Nexys A7-100T)

| Switch Setting | Mode / Function |
| :--- | :--- |
| `0x2032` / `0x2232` | Flight EMA filter (`alpha = 50/255`), L1 caches ON — BTB ON / BYPASS |
| `0x0032` | Flight EMA filter with L1 caches bypassed (9 stall + 1 service cycle/access) |
| `0x6032` / `0x6232` | Hardware CSR latency profiler + telemetry — BTB ON / BYPASS |
| `0xA032` | Direct-mapped L1 D-Cache conflict stress benchmark |
| `0xE001` – `0xE00B` | Directed IEEE-754 (`+Inf`, `NaN`, `-0.0`) & Zbb (`MAX`/`MAXU`, `CLZ`/`CTZ`/`CPOP`) diagnostics |
| `SW12` / `SW11` / `SW10` | Full cycle trace (`SW12`), 10 Hz clock throttle (`SW11`), MMIO 7-seg override vs IF-PC (`SW10`) |

---

## Documentation

- [Microarchitecture & CSR Reference](docs/ARCHITECTURE.md)
- [FPGA Timing Closure & Board Demo Guide](docs/TIMING_AND_FPGA.md)

## License

Released under the [MIT License](LICENSE).
