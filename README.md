# GPSDO-PYNQ-Z2

**Compare up to 13 GPS Disciplined Oscillators: 10 MHz and 1PPS**

A board for a [PYNQ-Z2](http://www.pynq.io/boards.html) that measures the phase of thirteen 10 MHz references
against each other in 12 ps steps, with a floor below a picosecond. Rev A was built and measured in October 2026.
**Rev B is built, was measured on the bench for two weeks, and since December 2026 records thirteen GPSDOs at
once.**

<a href="photos/20261104_133241.jpg"><img src="docs/images/photos/20261104_133241.jpg" alt="The rev A board from above: thirteen numbered 10 MHz inputs and twelve 1 pps inputs around a central clock distribution, with a red strap wire and blue resistors added by hand"></a>

Rev A after its bench life: the red wire and the blue resistors are the repairs.

<table>
<tr>
<td width="50%"><a href="photos/20261007_082534.jpg"><img src="docs/images/photos/20261007_082534.jpg" alt="The board on a PYNQ-Z2 on a bench, cabled to signal generators and a scope"></a></td>
<td width="50%"><a href="photos/20261008_092541.jpg"><img src="docs/images/photos/20261008_092541.jpg" alt="The same bench a day later, with more generators"></a></td>
</tr>
<tr><td colspan="2">Rev A on its PYNQ-Z2, being measured against generators and a scope, October 2026.</td></tr>
</table>

Rev B, as drawn in KiCad:

<p><a href="docs/images/render-iso.png"><img src="docs/images/render-iso.png" alt="3D render of rev B" width="32%"></a> <a href="docs/images/render-top.png"><img src="docs/images/render-top.png" alt="Render of the front of rev B" width="32%"></a> <a href="docs/images/render-bottom.png"><img src="docs/images/render-bottom.png" alt="Render of the back of rev B" width="32%"></a></p>

Click any image to open it at full size.

## At a glance

| | |
|---|---|
| Inputs | 13 x 10 MHz and 12 x 1 pps, on SMA |
| Method | digital dual-mixer time difference (DDMTD), one helper clock for every channel |
| Step | 12.34 ps a count |
| Floor, rev B | two inputs, one source: time deviation 0.2-0.3 ps at 1 s, 0.05-0.11 ps from 30 s to 1000 s; Allan deviation 3-5e-12 at 1 s, 1-1.6e-15 at 3000 s (10 ms bins) |
| 1 pps | a 10 ns counter across all twelve |
| Host | PYNQ-Z2 (Zynq-7020), on its Raspberry Pi header; a Python driver |
| Board | 207 x 180 mm, 4 layers, 27 SMA jacks, 5 V from the PYNQ |
| Cost | about $246 for two assembled (rev B's estimate, bare boards extra) |
| Status | rev A: built, repaired by hand, measured. Rev B: built, brought up, measuring 13 GPSDOs at once (December 2026) |

The files in this repository are rev B. Rev A is the tag `GPSDO-PYNQ-Z2-revA` and
[`GPSDO-PYNQ-Z2-revA.zip`](GPSDO-PYNQ-Z2-revA.zip).

## How it works

![Thirteen 10 MHz inputs each go through a squarer and a flip-flop clocked by one helper clock; the slow beats go to a counter in the FPGA](docs/images/readme_ddmtd.svg)

- **A helper clock 1234.4 Hz away from 10 MHz** samples every input in a flip-flop.
- **Each input comes out as a 1234.4 Hz beat** with the same phase, stretched 8101 times in time.
- **A plain counter in the FPGA** times the beat edges. No carry chains, no calibration: one count is 12.34 ps.
- **The helper is common to every channel**, so its own noise cancels when two channels are compared.
- **Only slow beats cross to the FPGA.** The 10 MHz never leaves the board.

## What the board can measure

One oven oscillator was split into four inputs, so the inputs agree and what is left is the board. It was
recorded on the bench in November 2026: 4 h unbroken, every beat edge, and 76 h of 20 s means every 5 minutes.

| two inputs, one source | measured |
|---|---|
| One beat edge | 6.0-9.5 ps rms. The spread is the bench source's (REVC_NOTES C3): a pair whose phase sits on its 2-count grid reads 6.0 |
| Time deviation | 0.2-0.3 ps at 1 s, 0.06-0.07 ps at 30 s, 0.07-0.11 ps at 1000 s, 0.2-0.7 ps at 3 h |
| Allan deviation, 10 ms bins | 3.1-4.6e-12 at 1 s, 1.0-1.6e-15 at 3000 s: white phase noise throughout |
| Temperature | 1.4-2.6 ps per kelvin per pair, partly the cables and splitter |

Here is that floor under each unit rev B measured in the basement. It is one channel's share, the median of six
pairs, since two independent oscillators sweep through every phase offset:

![Allan deviation of each unit alone over rev B's floor, in three groups, with each unit's ratio to the floor below](analysis/floor_compare_revb/floor_revb_adev.png)

![Time deviation of each unit alone over rev B's floor](analysis/floor_compare_revb/floor_revb_tdev.png)

- **Up to 0.1 s the board limits almost every unit.** At 10 and 100 ms, ten of the thirteen are within
  0.8-3.4x of the floor. The exceptions are the HP 10811B (15x), the Rb (3-4x) and a chattering input (5-42x).
- **At 1 s the three best lab units are still within 3x.** These are the ZYT, the TF-GNSSDO and the TM-4.
  The drone candidates are 13-90x above the floor.
- **From 10 s every unit is at least 5x the floor, from 100 s at least 50x.** At one minute the closest is
  45x; at an hour, 60 000x. The 1 min to 1 h wander is the oscillators', not the board's.
- Rev B's co-phased pair matches rev A's within 10 %. Rev A's curve was a co-phased pair, so it sits 1.6x
  under rev B's median. Rev A's other pairs were 4-12x worse; it had five helper buffers, where rev B has one
  tree (rev A's results: [`REVA_RESULTS.md`](REVA_RESULTS.md)).
- Figures and tables: [`analysis/floor_compare_revb/`](analysis/floor_compare_revb/README.md). The bench
  runs: [`analysis/revb_longrun/`](analysis/revb_longrun/README.md), with
  [`revb_night1/`](analysis/revb_night1/README.md), [`revb_night2/`](analysis/revb_night2/README.md) and
  [`revb_tests/`](analysis/revb_tests/README.md).

## Rev B: thirteen GPSDOs at once

Thirteen 10 MHz references, from drone-sized GPSDOs to a rubidium, all on one rev B board,
every beat edge and every pps edge recorded. The plan is in [`CAMPAIGN_202612.md`](CAMPAIGN_202612.md); the
units, with prices and specifications, are in [`GPSDO_UNITS.md`](GPSDO_UNITS.md); their quirks, with the evidence, in
[`GPSDO_QUIRKS.md`](GPSDO_QUIRKS.md).

### The set-up

<a href="analysis/photos/20261209_144026crop_web.jpg"><img src="analysis/photos/20261209_144026crop_web.jpg" alt="From above, in the basement: a steel sheet on a table carrying the rev B board on its PYNQ-Z2 in the middle, a USB hub, about a dozen boxed and bare-board GPSDOs, their power adapters, thin tan coax from every unit to the board, and about a dozen GPS antennas round the edge"></a>

Everything rides on one steel sheet: the units, their GPS antennas, power, the rev B board, its PYNQ-Z2 and
a USB hub for the units' serial ports. So the cabling did not change between the basement and the roof.
Above: the basement, 2026-12-09, uncovered.

<table>
<tr>
<td width="50%"><a href="analysis/photos/20261210_150336_web.jpg"><img src="analysis/photos/20261210_150336_web.jpg" alt="On the roof: the same sheet under brown paper taped down, on black rubber mats, with an extension cord, in low afternoon sun"></a></td>
<td width="50%"><a href="analysis/photos/20261210_152203_web.jpg"><img src="analysis/photos/20261210_152203_web.jpg" alt="Twenty minutes later: cardboard boxes stand round the antennas, brown paper drapes over them, and the sides are open for air"></a></td>
</tr>
<tr><td colspan="2">The roof of Parsons, 2026-12-10. Left, 15:03 PST: under brown paper, which trapped the sun's heat. Right, 15:22 PST: boxes over the antennas and the paper over them, its sides open for air, much as it has run since.</td></tr>
</table>

<a href="analysis/photos/20261210_150415_web.jpg"><img src="analysis/photos/20261210_150415_web.jpg" alt="A 360-degree panorama of the roof: the covered set-up in the middle of a white membrane roof, a parapet round it, HVAC units, ducts on stands, a stair housing, eucalyptus trees and mountains to the north"></a>

The roof all round. The parapet, the stair housing and the trees block the sky only near the horizon.
More on the photos: [`analysis/photos/`](analysis/photos/README.md).

### In the basement, with no GPS signal (2026-12-10)

The control run: 13.7 h unbroken, no unit able to lock, so each shows its own oscillator.
Findings: [`FINDINGS.md`](analysis/baseline_20261210/FINDINGS.md); data and method:
[`analysis/baseline_20261210/`](analysis/baseline_20261210/DATASET.md).

![Allan deviation of each unit alone (three-cornered hat), undisciplined, in three groups: drone candidates, lab GPSDOs and the Rb, the others](analysis/baseline_20261210/fig2_adev.png)

![Time deviation of each unit alone, undisciplined](analysis/baseline_20261210/fig3_tdev.png)

![Each unit's frequency against the Rb over the night, one point a minute, with the thermometers](analysis/baseline_20261210/fig1_freq_wander.png)

- The four drone candidates are 100 to 1000 times worse than the lab units beyond a few seconds, and
  follow temperature at tens of ppb per degree.
- The TM-4 and the ZYT are the quietest from 1 to 30 s, the Rb from 30 to 300 s; drift rules beyond.

### On the roof, GPS-locked (from 2026-12-10)

Recording since 22:36Z on the roof of Parsons, every unit locked within an hour. The plots
below cover the first 7.2 h with every unit locked and nothing changed: 23:40Z to 06:52Z
(15:40 to 22:52 PST). At 06:52:57Z the TM-4 was set to Auto Survey, and no plot crosses a
settings change ([`SETTINGS_TESTS.md`](analysis/roof_20261210/SETTINGS_TESTS.md)). Data and
method: [`analysis/roof_20261210/`](analysis/roof_20261210/) (`roof.py`, `plot_roof.py`,
`sky.py`; summary in `roof_summary.txt`).

![Allan deviation of each unit alone (three-cornered hat), GPS-locked on the roof, in three groups](analysis/roof_20261210/fig2_adev.png)

![Time deviation of each unit alone, GPS-locked on the roof](analysis/roof_20261210/fig3_tdev.png)

![Each unit's time error against the TF-GNSSDO-10 over the night, 10 s means](analysis/roof_20261210/fig5_time_error.png)

![Each unit's frequency against the TF-GNSSDO-10, one point a minute, with the thermometers](analysis/roof_20261210/fig1_freq_wander.png)

- **The ZYT and the TF-GNSSDO-10 are the quietest locked units:** ADEV 3-5e-12 at 10 s and
  1e-12 to 1e-11 at 1000 s.
- **The TM-4 in Dynamic mode was not.** Its ADEV is about 2e-10 at 1 s, some 40 times the ZYT's,
  although in the basement, free-running, it was among the quietest from 1 to 30 s.
  - In Dynamic mode it fixes its position every second, from 5-9 satellites at HDOP 2-5. Its
    height wandered by 7 m rms, about 25 ns of timing error that its loop has to average out.
  - Since 06:52Z it is in Static, by Auto Survey; the next plots will show the difference.
- **Time error over the night:**
  - The TM4313, the ZYT and the TM-4 stay within about 50 ns of each other.
  - The BG7TBL green+silver walks off steadily, -1.9 us in 7 h, and is never pulled back: its
    loop holds frequency, not phase, here (-0.075 ppb against the TF).
  - The taped PLL-GPSDO board walks +540 ns.
  - The LBE-1421 cart fell to -800 ns at 16:40 PST and has been climbing back since.
- **The drone candidates:**
  - The LBE-1421s are about 5e-11 at 1 s and 1e-10 from 10 to 100 s.
  - The PLL-GPSDO boards are about 2e-11 at 1 s.
- **Not trustworthy at long tau:**
  - The Amazon unit's frequency jumps by up to ±20 ppb from minute to minute.
  - Unit 9 (the black-box PLL-GPSDO) resets itself in daylight: its 10 MHz drops for ~1.1 s and its PPS
    for ~5 s together, and its 10 MHz then wanders up to ~1 ppm for 10-30 min. 29 resets on the roof by
    2026-12-11 15:30 PST, all in daylight. (This was first taken for a loose cable.)

![Rev B's floor under each unit on the roof, ADEV](analysis/floor_compare_revb/floor_revb_adev_roof.png)

#### After the TM-4's survey: Dec 11, 03:40 to 07:13 PST (11:40Z to 15:13Z)

The second stretch with nothing changed: 3.5 h, after the TM-4 finished its survey and went to
Static by itself (01:39 PST) and after the TM4313's serial messages were put back as it came
(02:14 PST). The BG7TBL green+silver keeps its extra NMEA and UBX messages, which made no
difference to its 10 MHz (`nmea_check.txt`, fig. 10). Made by `roof.py` with OUT `roof_b.json`
and `ROOF_JSON=roof_b.json plot_roof.py` (figures `*_b.png`).

![Allan deviation of each unit alone, after the TM-4's survey](analysis/roof_20261210/fig2_adev_b.png)

![Each unit's time error against the TF-GNSSDO-10, after the TM-4's survey](analysis/roof_20261210/fig5_time_error_b.png)

![Each unit's frequency against the TF-GNSSDO-10, after the TM-4's survey](analysis/roof_20261210/fig1_freq_wander_b.png)

- **The TM-4 in Static is 5-8 times quieter than it was in Dynamic** at every tau: 4.3e-11 at 1 s
  (2.0e-10 before), 1.2e-11 at 10-100 s, and 7e-13 at 3000 s, near the ZYT's 5e-13. Its time
  error stays within 28 ns peak to peak of the TF for the 3.5 h.
- **The ZYT and the TF stay the quietest:** about 5e-12 at 1 s. The TM-4 and the ZYT move
  together against the TF (fig. 5, middle): that shared wander is the TF's own.
- **The TM4313** is a little noisier than in the first stretch (9e-11 at 100 s, against 5e-11).
  Its four large jumps were all before this stretch (01:00 to 03:03 PST); at 05:56 PST it moved
  only -0.8 then +0.6 ppb, with no PPS lost.
- **The BG7TBL green+silver still walks off,** about 250 ns an hour, as it has every hour since
  it locked.
- **Unit 9's channel is clean in this stretch** (6e-12 at 1 s, against 7e-9 when it chattered).
- **The Amazon unit's frequency still jumps:** one step of about 1.4 us in phase at 05:52 PST.

#### The three-cornered hat, redone for units that all follow GPS (2026-12-11)

The hat above (figs 2-3) splits each pair's noise using the two quietest references at each
tau, and those are usually GPSDOs. The hat assumes its three oscillators are independent; GPSDOs
are not, since they all follow the same satellites. Its estimate is the covariance of the unit's
two pairs, and **if either reference is a GPSDO, the GPS part the units share cancels from it.**
So a GPSDO is measured against true time only with *both* references free-running: the HP
10811B and the Rb. `roof.py` now also does that (`hat2.py`):
- The HP became a reference, and every pair goes onto one 100 ms grid.
- The HP's and the Rb's linear drift is removed.
- Each point gets a 1-sigma bar from its equivalent degrees of freedom (Greenhall), or becomes
  an upper bound where the hat cannot separate the unit.
- cov(u - Rb, b - HP) over pairs of GPSDOs measures the shared GPS part directly.

The old curves are unchanged. Top row: the old hat; bottom row: the new one (dots against true
time, dashed the unit's own part).

![The three-cornered hat two ways, ADEV, 15:40 to 22:52 PST Dec 10](analysis/roof_20261210/fig12_hat_adev.png)

![The same, 03:40 to 07:13 PST Dec 11](analysis/roof_20261210/fig12_hat_adev_b.png)

TDEV: [`fig13_hat_tdev.png`](analysis/roof_20261210/fig13_hat_tdev.png),
[`fig13_hat_tdev_b.png`](analysis/roof_20261210/fig13_hat_tdev_b.png).

- **Almost every unit comes out the same both ways, within its bars, up to 1000 s.** That
  covers the drone candidates, the TM4313, the BG7TBLs and the TM-4 in Dynamic. Their own noise
  is far above anything they share.
- **The quiet lab units become upper bounds at 1000 s and beyond.** Against true time:
  - the ZYT is below 1.9e-12 at 1000 s in stretch a and below 1.0e-12 in stretch b, where the
    old hat said 1.1e-12 and 6.5e-13;
  - the TF is below 3.9e-12 in stretch b, the TM-4 in Static below 3.0e-12.
  - These are the limits of the two free-running references, not of the units: the Rb is 7.7e-13 at
    1000 s in stretch b and only bounded, below 1.9e-12, in stretch a.
- **The HP 10811B is still settling after being powered on for the roof.** Its drift was
  +3.0e-9 per day in stretch a and +1.3e-9 in stretch b. With a linear drift removed it is
  4e-12 at 3000 s in stretch b, but in stretch a its settling bends the line and it stays above
  1e-11.
- **The shared GPS part is not resolved, so it is bounded:**
  - stretch b: below 1.6e-12 at 10 s, 4.4e-12 at 100 s and 2.8e-12 at 1000-3000 s;
  - stretch a, where the HP was drifting faster: below 3.7e-12, 7.5e-12 and 8.7e-12.
- **TDEV beyond about 1000 s is now bounds for every unit.** In 3.5-7 h those taus rest on a
  handful of samples (edf 2-10). The old curves' sharp drops at the longest taus were that.
- **The 60 h untouched stretch** (to Dec 14 00:00Z) will tighten all of it: a pair's ADEV at
  3000 s goes from about ±34 % (3.5 h) to about ±6 % (72 h).

#### Does the board's noise depend on the offset between two inputs? (2026-12-11)

The board times every channel against one helper. As in JPL's analyzer, which times every
channel against one offset oscillator, the helper's noise cancels between two channels only
where their beat edges fall close together. Two inputs an offset d apart cross the helper
d x 8100 apart in time, up to 0.4 ms. The bench floor used pairs 25-270 ps apart, but every
roof pair sits at its own offset, up to 50 ns. The BG7TBL green+silver gives a sweep for
free: it runs 7e-11 low, so its offset to every locked unit passes through 0-100 ns every
24 minutes (`offset_sweep.py`, 1089 chunks).

![Each of unit 7's pairs: noise per transition and per 10 ms bin, against the offset](analysis/roof_20261210/fig14_offset_sweep.png)

- **Per 10 ms bin there is a modest real effect.** For every clean partner the pair's noise is
  3.5-3.6 ps below about 0.1 ns and 3.9-4.0 ps by 2-5 ns, then flat to 50 ns. That is about
  1.7 ps added in quadrature once the beat edges are more than ~1 us apart: the helper's fast
  (PLL-band) noise stops cancelling, while its slower noise still cancels out to 0.4 ms.
- **Per transition it is hidden** under unit 7's own ~12 ps.
- **So a roof pair's floor at 10 ms can be up to about 20 % above the bench's,** whose pairs sat on the
  rising part. Nothing moves in the 1 min-1 h band. F1 should run at two offsets
  ([`PAPER_PLAN.md`](PAPER_PLAN.md) section 7).

#### The antennas and the sky

These come from the receivers' own serial logs (`sky.py`). The LB Mini's come from its u-blox
binary messages, logged from 07:37Z (23:37 PST). The PLL-GPSDO boards and the Amazon unit are not
logged. Each receiver has its own antenna, all on one steel sheet:

- The TM-4: the large white cone antenna bought with it.
- The ZYT: the white UFO-shaped antenna.
- The two LBE-1421s: medium-sized u-blox multi-channel pucks.
- The LB Mini: the small antenna that came with it (Leo Bodnar logo).
- All the others: small generic magnetic antennas.

So C/N0 compares antenna and receiver together. The receivers and the serial commands that work
are in [`GPSDO_UNITS.md`](GPSDO_UNITS.md#gnss-receivers-antennas-and-serial-commands-roof-2026-12-11).

![Where each receiver puts its antenna: means, hourly means, 95 % ellipses, and heights](analysis/roof_20261210/fig6_positions.png)

![The sky over the roof: every tracked satellite's track, coloured by C/N0, six receivers](analysis/roof_20261210/fig7_sky.png)

![C/N0 against each receiver's own elevation curve, on the sky, and by azimuth below 30 degrees](analysis/roof_20261210/fig8_sky_residual.png)

![Satellites used, HDOP and C/N0 of each receiver over the night](analysis/roof_20261210/fig9_gnss_time.png)

- **Positions:**
  - Every receiver places its antenna within 1.6 m of the ZYT's surveyed position, and each
    one's 95 % scatter is a few metres. The real antennas are 10-60 cm apart, so the spread is
    the receivers' own error.
  - The LB Mini's scatter is the smallest, 0.26 by 0.20 m (and 0.3 m in height). It is a
    stationary-model u-blox M8 holding its position, not surveying.
  - Heights agree within 4 m, except the TM-4's: 13 m high, with 7 m rms scatter.
- **The sky:**
  - All six receivers are 6-9 dB weak toward the ESE (azimuth 90-120 deg) below 30 deg
    elevation, and somewhat weak to the NE at 30-40 deg. Something on the roof is in the way
    there.
  - The empty region to the north is normal at 34 deg N: no GPS satellite passes there. The
    Mini's GLONASS satellites cross part of it.

## What rev A got wrong

| fault | on rev A | in rev B |
|---|---|---|
| The synthesizer slipped cycles while reporting lock | cured by a lower output drive, in software | a synthesizer with a proper clock input |
| Inputs with nothing plugged in oscillate | resistors added by hand | a parking jumper on every input |
| The analog 3.3 V had no plane | a strap wire | a plane |
| The 10 MHz monitor output leaks into the channels | kept at low drive | isolated |
| Five helper buffers: channels differ by group | measure within a group | one fan-out tree |

All of it, with the measurements: [`REVB_CHANGES.md`](REVB_CHANGES.md). Rev A's own floor:
[`REVA_RESULTS.md`](REVA_RESULTS.md).

## Made with an AI

This was Jason's first board designed with an AI.

- **Nothing is drawn by hand.** About 18,000 lines of Python and Verilog generate the nineteen schematic
  sheets, place every part, route every track, and write the release, the handbook and the gateware.
- **The whole conversation is kept**: 46 rounds of prompts and answers, mistakes included, in
  [`docs/DESIGN_LOG.md`](docs/DESIGN_LOG.md).
- **Three other models reviewed it** before the order: [`design_review/`](design_review/README.md).

What it took to get a working board:

| what went wrong | how it was found |
|---|---|
| A release with no ground planes and no mounting holes passed every check | looking at a render |
| "0 violations" hid 598 errors | making the design-rule check ask more |
| Part rotations for assembly were wrong for six rounds | JLCPCB's own placement preview, the only authority |
| The synthesizer slipped while "locked" | the first real signals on the bench |

| | dates | days |
|---|---|---|
| Rev A design, to the order at JLCPCB | 2026-09-08 to 2026-09-15 | 8 |
| Rev A bring-up and measurement | 2026-09-30 to 2026-10-10 | 11 |
| Rev B design | 2026-10-09 to 2026-10-10 | 2 |
| Rev B ordered | 2026-10-22 | |

Jason Gallicchio, with Claude (Anthropic's Opus 5, Fable 5.1 and Opus 5.5, in Claude Code).

## What is here

| path | what |
|---|---|
| `*.kicad_sch`, `GPSDO-PYNQ-Z2.kicad_pcb` | the KiCad project, rev B |
| [`HANDBOOK.md`](HANDBOOK.md) | every connector, jumper and test point, and how to bring a board up |
| [`mfg/release/`](mfg/release/) | what was uploaded to JLCPCB: Gerbers, BOM, placement |
| [`gateware/`](gateware/README.md) | the Verilog, the Vivado build, the Python driver, the bench programs |
| [`PYNQ_SETUP.md`](PYNQ_SETUP.md) | from a blank SD card to a board that records unattended: system, services, network, data |
| [`CAMPAIGN_202612.md`](CAMPAIGN_202612.md) | the December 2026 campaign: a basement baseline, then a week on a roof |
| [`PAPER_PLAN.md`](PAPER_PLAN.md) | the month to the paper: what is in hand, the clean-source floor, the tests still to run |
| [`GPSDO_UNITS.md`](GPSDO_UNITS.md) | the thirteen oscillators: maker, purchase date and price, specifications, first lock on the roof |
| [`GPSDO_QUIRKS.md`](GPSDO_QUIRKS.md) | every odd behaviour of the units and of the measurement system, with evidence and what the analysis must do about it |
| `gen/`, `pcb/`, `mfg/` | the scripts that generate the design (`python3 build.py`) |
| [`analysis/`](analysis/floor_compare_revb/README.md) | rev B's floor under the units; the bench runs; the basement and roof runs |
| [`REVA_RESULTS.md`](REVA_RESULTS.md) | rev A's floor, against the RFSoC 4x2 (October 2026) |
| [`docs/DESIGN_LOG.md`](docs/DESIGN_LOG.md) | the design log: every prompt and answer |
| [`photos/`](photos/README.md) | rev A on the bench |
| [`analysis/photos/`](analysis/photos/README.md) | the December 2026 set-up, in the basement and on the roof |

The board grew up in a private repository of the research group. Its commits are here; vendor datasheets are
not. Commit hashes quoted in the documents are the old ones: [`docs/COMMIT_MAP.tsv`](docs/COMMIT_MAP.tsv).

## Licence

Hardware under CERN-OHL-P-2.0, software under MIT: [`LICENSE`](LICENSE).
