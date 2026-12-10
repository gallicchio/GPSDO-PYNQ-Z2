# Gateware for the GPSDO DDMTD front-end

The front-end board turns thirteen 10 MHz GPSDO outputs into thirteen ~1234 Hz
beats by sampling each one with a common 10.0012344 MHz helper. All the
FPGA has to do is record **when** each beat edge happened, counted in helper
cycles. That is the whole measurement: one helper cycle of displacement
between two channels' beat edges is 12.3425 ps of phase between their 10 MHz
inputs.

Everything here is scripted. There is no saved block design, no GUI state and
no checked-in project — `build.tcl` builds all of it from the RTL, the board
files and `gen/design.py`, so the result is a diff rather than a screenshot.

## Layout

| path | what it is |
|---|---|
| `rtl/dmtd_capture.v` | the measurement core: AXI4-Lite, 13 beats + 12 pps, and the event FIFO, v1.2 |
| `sim/tb_dmtd_capture.v` | self-checking testbench, 69 checks |
| `capture_lock.tcl` | extracts a build's capture path (`xdc/capture_locks_v1.1.xdc`) and compares two builds' |
| `build.tcl` | project, block design, synth, impl, bitstream, handoff |
| `sim.tcl` | runs the testbench, non-zero exit unless it passes |
| `bringup.tcl` | talks to the core over JTAG with no PS and no network |
| `bd_diagram.tcl` | draws the block diagram headlessly, from the BD itself |
| `gen_xdc.py` | generates `xdc/pins.xdc` from `gen/design.py` |
| `gen_constants.py` | generates `driver/dmtd_constants.py` from `gen/design.py` |
| `driver/` | the PYNQ driver, the I2C device drivers, and host-side tests that need no board |
| `board/bringup.py` | first power-up of a front-end board, in the safe order (DAC EEPROM first) |
| `board_files/pynq-z2/` | TUL's board files for the PYNQ-Z2. **Not in this repository** (they are TUL's): download them (the PYNQ documentation's PYNQ-Z2 setup guide links them) and unpack them here, so that `board_files/pynq-z2/A.0/board.xml` exists |

Two things are generated from `gen/design.py`, which is the same file the
schematic and the PCB come from: the pin constraints and the driver's
constants. The board, the gateware and the driver therefore cannot disagree
about which GPSDO is on which pin, or what a helper cycle is worth in
picoseconds.

## What v1.2 added (2026-12-10): the event FIFO

**What was being lost.** The per-channel registers keep only each channel's last rising
edge. Software polling them has to look again within one beat period (810 µs), or that
beat's timestamp is gone; the edge count still says how many edges happened.

On the PYNQ, a 13-unit Python poll stalled for 2-10 ms dozens of times a minute, from
kernel threads and the scheduler tick, and lost ~2-5 % of all timestamps. A chattering
channel also toggles twice inside the register CDC, which that CDC's comment says it must
not.

**The FIFO.** v1.2 also writes every rising edge on every slot into a FIFO, alongside the
registers, which are unchanged. Nothing is lost while the FIFO has room.

- **Events.** One event per helper cycle in which anything happened: `counter[31:0]` and a
  mask of the slots that rose in that cycle. Simultaneous edges on several channels (common:
  sources share edges) are one event, so nothing needs arbitrating.
- **A heartbeat** event every 2²⁰ helper cycles (0.1 s), so the 32-bit timestamps unwrap
  even with every source off.
- **A 6-bit sequence number** counts every event the core tries to write, so a drop is a gap
  in it. Drops are also counted in `FIFO_DROPS`.
- **Storage:** `xpm_fifo_async`, 32768 × 64 bits (64 of the 140 RAMB36): ~1.7 s of events
  at ~19 k/s. It is first-word-fall-through, written in the helper domain and read in the PS
  domain: a proper CDC at any edge rate.
- **Same timestamps.** A FIFO event's timestamp is the one the channel register gets for the
  same edge: the same `counter`, the same cycle.

**Reading it.** Read `FIFO_COUNT`, then that many (`FIFO_LO`, `FIFO_HI`) pairs. `FIFO_LO`
does not pop; `FIFO_HI` pops. `board/week_record.py` drains it in bulk, gathering a block of
pairs in one numpy indexing call.

**The capture path is unchanged, physically.** The beat inputs are `set_false_path`, so a
rebuild is free to move each first synchroniser flop (`g_cap[n].s0`, in a fabric slice) and
re-route its input. That would shift where a beat is sampled, and a channel with little
margin could start to dither by one count (12.3 ps).

- `capture_lock.tcl extract` took the v1.1 bitstream's placement: the site and BEL of every
  synchroniser flop (beats, pps, PS-domain pps), and the route from each input pad to its
  first flop.
- `build.tcl` applies them (`xdc/capture_locks_v1.1.xdc`, implementation only).
- `capture_lock.tcl report` on the v1.2 build gives all 44 capture flops' pad-to-D data
  delays, clock-to-C delays, sites and BELs identical to v1.1's (`xdc/capture_delays_v1.1.txt`).
- Timing closed with WNS 1.340 ns and WHS 0.059 ns (v1.1: 1.258 and 0.042).

**Checked on the hardware** (`board/fifo_check.py`, 20 s, 13 real sources):

- 368 084 events with no sequence gap and no drop, and heartbeats exactly 2²⁰ cycles apart.
- Every latched register timestamp (12 506 reads) appears in the FIFO's stream at the same
  64-bit value.
- Between any two register reads, the FIFO has exactly as many edges as the count advanced:
  nothing lost, nothing extra.

**The edges polling missed.** Clean channels give 1230-1242 edges/s, the beat itself. The
HP 10811B's channel gives 3114/s (2.5 per beat), against ~1500 rows/s when polled.

**The measurement before and after**, on the same 13 sources the same night:

- **The 10 ms floor did not move** (`analysis/gpsdo_units_20261209/floor_timeline.py`).
  Clean pairs' OADEV at 10 ms, in 10 ms bins, from 03:43Z (v1.1, polling) to 07:42Z (v1.2,
  FIFO) shows no step at the 06:51Z switch. 12-11 is 3.7-4.2e-10 before and 3.6-4.2e-10
  after; 1-11, 6-11 and 12-1 are likewise unchanged.
  - Pairs with the TM-4 (unit 8) wander between 3.6e-10 and 6.7e-10, before and after
    alike: an intermittent excess of that unit's own.
  - Per-unit edge scatter is unchanged (5.1-5.5 ps on the clean channels).
- **The drain pattern, A/B** (`drain_ab.py`, 20 interleaved minutes): busy draining
  (constant reads, as polling was) against bursts (2 ms sleeps between reads).
  - Bursts raised the 10 ms ADEV of pairs with channel 13 by ~1.3 % (8-13 higher in 9 of 9
    adjacent chunks), and changed nothing else at 10 ms, 100 ms or 1 s.
  - So `week_record.py` drains busily, on its own CPU core.

## What v1.1 added (round 28)

A beat timestamp is modulo one 10 MHz cycle (100 ns).  The 1 pps was meant to
say *which* cycle, but a pps timestamped in helper cycles is itself quantised
to 100 ns, so it could not.  v1.1 stamps every pps a second time in the PS
clock domain (10 ns) and latches a (helper counter, PS counter) **pair** at
every LIVE refresh so software can map one scale onto the other:

| offset | what |
|---|---|
| `0x01C/0x020` | LIVE_PS_LO/HI: the PS counter at the instant of LIVE_LO/HI |
| `0x400 + 16*slot` | PS timestamp low / high / PS-domain edge count, pps slots 16–27 |

`driver.pps_offsets_ns()` is a 10 ns time-interval counter across all twelve
pps inputs; `driver.absolute_phases_ps()` resolves the 100 ns integer for the
beat phase from it (assuming each GPSDO's pps sits on one of its own 10 MHz
edges to better than ±40 ns, which must be measured per unit).  VERSION reads
1.1; a 1.0 bitstream still works with the driver, minus these.

## Build

```sh
vivado -mode batch -source gateware/build.tcl
```

Produces `build/overlay/dmtd_top.bit` and `.hwh` — the pair PYNQ wants — plus
`.xsa`, a Graphviz block diagram, and utilisation and timing reports.

The build **refuses to publish a bitstream that fails timing**. The first
build of this design closed at WNS = −4.275 ns and still wrote a `.bit`, which
is the exact failure this check exists to prevent: such a bitstream loads,
mostly works, and is wrong occasionally and unrepeatably.

Options:

| flag | effect |
|---|---|
| `-synth_only` | stop after synthesis |
| `-jobs N` | parallel jobs (default 8) |
| `-bench` | add a JTAG-to-AXI master, for bring-up. Writes to `build/bench/` |
| `-plclk` | implies `-bench`, and clocks the AXI fabric from H16 via an MMCM with a tied reset, so nothing in the PL depends on the PS. **Plug in an Ethernet cable first** — H16 is the Ethernet PHY's CLK125, not an oscillator |

`-bench` and `-plclk` are debug builds and are never the delivered overlay: an
unauthenticated AXI master reachable over JTAG is a tool, not a feature.

## Simulate

```sh
vivado -mode batch -source gateware/sim.tcl
```

The testbench drives the real AXI4-Lite handshake — offering AW and W in the
same cycle, the way SmartConnect does — and checks the thing that actually
matters: that the **difference** between two channels' timestamps equals the
number of helper cycles between their edges. It also checks channel mapping,
the register map, liveness, the helper-frequency estimator, and that ALIVE
drops when the helper stops.

It exists because it found a real bug. See "The write bug" below.

## Bring-up on hardware

```sh
vivado -mode batch -source gateware/build.tcl -tclargs -plclk
vivado -mode batch -source gateware/bringup.tcl
```

This needs only the USB cable. It programs the PL and drives the measurement
core from a JTAG-AXI master, so it works on a board with no SD card, no
console and no network — which is the state a new board is usually in.

With nothing plugged into the front-end header there is no helper clock, so
`ALIVE` reading 0 is a **pass**: it means the helper watchdog works. What gets
tested is identity, the address map, and the write path.

### If `bringup.tcl` says there is no debug core

The bitstream contains one, so this means its debug hub is not answering,
which means **its clock is not running**. In the `-bench` build the fabric is
clocked by the PS's `FCLK_CLK0`, and `FCLK_CLK0` only runs once something has
configured the PS — an FSBL from the SD card, or `ps7_init` over JTAG. So this
message means the board has not booted: check that an SD card is in the slot
and that the JP4 boot-mode jumper selects SD rather than JTAG.

`-plclk` is the way in while that is true. It clocks everything from H16
instead, which needs nothing from the PS — but **H16 is the Ethernet PHY's
CLK125, not an oscillator**, so put a cable in the Ethernet jack first or the
PHY will stop and restart the clock about once a second.

## On the PYNQ

```sh
scp build/overlay/dmtd_top.bit build/overlay/dmtd_top.hwh xilinx@<board>:~/gpsdo-dmtd/
scp -r driver board/* xilinx@<board>:~/gpsdo-dmtd/
ssh xilinx@<board> 'cd ~/gpsdo-dmtd && ./pynq-run run_selftest.py'
```

```python
import driver
from driver import attach
from pynq import Overlay

ol = Overlay('dmtd_top.bit')          # the .hwh must sit next to it
d  = attach(ol)                       # NOT ol.dmtd_capture_0 -- see below
d.selftest()
d.phases_ps()                         # ps of each GPSDO vs the null channel
```

**Use `attach(ol)`, not `ol.dmtd_capture_0`.** The driver binds correctly by
VLNV — `ol.ip_dict['dmtd_capture_0']['driver']` is `DmtdCapture` — but pynq
3.0.1 also invents an empty *hierarchy* with the same name as the IP, and
`_IPMap.__getattr__` checks hierarchies before IP, so the attribute returns an
empty `DocumentedHierarchy`. Seen with a `module_ref` IP; the packaged
`axi_iic` in the same design is fine. `driver/dmtd.py`'s `attach()` docstring
records what was ruled out. See `board/README.md` for the three PYNQ 3.0
environment traps (`pynq` is in a virtualenv, `XILINX_XRT` is not inherited by
`sudo`, overlay loading needs root); `board/pynq-run` handles all three.

`driver/` is a package: copy it to the board next to the bitstream. Its tests
run anywhere, with no board and no PYNQ installed:

```sh
python3 -m unittest discover -s gateware/driver -t gateware
```

## Register map

AXI4-Lite, 32-bit, 4 kB, at `0x43C0_0000`.

| offset | | |
|---|---|---|
| `0x000` | R | `ID` = `0x444D5444` ("DMTD") |
| `0x004` | R | `VERSION` = `{maj, min, N_BEAT, N_PPS}` |
| `0x008` | RW | `CONTROL`: write bit 0 to zero the counter and all edge counts. Reads back a bit that toggles on each such write |
| `0x00C` | R | `HELPER`: PS clocks per 2²⁰ helper cycles; 0 means no helper |
| `0x010` | R | `LIVE_LO` — free-running helper counter, refreshed every ~102 µs |
| `0x014` | R | `LIVE_HI` |
| `0x018` | R | `ALIVE`: bit 0 = the helper clock is running |
| `0x01C`, `0x020` | R | `LIVE_PS_LO/HI`: the PS counter when `LIVE` was last refreshed (v1.1) |
| `0x024` | R | `FIFO_COUNT` (v1.2): events waiting `[15:0]` (a lower bound); bit 30 = empty; bit 31 = the FIFO is still in reset |
| `0x028` | R | `FIFO_LO`: the head event's `counter[31:0]`; does not pop |
| `0x02C` | R | `FIFO_HI`: the head event's `{seq[5:0], pps[11:0], heartbeat, beat[12:0]}`; **reading it pops**; `0xFFFFFFFF` when empty |
| `0x030` | R | `FIFO_DROPS`: events not written because the FIFO was full (refreshed with `LIVE`) |
| `0x034` | R | `FIFO_MAX`: the most events ever waiting since the last `CONTROL` clear |
| `0x200 + 16n + 0` | R | channel *n* timestamp, low word |
| `0x200 + 16n + 4` | R | channel *n* timestamp, high word |
| `0x200 + 16n + 8` | R | channel *n* edge count, free-running, wraps at 2³² |

`n = 0..12` are the beats, `n = 16..27` are the pps returns. Channel 12 is
the null channel: the helper against itself through an identical signal path,
which is the instrument's own noise floor and the thing to subtract.

Read the timestamp **and** the count together. The count says how many edges
have happened since you last looked, so polling from Python at 10 Hz loses
time resolution but never returns a stale or ambiguous phase. Every multi-word
read in the driver is retried until it is self-consistent, because the helper
domain can update a timestamp between two AXI transactions.

## The scale factor

One helper cycle of beat displacement is `T_helper / N_GAIN` = **12.3425 ps**
of input phase — the *helper* period divided by the gain, not the signal
period. The identity that settles it: shifting an input by exactly one 10 MHz
cycle is unobservable, so one whole beat period of displacement must be
exactly 100 ns of input phase. A beat period is `F_HELPER/F_BEAT` = 8102.1
helper cycles, **not** `N_GAIN` = 8101.1, which is the time-stretch gain and a
different quantity that sits right next to it. `gen/design.py` had this wrong
by 123 ppm — not noise, a scale error, so it grows with the phase being
measured (6 ps at a 50 ns reading). Corrected 2026-09-13.

## The write bug

The AXI write decode compared the incoming write data against `awaddr_q`, the
registered write address — in the same cycle that `awaddr_q` was being written
by a non-blocking assignment. SmartConnect offers AW and W together, so the
decode always saw the *previous* transaction's address: every write went to
the address of the write before it, and the **first** write of a session
compared against the reset value and was silently dropped. `BRESP` was `OKAY`
throughout, so nothing anywhere reported a problem.

The fix accepts the two channels independently into their own holding
registers and decodes only once both have arrived. The testbench makes the
first CONTROL write of the simulation a real test, and `bringup.tcl` checks
the same thing on silicon through the CONTROL toggle-bit readback.

## Status

Verified on a real PYNQ-Z2 (PYNQ 3.0.1, kernel 5.15.19-xilinx-v2022.1):

* the overlay loads through `pynq.Overlay`, `fclk0` reads 100.000000 MHz, and
  the `.hwh` parses with `dmtd_capture_0` at `0x43C00000` and `axi_iic_0` at
  `0x41600000`;
* `ID` reads `0x444D5444` and `VERSION` reads v1.0 / 13 beats / 12 pps;
* `selftest()` reports the helper stopped and every beat channel dead, which
  is the correct answer with nothing plugged in;
* the AXI write path, the address map and `axi_iic` were checked over JTAG
  before that (`bringup.tcl`, 13/13).

**Round 39: the first fabricated board**, on a second PYNQ-Z2 running PYNQ
3.1.1 (kernel 6.6.10-xilinx-v2024.1) with the same Vivado 2022.1 bitstream,
unchanged: all eleven I²C devices answer, the DAC is made safe, the Si5351
locks, the eight thermometers and the 1-Wire bridge read, and a function
generator on unit 11 gives a clean 1243 Hz beat at ~45 ps rms per edge
(`board/beats.py`).  Two things found there, both now in the driver:

* **The helper output runs at 2 mA** (`i2c_devices.IDRV_HELPER`).  At 8 mA,
  fractional PLLA cycle-slipped ~650 times a second, 40 ns each, with LOL
  clear -- 0 clean starts in 10.  Round 39 chose 4 mA; round 40, with HO
  driving a 50 ohm cable, found 4 mA slipping 900-1400/s whenever CLK1 ran
  at 4 mA or more, and 2 mA clean in every CLK1 setting and for 600 s
  straight.  `helper_slips()` counts slips on the pair register;
  `selftest()` and `bringup.py` check it; `board/si_watch.py` watches both
  PLLs for as long as you like.
* **An unplugged squarer is not quiet.**  It sits still, chatters, or
  oscillates at ~0.57 MHz (1.0 MHz once), and `channel()`'s consistent-read
  retry gave up on it and killed the selftest.  `selftest()` now counts with
  single reads, `snapshot()` returns a None timestamp for such a slot, and
  `classify_beat_rate()` says what a rate means.

## Not done yet

* **A deglitcher in `dmtd_capture.v`.**  Round 39's first real beats chatter:
  2-6 rising edges per transition while the input's phase slides through the
  helper's sampling instant.  The core timestamps every rising edge and keeps
  the last, so a slot's timestamp can come from the FALLING transition's
  chatter, half a beat period (~50 ns of input phase) away from the rising
  one, and `phases_ps()` can jump by that much.  Section 10 of the design log
  planned a K-of-K deglitcher and first/last edge sums; v1.1 has neither.
  Until it does, judge beats with `board/beats.py`, not with the counts.
* **The beat's scale factor is nominal.**  `T_RES_PS` assumes the design beat;
  a helper `x` ppm off moves the beat by ~10 Hz per ppm and the ps-per-cycle
  with it (2 % for the TCXO's 2.5 ppm).  Use the measured beat period.
* **Consider packaging the RTL as a proper IP** (`ipx::package_project`)
  rather than a module reference, which is the candidate permanent fix for the
  `attach()` workaround above. Test it against that symptom rather than
  assuming it cures it.
