# RV32IMF + Zbb 5-Stage Pipelined RISC-V SoC

A synthesizable **5-stage pipelined RISC-V core (`RV32IMF_Zicsr_Zbb`)** and FPGA SoC targeting the **Digilent Nexys A7-100T (Artix-7)**. Includes split L1 caches, a 32-entry BTB, single-precision IEEE-754 FPU, cycle-accurate UART hardware tracer, bare-metal telemetry firmware, and a Python verification dashboard.

## Core Specs

- **Pipeline**: 5-stage (`IF -> ID -> EX -> MEM -> WB`) with dual-distance RAW forwarding, load-use interlocks, multi-cycle stalls, and branch flush recovery.
- **ISA**: `RV32I` + `RV32M` (DSP48E1 / Radix-4 Booth multiplier, 32-cycle Radix-2 restoring divider) + `RV32F` (`FADD.S`, `FSUB.S`, `FMUL.S`, `FDIV.S`, RNE rounding, `f0–f31`) + `Zbb` (`CLZ`, `CTZ`, `CPOP`, `MIN/MAX`, `ROL/ROR`, `REV8`, `ORC.B`, `ANDN/ORN/XNOR`) + `Zicsr` 64-bit hardware counters.
- **Caches**: Direct-mapped **2 KB L1 I-Cache** and **2 KB L1 D-Cache** (128 lines × 16 B, 1-cycle hit, 9-cycle cold miss refill) over 64 KiB unified BRAM with a shared bus arbiter and runtime bypass mode.
- **Branch Prediction**: 32-entry direct-mapped **BTB** with runtime bypass switch (`SW9`) for A/B IPC benchmarking.
- **Observability**: `uart_trace_transport.v` clock-gates the core during UART transmission for lossless cycle capture, verified live against a Python golden model.

## Benchmarks & FPGA Results

### BTB Performance (Bare-Metal Avionics EMA Workload)

| Mode | BTB | Active Cycles | Retired Instrs | IPC | Impact |
| :--- | :---: | ---: | ---: | ---: | :--- |
| **Flight EMA** (`0x2032` / `0x2232`) | **ON** | 287,423 | 243,649 | **0.848** | **+22.9% IPC** |
| **Flight EMA** (`0x2032` / `0x2232`) | OFF | 353,185 | 243,649 | 0.690 | baseline |
| **Profiler** (`0x6032` / `0x6232`) | **ON** | 288,068 | 243,929 | **0.847** | **-65,762 cycles** |
| **Profiler** (`0x6032` / `0x6232`) | OFF | 353,830 | 243,929 | 0.689 | baseline |

### Measured Operation Latencies (CSR Profiler)

| Operation | Cycles |
| :--- | ---: |
| `Zbb REV8` | 1 |
| L1 D-Cache Hit | 1 |
| L1 D-Cache Cold Miss Penalty | 9 |
| `FMUL.S` | 4 |
| `FDIV.S` | 15 |
| `DIV` / `REM` | 32 |

### Post-Route Artix-7 Implementation (`xc7a100tcsg324-1`, Vivado)

| Metric | Result | Notes |
| :--- | ---: | :--- |
| **Clock Frequency** | **40.0 MHz** | Timing closed (`25.0 ns` period) |
| **Setup WNS / Hold WHS** | **+0.433 ns / +0.020 ns** | **0 / 47,944** failing endpoints |
| **Slice LUTs** | 14,037 / 63,400 | 22.14% |
| **Slice Registers (FFs)** | 13,627 / 126,800 | 10.75% (**0 latches**) |
| **BRAM (RAMB36E1) / DSP48E1** | 16 (11.85%) / 6 (2.50%) | **0 DRC errors** |

## Project Structure

```text
rv32imf-5stage-soc/
├── rtl/
│   ├── include/
│   │   └── opcode.vh                   # ISA opcodes, FPU/Zbb encodings, CSR addresses
│   ├── core/
│   │   ├── rv32imf_core.v              # Top-level core + caches + bus arbiter
│   │   └── pipeline_5stage.v           # 5-stage datapath interconnect
│   ├── stages/
│   │   ├── fetch_stage.v               # IF stage, BTB query, I-Cache interface
│   │   ├── decode_stage.v              # ID stage, control decode, x0-x31 & f0-f31 regfiles
│   │   ├── execute_stage.v             # EX stage, forwarding muxes, ALU/M/FPU/branch dispatch
│   │   ├── memory_stage.v              # MEM stage, byte-lane alignment, D-Cache interface
│   │   └── writeback_stage.v           # WB stage, integer/FP writeback mux
│   ├── registers/
│   │   ├── if_id_reg.v                 # IF/ID pipeline register
│   │   ├── id_ex_reg.v                 # ID/EX pipeline register
│   │   ├── ex_mem_reg.v                # EX/MEM pipeline register
│   │   └── mem_wb_reg.v                # MEM/WB pipeline register
│   ├── hazard/
│   │   └── hazard_unit.v               # RAW forwarding, load-use & multi-cycle stalls, flushes
│   ├── arith/
│   │   ├── alu_zbb.v                   # RV32I ALU + single-cycle Zbb bit-manipulation
│   │   ├── multiplier_unit.v           # RV32M multiplier wrapper
│   │   ├── multiplier_dsp.v            # Artix-7 DSP48E1 multiplier
│   │   ├── booth_radix4_multiplier.v   # Iterative Radix-4 Booth multiplier
│   │   ├── divider_unit.v              # 32-cycle Radix-2 restoring divider
│   │   └── fpu_single_core.v           # IEEE-754 FPU + 6-level binary-search RNE packer
│   ├── branch/
│   │   └── btb_branch_pred.v           # 32-entry direct-mapped Branch Target Buffer
│   ├── cache/
│   │   ├── icache_controller.v         # 2 KB L1 I-Cache + burst refill FSM
│   │   ├── dcache_controller.v         # 2 KB L1 D-Cache + bypass-store coherency
│   │   └── mem_bus_arbiter.v           # Unified synchronous RAM arbiter
│   └── csr/
│       └── csr_perf_counters.v         # 64-bit cycle/instret, cache/branch/stall CSRs, FCSR
├── fpga/
│   ├── rtl/
│   │   ├── nexys_a7_top.v              # FPGA top (MMCM, 64 KiB BRAM, clock-gating)
│   │   ├── nexys_a7_io_controller.v    # 7-segment display & LED controller
│   │   ├── uart_trace_transport.v      # Clock-gated hardware UART trace engine
│   │   └── uart_tx.v                   # 115200-baud 8N1 UART TX
│   ├── constraints/nexys_a7.xdc        # Artix-7 pinout & 100 MHz input clock
│   ├── scripts/build_vivado.tcl        # Batch Vivado synth, route, timing & bitstream script
│   └── reports/                        # Verified 40 MHz timing, utilization & DRC reports
├── firmware/
│   ├── avionics_demo.c                 # 57 self-tests, EMA filter, CSR latency profiler
│   ├── start.S                         # Startup & stack setup
│   ├── link.ld                         # 64 KiB unified RAM linker script
│   ├── avionics_demo.mem               # Prebuilt memory image
│   └── Makefile                        # RISC-V GCC build flow
├── tb/
│   ├── core/                           # Full SoC integration testbench & RAM model
│   ├── unit/                           # 1,920+ ALU, 2,784 FPU, 20k packer, cache & BTB tests
│   ├── board/                          # Board-level UART, clock-gate, display & trace tests
│   └── host/                           # 29 dashboard unit tests & golden-model validators
├── dashboard/
│   └── dashboard.py                    # Live CustomTkinter + Matplotlib UART monitor
├── scripts/
│   ├── run_tests.py                    # Runs all 14 RTL regressions + 29 host tests
│   ├── run_board_tests.py              # Runs full board/UART simulations
│   ├── bin_to_mem.py                   # Binary-to-$readmemh converter
│   ├── generate_alu_audit.py           # ALU/Zbb corner-case testbench generator
│   └── check_core.ys / check_trace.ys  # Yosys structural lint scripts
├── docs/
│   ├── ARCHITECTURE.md                 # Datapath, forwarding, cache & CSR register map
│   └── TIMING_AND_FPGA.md              # 40 MHz timing closure & board demo walkthrough
├── Makefile
└── requirements.txt
```

## Quick Start

**Requirements**: Icarus Verilog (`iverilog`/`vvp`), Python 3.10+, and optionally `riscv64-unknown-elf-gcc` / Vivado.

```bash
# Run all 14 RTL regressions + 29 host tests + board elaboration
python scripts/run_tests.py

# Run full board-level UART & trace simulations
python scripts/run_board_tests.py

# Run multi-mode firmware regression against the Python golden model
python tb/host/run_modes.py

# Rebuild firmware (optional; avionics_demo.mem is prebuilt)
make -C firmware

# Synthesize, route, check timing & build bitstream at 40 MHz
vivado -mode batch -source fpga/scripts/build_vivado.tcl -tclargs 40

# Launch live UART telemetry dashboard (115200 baud, 8N1)
pip install -r requirements.txt
python dashboard/dashboard.py
```

## Nexys A7 Switch Map

| Switches | Mode |
| :--- | :--- |
| `0x2032` / `0x2232` | Flight EMA (`alpha = 50/255`), caches ON — BTB ON / BYPASS |
| `0x0032` | Flight EMA with L1 caches bypassed |
| `0x6032` / `0x6232` | CSR latency profiler + telemetry — BTB ON / BYPASS |
| `0xA032` | Direct-mapped L1 D-Cache conflict stress test |
| `0xE001`–`0xE00B` | IEEE-754 (`+Inf`, `NaN`, `-0.0`) & Zbb (`MAX/MAXU`, `CLZ/CTZ/CPOP`) diagnostics |

## Docs & License

- [Microarchitecture \& CSR Map](https://www.google.com/search?q=docs%2FARCHITECTURE.md)
- [FPGA Timing Closure \& Board Guide](https://www.google.com/search?q=docs%2FTIMING_AND_FPGA.md)
- Released under the [MIT License](https://www.google.com/search?q=LICENSE).
