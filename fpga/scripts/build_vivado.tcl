# Non-interactive Vivado synthesis, place & route, and timing signoff script
# Usage: vivado -mode batch -source fpga/scripts/build_vivado.tcl -tclargs 40
# Supported target frequencies: 50, 40, 31.25, 25 MHz (40 MHz verified timing-closed)

set project_root [file dirname [file dirname [file dirname [file normalize [info script]]]]]
cd $project_root

set system_mhz 40
if {[llength $argv] > 0} {
    set system_mhz [lindex $argv 0]
}
if {$system_mhz ni {50 40 31.25 25}} {
    error "Unsupported frequency '$system_mhz'. Choose 50, 40, 31.25, or 25 MHz."
}

set system_hz [expr {int(round($system_mhz * 1000000))}]
set frequency_tag [string map {. p} $system_mhz]
set project_dir [file join build vivado_${frequency_tag}mhz]
set report_dir  [file join build reports_${frequency_tag}mhz]
file mkdir $report_dir

create_project -force rv32imf_soc $project_dir -part xc7a100tcsg324-1

add_files [glob rtl/*/*.v]
add_files [glob fpga/rtl/*.v]
add_files firmware/avionics_demo.mem
set_property file_type {Memory Initialization Files} [get_files firmware/avionics_demo.mem]
set_property include_dirs [list [file normalize rtl/include]] [current_fileset]
set_property verilog_define {SYNTHESIS} [current_fileset]
set_property top nexys_a7_top [current_fileset]
set_property generic "SYSTEM_CLOCK_HZ=$system_hz" [current_fileset]

add_files -fileset constrs_1 fpga/constraints/nexys_a7.xdc
update_compile_order -fileset sources_1

launch_runs synth_1 -jobs 4
wait_on_run synth_1
if {[get_property PROGRESS [get_runs synth_1]] ne "100%"} {
    error "Synthesis failed; inspect $project_dir for logs."
}

launch_runs impl_1 -to_step route_design -jobs 4
wait_on_run impl_1
if {[get_property PROGRESS [get_runs impl_1]] ne "100%"} {
    error "Implementation failed; inspect $project_dir for logs."
}

open_run impl_1
report_timing_summary -file [file join $report_dir timing_summary.rpt]
report_utilization    -file [file join $report_dir utilization.rpt]
report_drc            -file [file join $report_dir drc.rpt]
report_timing -max_paths 20 -file [file join $report_dir worst_paths.rpt]
report_timing -delay_type min -max_paths 20 -file [file join $report_dir worst_hold_paths.rpt]
report_clock_interaction -file [file join $report_dir clock_interaction.rpt]
report_cdc -file [file join $report_dir cdc.rpt]

set bad_setup [get_timing_paths -delay_type max -slack_lesser_than 0 -max_paths 1]
set bad_hold  [get_timing_paths -delay_type min -slack_lesser_than 0 -max_paths 1]
if {[llength $bad_setup] || [llength $bad_hold]} {
    error "Timing violations remain; inspect $report_dir/timing_summary.rpt and worst_paths.rpt"
}

puts "Timing closed at ${system_mhz} MHz. Generating bitstream..."
launch_runs impl_1 -to_step write_bitstream -jobs 4
wait_on_run impl_1
