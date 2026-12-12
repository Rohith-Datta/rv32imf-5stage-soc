PYTHON ?= python3
FREQ   ?= 40

.PHONY: sim board-sim modes firmware vivado dashboard lint clean help

help:
	@echo "Available targets:"
	@echo "  make sim        - Run all 14 RTL unit/core regressions, 29 host tests, and board elaboration"
	@echo "  make board-sim  - Run full board-level UART/clock-gating and trace-capture simulations"
	@echo "  make modes      - Run multi-mode firmware regression against Python golden model"
	@echo "  make firmware   - Rebuild bare-metal RV32IMF+Zbb avionics firmware (requires riscv64-unknown-elf-gcc)"
	@echo "  make vivado     - Synthesize, route, check timing, and build bitstream (FREQ=40 default)"
	@echo "  make dashboard  - Launch the live Python telemetry & pipeline trace dashboard"
	@echo "  make lint       - Run Yosys structural RTL checks"
	@echo "  make clean      - Remove generated build and simulation artifacts"

sim:
	$(PYTHON) scripts/run_tests.py

board-sim:
	$(PYTHON) scripts/run_board_tests.py

modes: sim
	$(PYTHON) tb/host/run_modes.py

firmware:
	$(MAKE) -C firmware

vivado:
	vivado -mode batch -source fpga/scripts/build_vivado.tcl -tclargs $(FREQ)

dashboard:
	$(PYTHON) dashboard/dashboard.py

lint:
	yosys -s scripts/check_core.ys
	yosys -s scripts/check_trace.ys

clean:
	rm -rf build/
	$(MAKE) -C firmware clean
