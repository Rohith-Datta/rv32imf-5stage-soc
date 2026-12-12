# RV32IMF + Zbb 5-Stage Pipelined RISC-V Processor

A 5-stage pipelined RISC-V processor implementing **RV32IM** (Integer + Multiply/Divide), extended with **RV32F** single-precision floating-point, **Zbb** bit-manipulation, **Zicsr** hardware performance counters, split direct-mapped **L1 I/D caches**, and a **32-entry Branch Target Buffer (BTB)**. Designed and timing-closed at **40 MHz** for the **Digilent Nexys A7-100T (Xilinx Artix-7)**.

## Features

### Core Pipeline (5 Stages)
| Stage | Module | Description |
|-------|--------|-------------|
| **IF** | `fetch_stage.v` | PC update logic, 32-entry BTB lookup, L1 I-Cache interface |
| **ID** | `decode_stage.v` | Control decode, immediate generator, `x0–x31` integer & `f0–f31` FP register files |
| **EX** | `execute_stage.v` | Forwarding muxes, ALU/Zbb, M-extension & FPU dispatch, branch/jump resolution |
| **MEM** | `memory_stage.v` | L1 D-Cache interface, byte/halfword alignment (`LB`/`LH`/`LW`/`SB`/`SH`/`SW`) |
| **WB** | `writeback_stage.v` | Unified integer/FP writeback mux and retirement telemetry |

### M-Extension (Multiply & Divide)
- **Multiplier** (`multiplier_unit.v`, `multiplier_dsp.v`, `booth_radix4_multiplier.v`) — `MUL`, `MULH`, `MULHSU`, `MULHU` via Artix-7 DSP48E1 or iterative Radix-4 Booth
- **Divider** (`divider_unit.v`) — 32-cycle Radix-2 restoring `DIV`, `DIVU`, `REM`, `REMU` with pipeline stalling

### Floating-Point Unit (RV32F)
- **FPU** (`fpu_single_core.v`) — IEEE-754 single-precision `FADD.S`, `FSUB.S`, `FMUL.S`, `FDIV.S` with RNE rounding, `FFLAGS`/`FRM`/`FCSR` CSRs, and a 6-level binary-search result packer

### Bit-Manipulation (Zbb)
- **Zbb ALU** (`alu_zbb.v`) — single-cycle `CLZ`, `CTZ`, `CPOP`, `MIN`/`MAX`/`MINU`/`MAXU`, `ROL`/`ROR`, `REV8`, `ORC.B`, `ANDN`/`ORN`/`XNOR`

### L1 Cache Hierarchy
- **L1 I-Cache & D-Cache** (`icache_controller.v`, `dcache_controller.v`, `mem_bus_arbiter.v`) — split 2 KB direct-mapped caches (128 lines × 16 B, 1-cycle hit, 9-cycle burst refill) over 64 KiB unified synchronous BRAM with runtime cache-bypass mode and bypass-store invalidation coherency

### Branch Prediction (BTB)
- **BTB** (`btb_branch_pred.v`) — 32-entry direct-mapped Branch Target Buffer with runtime bypass switch (`SW9`) for live A/B IPC comparison

### Performance Counters (Zicsr)
- **Hardware CSRs** (`csr_perf_counters.v`) — 64-bit `cycle` / `instret`, L1 I/D hit and miss counters, stall cycles, total and mispredicted branches

### Hazard Handling
- **Dual-distance forwarding** (`EX/MEM -> EX` and `MEM/WB -> EX`) for both integer and FP operands (`hazard_unit.v`)
- **Load-use & multi-cycle stalls** (divider, FPU, and L1 cache refill interlocks)
- **Branch misprediction flush** logic with BTB target update

### FPGA & Telemetry Features
- Parameterized MMCM clock (`40 MHz` timing-closed default; supports `50 / 40 / 31.25 / 25 MHz`) plus optional 10 Hz stepping (`SW11`)
- 8-digit 7-segment display (IF PC or software MMIO override) and LED status indicators (`nexys_a7_io_controller.v`)
- Clock-gated cycle-accurate UART hardware trace engine (`uart_trace_transport.v`, 115200 baud 8N1)
- Bare-metal avionics EMA filter, 57 startup self-tests, and live Python verification dashboard (`dashboard.py`)

## Benchmarks & FPGA Implementation

### Branch Prediction Impact (Bare-Metal Avionics EMA Workload)
| Workload | BTB | Active Cycles | Retired Instructions | IPC | Speedup |
|----------|-----|--------------:|---------------------:|----:|---------|
| **Flight EMA** (`0x2032` / `0x2232`) | **ON** | 287,423 | 243,649 | **0.848** | **+22.9% IPC** |
| **Flight EMA** (`0x2032` / `0x2232`) | OFF | 353,185 | 243,649 | 0.690 | baseline |
| **Profiler** (`0x6032` / `0x6232`) | **ON** | 288,068 | 243,929 | **0.847** | **-65,762 cycles** |
| **Profiler** (`0x6032` / `0x6232`) | OFF | 353,830 | 243,929 | 0.689 | baseline |

### Measured Operation Latencies (CSR Profiler)
| Operation | Latency (Cycles) |
|-----------|-----------------:|
| `Zbb REV8` | 1 |
| L1 D-Cache Hit | 1 |
| L1 D-Cache Cold Miss Penalty | 9 |
| `FMUL.S` | 4 |
| `FDIV.S` | 15 |
| `DIV` / `REM` | 32 |

### Post-Route Artix-7 Results (`xc7a100tcsg324-1`, 40 MHz)
| Metric | Used / Result | Available / Target | Utilization / Status |
|--------|--------------:|-------------------:|----------------------|
| **Setup WNS / Hold WHS** | **+0.433 ns / +0.020 ns** | >= 0.000 ns | **0 / 47,944 failing** |
| **Slice LUTs** | 14,037 | 63,400 | 22.14% |
| **Slice Registers (FFs)** | 13,627 | 126,800 | 10.75% (**0 latches**) |
| **Block RAM (RAMB36E1)** | 16 | 135 | 11.85% |
| **DSP48E1 Slices** | 6 | 240 | 2.50% |
| **Routed DRC Errors** | 0 | 0 | PASS |

## Repository Structure

```text
├── rtl/                                # Synthesizable RTL source code
│   ├── include/
│   │   └── opcode.vh                   # ISA opcodes, FPU/Zbb encodings, CSR addresses
│   ├── core/
│   │   ├── rv32imf_core.v              # Top-level core + caches + bus arbiter
│   │   └── pipeline_5stage.v           # 5-stage pipeline datapath interconnect
│   ├── stages/                         # Pipeline stage modules
│   │   ├── fetch_stage.v
│   │   ├── decode_stage.v
│   │   ├── execute_stage.v
│   │   ├── memory_stage.v
│   │   └── writeback_stage.v
│   ├── registers/                      # Pipeline stage registers
│   │   ├── if_id_reg.v
│   │   ├── id_ex_reg.v
│   │   ├── ex_mem_reg.v
│   │   └── mem_wb_reg.v
│   ├── hazard/
│   │   └── hazard_unit.v               # Forwarding, interlocks & flush control
│   ├── arith/                          # Integer, M-ext, Zbb & FPU units
│   │   ├── alu_zbb.v
│   │   ├── multiplier_unit.v
│   │   ├── multiplier_dsp.v
│   │   ├── booth_radix4_multiplier.v
│   │   ├── divider_unit.v
│   │   └── fpu_single_core.v
│   ├── branch/
│   │   └── btb_branch_pred.v           # 32-entry Branch Target Buffer
│   ├── cache/                          # L1 cache hierarchy & bus arbiter
│   │   ├── icache_controller.v
│   │   ├── dcache_controller.v
│   │   └── mem_bus_arbiter.v
│   └── csr/
│       └── csr_perf_counters.v         # 64-bit hardware performance counters & FCSR
│
├── fpga/                               # Nexys A7-100T SoC & Vivado build flow
│   ├── rtl/
│   │   ├── nexys_a7_top.v              # Top-level FPGA wrapper (MMCM + 64 KiB BRAM)
│   │   ├── nexys_a7_io_controller.v    # 7-segment display & LED controller
│   │   ├── uart_trace_transport.v      # Clock-gated hardware UART trace engine
│   │   └── uart_tx.v                   # 115200-baud UART transmitter
│   ├── constraints/
│   │   └── nexys_a7.xdc                # Artix-7 pinout & 100 MHz clock constraints
│   ├── scripts/
│   │   └── build_vivado.tcl            # Batch synth, route, timing & bitstream script
│   └── reports/                        # Verified 40 MHz timing, utilization & DRC reports
│       ├── timing_summary_40mhz.rpt
│       ├── utilization_40mhz.rpt
│       └── drc_40mhz.rpt
│
├── firmware/                           # Bare-metal RV32IMF+Zbb avionics & self-test firmware
│   ├── avionics_demo.c                 # 57 self-tests, EMA filter & CSR latency profiler
│   ├── start.S
│   ├── link.ld
│   ├── avionics_demo.mem               # Prebuilt memory image
│   └── Makefile
│
├── tb/                                 # RTL & host verification testbenches
│   ├── core/                           # Full SoC integration testbench & RAM model
│   │   ├── tb_integrated_core.v
│   │   ├── memory_model.v
│   │   ├── integration_prog.S
│   │   └── integration_prog.hex
│   ├── unit/                           # Directed & differential unit tests
│   │   ├── tb_alu_audit.v              # 1,920+ ALU & Zbb corner cases
│   │   ├── tb_integer_edges.v          # RV32M multiplier/divider edge cases
│   │   ├── tb_fpu_vectors.v            # 2,784 differential IEEE-754 FPU vectors
│   │   ├── tb_fpu_edges.v              # NaN, Inf, -0.0 & exception flags
│   │   ├── tb_pack_equivalence.v       # 20,000 randomized FPU packer checks
│   │   ├── tb_bp_bypass.v              # BTB ON vs BYPASS verification
│   │   ├── tb_zbb_observer.v           # Zbb retirement check
│   │   ├── tb_cache_latency.v          # L1 I/D-cache hit & refill timing
│   │   ├── tb_cache_bypass_store.v     # Bypass-store invalidation coherency
│   │   ├── tb_cache_toggle.v           # Cache enable/bypass transitions
│   │   └── fp_vectors.mem
│   ├── board/                          # Board-level UART, clock-gate & display tests
│   │   ├── tb_firmware.v
│   │   ├── tb_board.v
│   │   ├── tb_board_full.v
│   │   ├── tb_board_verbose.v
│   │   ├── tb_trace_transport.v
│   │   ├── tb_uart.v
│   │   └── tb_display.v
│   └── host/                           # 29 Python dashboard tests & golden-model checkers
│       ├── test_dashboard.py
│       ├── run_modes.py
│       ├── check_profiles.py
│       ├── verify_transcripts.py
│       ├── verify_board_transcript.py
│       └── generate_fp_vectors.py
│
├── dashboard/
│   └── dashboard.py                    # Real-time CustomTkinter + Matplotlib UART dashboard
│
├── scripts/                            # Regression, build & lint runners
│   ├── run_tests.py                    # Runs all 14 RTL regressions + 29 host tests
│   ├── run_board_tests.py              # Runs full board/UART simulations
│   ├── bin_to_mem.py
│   ├── generate_alu_audit.py
│   ├── check_core.ys
│   └── check_trace.ys
│
├── docs/                               # Technical documentation
│   ├── ARCHITECTURE.md                 # Datapath, forwarding, cache & CSR register map
│   └── TIMING_AND_FPGA.md              # 40 MHz timing closure & hardware demo guide
│
├── Makefile
├── requirements.txt
└── LICENSE
```

## Target Hardware

- **FPGA Board**: Digilent Nexys A7-100T (Xilinx Artix-7 `XC7A100T-1CSG324C`)
- **Tools**: Icarus Verilog (`iverilog`/`vvp`), Xilinx Vivado, Python 3.10+, `riscv64-unknown-elf-gcc` (optional)

## Getting Started

### Prerequisites
- **Icarus Verilog** (for RTL simulation)
- **Python 3.10+** (`pip install -r requirements.txt` for dashboard and test scripts)
- **Xilinx Vivado** (for synthesis, timing signoff, and FPGA programming)

### Quick Start

1. **Run all 14 RTL regressions and 29 host tests**:
   ```bash
   python scripts/run_tests.py
   ```

2. **Run board-level UART/trace and multi-mode firmware regressions**:
   ```bash
   python scripts/run_board_tests.py
   python tb/host/run_modes.py
   ```

3. **Synthesize, verify timing closure, and build bitstream (40 MHz)**:
   ```bash
   vivado -mode batch -source fpga/scripts/build_vivado.tcl -tclargs 40
   ```

4. **Launch the live telemetry dashboard** (115200 baud, 8N1):
   ```bash
   pip install -r requirements.txt
   python dashboard/dashboard.py
   ```

### Nexys A7 Switch Modes
- `0x2032` / `0x2232` — Flight EMA filter (`alpha = 50/255`), L1 caches ON (BTB ON / BYPASS)
- `0x0032` — Flight EMA filter with L1 caches bypassed
- `0x6032` / `0x6232` — Hardware CSR latency profiler + telemetry (BTB ON / BYPASS)
- `0xA032` — Direct-mapped L1 D-Cache conflict stress test
- `0xE001`–`0xE00B` — Directed IEEE-754 (`+Inf`, `NaN`, `-0.0`) & Zbb (`MAX`/`MAXU`, `CLZ`/`CTZ`/`CPOP`) diagnostics

## Documentation

- [Microarchitecture \& CSR Reference](https://www.google.com/search?q=docs%2FARCHITECTURE.md) — Pipeline stages, hazard interlocks, cache coherency, and CSR map
- [FPGA Timing Closure \& Board Demo Guide](https://www.google.com/search?q=docs%2FTIMING_AND_FPGA.md) — 50 MHz -> 40 MHz critical-path fixes and live hardware demo steps
