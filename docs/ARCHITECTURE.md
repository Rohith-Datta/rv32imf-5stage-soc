# Microarchitecture Reference

This document details the internal organization, datapath contracts, and CSR definitions of the `rv32imf_core` processor and its surrounding Artix-7 SoC.

## 1. Pipeline Organization

`rv32imf_core` (`rtl/core/rv32imf_core.v`) wraps `pipeline_5stage` (`rtl/core/pipeline_5stage.v`) together with the split L1 caches and unified memory bus arbiter.

| Stage | Primary Module | Key Responsibilities |
| :--- | :--- | :--- |
| **IF** | `rtl/stages/fetch_stage.v` | PC management, 32-entry BTB lookup (`btb_branch_pred.v`), L1 I-Cache request, runtime prediction bypass (`SW9`) |
| **ID** | `rtl/stages/decode_stage.v` | Instruction decode (`opcode.vh`), immediate generation, dual-bank register file reads (`x0–x31` and `f0–f31`), CSR address decode |
| **EX** | `rtl/stages/execute_stage.v` | Dual-distance forwarding muxes, RV32I+Zbb ALU (`alu_zbb.v`), RV32M multiplier/divider dispatch, RV32F FPU dispatch, branch/jump resolution & BTB update |
| **MEM** | `rtl/stages/memory_stage.v` | L1 D-Cache interface, byte/halfword/word store masking (`SB`/`SH`/`SW`) and load sign/zero extension (`LB`/`LH`/`LW`/`LBU`/`LHU`) |
| **WB** | `rtl/stages/writeback_stage.v` | Unified integer/FP writeback selection and retirement telemetry signaling |

### Unified 6-Bit Register Addressing
Internal register identifiers (`wb_dest_reg`, forwarding tags) use a 6-bit encoding:
- `0–31` (`6'b0xxxxx`): Integer register file `x0–x31` (`x0` hardwired to zero).
- `32–63` (`6'b1xxxxx`): Single-precision floating-point register file `f0–f31`.

## 2. Hazard Detection & Interlocks

`rtl/hazard/hazard_unit.v` centralizes all pipeline control:
- **RAW Data Forwarding**: Distance-1 (`EX/MEM → EX`) and Distance-2 (`MEM/WB → EX`) bypass paths for both integer and floating-point operands.
- **Load-Use Interlock**: Inserts a 1-cycle bubble (`IF/ID` hold, `ID/EX` flush) when an EX-stage load targets an ID-stage source operand.
- **Multi-Cycle Accelerator Stalls**: Freezes upstream pipeline stages while `div_busy` (32 cycles) or `fpu_busy` (4–15 cycles) is asserted.
- **Memory Hierarchy Stalls**: Freezes the pipeline during L1 I-Cache or D-Cache burst refills (9 stall cycles + 1 service cycle).
- **Control Hazards**: Flushes `IF/ID` and `ID/EX` on branch misprediction or jump redirect resolved in EX, updating the BTB with the resolved target.

## 3. Arithmetic & Bit-Manipulation Units

- **Zbb ALU (`rtl/arith/alu_zbb.v`)**: Executes standard RV32I ALU operations plus single-cycle `CLZ`, `CTZ`, `CPOP`, `MIN`, `MAX`, `MINU`, `MAXU`, `ROL`, `ROR`, `REV8`, `ORC.B`, `ANDN`, `ORN`, and `XNOR`. Includes verified signed arithmetic right shift (`SRA`/`SRAI`) across 1,920+ directed audit vectors.
- **RV32M Multiplier (`rtl/arith/multiplier_unit.v`)**: Supports `MUL`, `MULH`, `MULHSU`, `MULHU` via Artix-7 `DSP48E1` cascade (`multiplier_dsp.v`) or iterative Radix-4 Booth (`booth_radix4_multiplier.v`).
- **RV32M Divider (`rtl/arith/divider_unit.v`)**: 32-cycle Radix-2 restoring divider supporting `DIV`, `DIVU`, `REM`, `REMU` with RISC-V specification divide-by-zero and signed overflow (`-2^31 / -1`) semantics.
- **IEEE-754 Single-Precision FPU (`rtl/arith/fpu_single_core.v`)**: Implements `FADD.S`, `FSUB.S`, `FMUL.S`, and `FDIV.S` using Round-to-Nearest-Even (`RNE`, `FRM=0`), handling quiet NaN, `±Inf`, `±0.0`, and `FFLAGS` (`NV`, `DZ`, `OF`, `UF`, `NX`). The result normalizer uses a 6-level binary-search MSB locator to break the critical timing path on Artix-7.

## 4. L1 Cache Hierarchy & Bus Arbitration

- **Geometry**: Split 2 KB L1 I-Cache (`icache_controller.v`) and 2 KB L1 D-Cache (`dcache_controller.v`), each direct-mapped with 128 lines × 16 bytes (4 words/line).
- **Refill & Latency**: 1-cycle hit latency; cold misses execute a 4-word burst refill via `mem_bus_arbiter.v` (9 stall cycles + 1 service cycle).
- **Bypass & Coherency**: Runtime cache-bypass mode (`SW13 = 0`) latches active refills cleanly and invalidates stale cached lines on bypass stores to preserve coherency.

## 5. CSR Register Map (`rtl/csr/csr_perf_counters.v`)

| Address | Name | Width | Description |
| :--- | :--- | :---: | :--- |
| `0x001` | `fflags` | 5b | IEEE-754 accrued exception flags (`NV`, `DZ`, `OF`, `UF`, `NX`) |
| `0x002` | `frm` | 3b | Floating-point dynamic rounding mode (`0` = RNE) |
| `0x003` | `fcsr` | 8b | Combined `{frm, fflags}` control/status register |
| `0xC00` / `0xC80` | `cycle` / `cycleh` | 64b | Active processor cycle counter (excludes UART clock-gate pauses) |
| `0xC02` / `0xC82` | `instret` / `instreth` | 64b | Retired instruction counter |
| `0xC03` | `dcache_misses` | 32b | L1 D-Cache miss counter |
| `0xC04` | `icache_misses` | 32b | L1 I-Cache miss counter |
| `0xC05` | `stall_cycles` | 32b | Total pipeline stall cycles |
| `0xC06` | `branch_mispred` | 32b | Branch misprediction flush counter |
| `0xC07` | `branch_total` | 32b | Total executed branch instructions |
| `0xC08` | `wb_snapshot` | 32b | Most recent valid writeback data snapshot |
| `0xC09` | `dcache_hits` | 32b | L1 D-Cache hit counter |
| `0xC0A` | `icache_hits` | 32b | L1 I-Cache hit counter |
