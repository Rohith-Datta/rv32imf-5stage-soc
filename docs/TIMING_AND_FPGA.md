# FPGA Timing Closure & Hardware Demo Guide

## 1. Timing Closure Engineering (50 MHz → 40 MHz Routed Closure)

Initial routed implementation at 50 MHz on the Xilinx Artix-7 (`xc7a100tcsg324-1`) exhibited two critical setup violations:
1. **FPU Result-Packing Critical Path (`-3.722 ns` WNS, 39 logic levels)**: A serial MSB-priority search and 64-way sticky-bit reduction inside `fpu_single_core.v` created a 23.631 ns data path ending at `fmul_final_res`.
2. **Cross-Domain Display Path (`-3.450 ns` WNS, 289 endpoints)**: Event-stretch registers in the 100 MHz display domain sampled signals directly from the 50 MHz processor clock domain, imposing an unintended 10 ns capture budget.

### Implemented Architectural Fixes
- **6-Level Binary-Search FPU Normalizer**: Replaced the serial MSB search in `rtl/arith/fpu_single_core.v` with a balanced 6-level binary-search tree, bounded exponent/shift widths, 25-bit significand rounding, and mask-based sticky-bit reduction—verified bit-exact against 20,000 randomized test vectors (`tb/unit/tb_pack_equivalence.v`) with zero added latency cycles.
- **Unified Ungated MMCM Clock Domain**: Moved `fpga/rtl/nexys_a7_io_controller.v` onto the ungated MMCM system clock alongside the UART transport, eliminating the 50→100 MHz cross-domain path while keeping display scanning active during UART backpressure and processor halt.
- **Parameterized Frequency Scaling (`SYSTEM_CLOCK_HZ`)**: `fpga/scripts/build_vivado.tcl` supports `50`, `40`, `31.25`, and `25 MHz` targets, automatically deriving MMCM dividers, 115200-baud UART divisors, 10 Hz slow-step counters, and 20 ms LED stretch intervals.

### Verified 40 MHz Post-Route Signoff (`fpga/reports/`)
- **Setup WNS**: `+0.433 ns` (TNS `0.000 ns`, 0 / 47,944 failing endpoints)
- **Hold WHS**: `+0.020 ns` (THS `0.000 ns`, 0 / 47,944 failing endpoints)
- **Utilization**: `14,037` LUTs (`22.14%`), `13,627` FFs (`10.75%`, 0 latches), `16` RAMB36E1 (`11.85%`), `6` DSP48E1 (`2.50%`)
- **DRC**: `0` errors (`fpga/reports/drc_40mhz.rpt`)

---

## 2. Building & Programming the Nexys A7-100T

```bash
# Optional: rebuild firmware/avionics_demo.mem
make firmware

# Run non-interactive Vivado synthesis, route, timing signoff, and bitstream generation
vivado -mode batch -source fpga/scripts/build_vivado.tcl -tclargs 40
```

- **Top Module**: `nexys_a7_top` (`fpga/rtl/nexys_a7_top.v`)
- **Device**: `xc7a100tcsg324-1`
- **UART TX Pin**: `D4` (FPGA-to-USB-UART bridge, 115200 baud, 8N1)

---

## 3. Cycle-Accurate Hardware Tracing & Live Dashboard

`fpga/rtl/uart_trace_transport.v` freezes the entire processor and RAM clock while transmitting each hardware trace frame over UART, guaranteeing lossless cycle observation without distorting active-cycle CSR counters. Software `CSV`/`CHECK`/`PROFILE` lines are buffered and emitted atomically.

### Live Hardware Demo Walkthrough
1. Program the Nexys A7-100T bitstream and launch `python3 dashboard/dashboard.py`.
2. Select the board's USB-UART COM port (115200 baud, 8N1).
3. Hold `CPU_RESETN`, click **Reset / Clear Run** in the dashboard, then release `CPU_RESETN`.
4. Observe:
   - First **256 consecutive active cycles** (`IF PC`, decoded `WB` instruction, stall/flush/refill event flags)
   - **57 startup hardware self-checks** (`CHECK,name,actual,expected`)
   - **100 real-time telemetry packets** (`CSV,...`) verified against the independent Python `HostGoldenModel`
   - **A/B Branch Prediction Comparison**: Run `0x6032` (BTB ON), clear the run, flip `SW9` ON (`0x6232`, BTB BYPASS), and reset—the dashboard automatically reports cycle delta and IPC gain.
