# ---------------------------------------------------------------------------
# The capture path, kept physically identical across rebuilds (v1.2, 2026-12-10).
#
#   vivado -mode batch -source gateware/capture_lock.tcl -tclargs extract ROUTED.dcp OUT_DIR
#   vivado -mode batch -source gateware/capture_lock.tcl -tclargs report  ROUTED.dcp OUT_FILE
#
# WHY.  Every timestamp is the helper counter at the helper edge on which a beat's first
# synchroniser flop (g_cap[n].s0) sees the beat rise.  The front-end board retimes each beat
# to the helper, so the beat changes near our own helper edge, and which edge catches it
# depends on the pad-to-s0 data delay against the helper's pad-to-s0 clock delay.  Those
# inputs are set_false_path (they are asynchronous by design), so the placer is free to put
# s0 anywhere and to route to it any way: a rebuild for an unrelated change (the v1.2 event
# FIFO) could move a channel's sampling point by nanoseconds, and a channel whose margin
# was small could start to dither by one count (12.3 ps).
#
# extract: from a routed checkpoint, write capture_locks.xdc -- LOC and BEL of every
#   synchroniser flop (beats and pps, helper and PS domain), of the helper clock's BUFG, and
#   FIXED_ROUTE of every net from an input pad to its first flop and of the helper clock
#   into its BUFG -- plus the delay table below.  build.tcl reads capture_locks.xdc, so the
#   new build reproduces the old capture path exactly.
# report: the delay table for one checkpoint: per input, the pad-to-D data delay and the
#   helper's pad-to-C clock delay at the same flop, so two builds can be compared line by line.
# ---------------------------------------------------------------------------
set mode [lindex $argv 0]
set dcp  [lindex $argv 1]
set out  [lindex $argv 2]
open_checkpoint $dcp

proc first_flops {} {
    # the first flop each input pad drives: g_cap[*].s0 (helper) and g_pps_ps[*]...q0 (PS)
    return [get_cells -hier -filter {(NAME =~ */g_cap[*].s0_reg) || (NAME =~ *g_has_pps.q0_reg)}]
}
proc sync_flops {} {
    return [get_cells -hier -filter {(NAME =~ */g_cap[*].s0_reg) || (NAME =~ */g_cap[*].s1_reg) ||
                                     (NAME =~ */g_cap[*].s2_reg) || (NAME =~ *g_has_pps.q0_reg) ||
                                     (NAME =~ *g_has_pps.q1_reg) || (NAME =~ *g_has_pps.q2_reg)}]
}

proc delay_table {fh} {
    # Routed interconnect delays (ps, slow corner max/min): the input pad's net to the first
    # flop's D, and the clock net to its C.  With the same placement and routes these are
    # identical; the IBUF and BUFG delays are fixed by their sites.
    puts $fh [format "%-58s %18s %18s %10s" flop "data ps (max/min)" "clock ps (max/min)" "d-c max"]
    foreach c [lsort [first_flops]] {
        set dn [get_nets -of [get_pins $c/D]]
        set cn [get_nets -of [get_pins $c/C]]
        set d  [get_net_delays -of_objects $dn -to [get_pins $c/D]]
        set k  [get_net_delays -of_objects $cn -to [get_pins $c/C]]
        set dmax [get_property SLOW_MAX $d]; set dmin [get_property FAST_MIN $d]
        set kmax [get_property SLOW_MAX $k]; set kmin [get_property FAST_MIN $k]
        puts $fh [format "%-58s %8s/%-9s %8s/%-9s %10s %s  %s" $c $dmax $dmin $kmax $kmin \
                  [expr {$dmax - $kmax}] [get_property LOC $c] [get_property BEL $c]]
    }
}

if {$mode eq "extract"} {
    file mkdir $out
    set fh [open $out/capture_locks.xdc w]
    puts $fh "# Written by capture_lock.tcl extract from [file tail $dcp] -- do not edit."
    puts $fh "# The capture path of that build: every synchroniser flop's site and BEL, the helper"
    puts $fh "# BUFG's site, and the fixed routes from each input pad to its first flop."
    foreach c [lsort [sync_flops]] {
        puts $fh "set_property BEL [get_property BEL $c] \[get_cells {$c}\]"
        puts $fh "set_property LOC [get_property LOC $c] \[get_cells {$c}\]"
    }
    set hbuf [get_cells -of [get_pins -leaf -of [get_nets -of [get_ports helper_clk]] -filter {DIRECTION == IN}]]
    # the IBUF; then the BUFG it drives
    set ibuf_out [get_nets -of [get_pins -of $hbuf -filter {DIRECTION == OUT}]]
    set bufg [get_cells -of [get_pins -leaf -of $ibuf_out -filter {DIRECTION == IN}] -filter {REF_NAME =~ BUFG*}]
    foreach b $bufg {
        puts $fh "set_property LOC [get_property LOC $b] \[get_cells {$b}\]"
    }
    puts $fh "set_property FIXED_ROUTE {[get_property ROUTE $ibuf_out]} \[get_nets {$ibuf_out}\]"
    foreach c [lsort [first_flops]] {
        set n [get_nets -of [get_pins $c/D]]
        puts $fh "set_property FIXED_ROUTE {[get_property ROUTE $n]} \[get_nets {$n}\]"
    }
    close $fh
    set fh [open $out/capture_delays.txt w]
    delay_table $fh
    close $fh
    puts "wrote $out/capture_locks.xdc and capture_delays.txt"
} elseif {$mode eq "report"} {
    set fh [open $out w]
    delay_table $fh
    close $fh
    puts "wrote $out"
} else {
    error "mode must be extract or report"
}
