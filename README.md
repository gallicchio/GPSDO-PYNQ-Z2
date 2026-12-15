# GPSDO-PYNQ-Z2

**Compare up to 13 GPS Disciplined Oscillators: 10 MHz and 1PPS**

A board for a [PYNQ-Z2](http://www.pynq.io/boards.html) that measures the phase of thirteen 10 MHz references
against each other in 12 ps steps, with a floor below a picosecond. Rev A was built and measured in October 2026.
**Rev B is built, was measured on the bench for two weeks, and since December 2026 records thirteen GPSDOs at
once on a roof.**

<a href="photos/20261214_160435_revB_on_table.jpg"><img src="photos/20261214_160435_revB_on_table_web.jpg" alt="The rev B board from above, assembled: thirteen 10 MHz SMA inputs and twelve 1 pps SMA inputs in two columns either side of the helper clock's fan-out down the middle, five green terminal blocks for external thermometers along the top, the power jack at the top right, and the outline of the PYNQ-Z2's 2x20 socket at the bottom right"></a>

Rev B: the second of the two boards (the first is on the roof). The 10 MHz inputs are in the inner columns, the
1 pps inputs in the outer ones, and the helper clock runs down the middle. The PYNQ-Z2 plugs in underneath, on
the 2x20 socket at the bottom right. Click any image to open it at full size.

Rev B, as drawn in KiCad:

<p><a href="docs/images/render-iso.png"><img src="docs/images/render-iso.png" alt="3D render of rev B" width="32%"></a> <a href="docs/images/render-top.png"><img src="docs/images/render-top.png" alt="Render of the front of rev B" width="32%"></a> <a href="docs/images/render-bottom.png"><img src="docs/images/render-bottom.png" alt="Render of the back of rev B" width="32%"></a></p>

## On the roof: thirteen GPSDOs at once

<table>
<tr>
<td width="50%"><a href="photos/20261210_150336_web.jpg"><img src="photos/20261210_150336_web.jpg" alt="On the roof: the steel sheet under brown paper taped down, on black rubber mats, with an extension cord, in low afternoon sun"></a></td>
<td width="50%"><a href="photos/20261210_152203_web.jpg"><img src="photos/20261210_152203_web.jpg" alt="Twenty minutes later: cardboard boxes stand round the antennas, brown paper drapes over them, and the sides are open for air"></a></td>
</tr>
<tr><td colspan="2">The roof of Parsons, 2026-12-10. Left, 15:03 PST: under brown paper, which trapped the sun's heat. Right, 15:22 PST: boxes over the antennas and the paper over them, its sides open for air, as it has run since.</td></tr>
</table>

<a href="photos/20261210_150415_web.jpg"><img src="photos/20261210_150415_web.jpg" alt="A 360-degree panorama of the roof: the covered set-up in the middle of a white membrane roof, a parapet round it, HVAC units, ducts on stands, a stair housing, eucalyptus trees and mountains to the north"></a>

The roof all round. The parapet, the stair housing and the trees block the sky only near the horizon.

<a href="photos/20261209_144026crop_web.jpg"><img src="photos/20261209_144026crop_web.jpg" alt="From above, in the basement: a steel sheet on a table carrying the rev B board on its PYNQ-Z2 in the middle, a USB hub, about a dozen boxed and bare-board GPSDOs, their power adapters, thin tan coax from every unit to the board, and about a dozen GPS antennas round the edge"></a>

Everything rides on one steel sheet: the units, their GPS antennas, power, the rev B board, its PYNQ-Z2 and a
USB hub for the units' serial ports. So the cabling did not change between the basement (above, 2026-12-09,
uncovered) and the roof. The units, with prices and specifications: [`GPSDO_UNITS.md`](GPSDO_UNITS.md); the
plan: [`CAMPAIGN_202612.md`](CAMPAIGN_202612.md); the photos: [`photos/`](photos/README.md).

## Rev A on the bench

<a href="photos/20261104_133241.jpg"><img src="photos/20261104_133241_web.jpg" alt="The rev A board from above: thirteen numbered 10 MHz inputs and twelve 1 pps inputs around a central clock distribution, with a red strap wire and blue resistors added by hand"></a>

Rev A after its bench life: the red wire and the blue resistors are the repairs.

<table>
<tr>
<td width="50%"><a href="photos/20261007_082534.jpg"><img src="photos/20261007_082534_web.jpg" alt="The board on a PYNQ-Z2 on a bench, cabled to signal generators and a scope"></a></td>
<td width="50%"><a href="photos/20261008_092541.jpg"><img src="photos/20261008_092541_web.jpg" alt="The same bench a day later, with more generators"></a></td>
</tr>
<tr><td colspan="2">Rev A on its PYNQ-Z2, being measured against generators and a scope, October 2026.</td></tr>
</table>

## One channel, from the SMA to the FPGA

<a href="docs/images/sch_chain_unit1.png"><img src="docs/images/sch_chain_unit1.png" alt="The schematic of unit 1's 10 MHz channel: the SMA input J101, a 51 ohm terminator on a jumper, a 0 ohm link, the 10 nF coupling capacitor, the unbuffered-inverter squarer U101 with its replica bias, the sampling flip-flop U102 and the retiming flip-flop U103, both clocked by the helper HCLK_00, and the output label BEAT_00, with shaded notes on the levels, the parts and where the beat goes"></a>

Unit 1's sheet ([`hardware/unit_01.kicad_sch`](hardware/unit_01.kicad_sch)). The 10 MHz input is terminated,
AC-coupled and squared, sampled by a flip-flop clocked by the helper at 10.0012344 MHz, and retimed. Out comes a
1234.4 Hz beat, `BEAT_00`, which goes to the Raspberry Pi header and the FPGA, where a counter times its edges.
The other twelve channels are the same. The shaded boxes are the schematic's own notes. The image is made by
[`docs/sch_chain.py`](docs/sch_chain.py).

## Results

Two runs so far: one night in the basement with no GPS signal, then the roof, GPS-locked, recording since
2026-12-10. **Every figure and table, by stretch and by group, is in
[`analysis/README.md`](analysis/README.md)**, with the status of the roof run, updated each morning.

### On the roof, GPS-locked

![Overlapping ADEV of each unit alone (three-cornered hat), GPS-locked on the roof, each in its best setting, every unit labelled](analysis/roof_20261210/fig_headline_adev.png)

Each unit alone, by the three-cornered hat, over 60 h (Dec 11-13) with nothing changed and the TM-4 in Static
after its survey. The drone LBE-1421 is from the next day, in FLL; the cart LBE-1421 stays in PLL until its own
FLL day is done (17:00 PST Dec 15, 01:00Z Dec 16).
- **The ZYT-Samsung and the TF-GNSSDO-10 are the quietest locked units:** 4.9e-12 at 1 s and 3.6-3.7e-12 at
  10 s. The ZYT-Samsung reaches 6.3e-13 at 3000 s, and the TM-4 in Static matches it from 1000 s.
- **The free-running rubidium is the quietest from 10 s to 1000 s.** The HP 10811B drifts beyond that.
- **The drone candidates** (solid lines) are 2e-11 to 2.6e-10 from 1 to 1000 s.
  - The PLL-GPSDO boards are 2e-11 at 1 s and 4-10e-11 from 10 to 100 s.
  - The drone LBE-1421 is 4e-11 from 1 to 10 s in FLL, 3.4 times better than in PLL at 10-20 s. From 130 to
    1000 s, PLL is better by up to 1.5 times.
  - The cart LBE-1421 is noisy when warm: 2.6e-10 at 100 s, from its afternoons in the sun.
- **Not trustworthy beyond 1 s:** the Amazon unit (its frequency jumps minute to minute) and unit 9 (it resets
  itself in the sun).
- **The board is not the limit.** Its floor (grey) is far below every unit from 1 s up.

### In the basement, free-running

![Allan deviation of each unit alone (three-cornered hat), undisciplined, every unit on one plot, each labelled](analysis/baseline_20261210/fig2_adev_all.png)

13.7 h with no GPS signal, so each unit shows its own oscillator.
- The four drone candidates are 100 to 1000 times worse than the lab units beyond a few seconds, and follow
  temperature at tens of ppb per degree.
- The TM-4 and the ZYT-Samsung are the quietest from 1 to 30 s, the Rb from 30 to 300 s; drift rules beyond.

### Temperatures, and the sky over the roof

![Temperatures on the roof for the whole run: the board's mean, five probes on the units, the outside air, and the sun on a flat surface below](analysis/roof_20261210/fig20_temps.png)

- **The board swings 16-23 K a day** under its cover, from 8-11 °C before dawn to 27-32 °C in the afternoon.
  The outside air at Brackett Field (KPOC) swings 9-14 K; the sun on the cover adds the rest.
- The probes on the units follow the board: the Vectron cans run 13-17 K above it, the LBE-1421s about 5 K,
  the Rb's case 4 K and the ZYT-Samsung's top 1 K; the table is 2 K below.

![Where each receiver puts its antenna: means, hourly means, standard-error ellipses, and heights](analysis/roof_20261210/fig6_positions.png)

![The sky over the roof: every tracked satellite's track, coloured by C/N0, six receivers](analysis/roof_20261210/fig7_sky.png)

![C/N0 against each receiver's own elevation curve, on the sky, and by azimuth below 30 degrees](analysis/roof_20261210/fig8_sky_residual.png)

![Satellites used, HDOP and C/N0 of each receiver over time](analysis/roof_20261210/fig9_gnss_time.png)

- **Every receiver's mean position is within 1.2 m of the ZYT-Samsung's surveyed one,** but they disagree by
  0.3-2 m, far more than their standard errors: each receiver has its own bias. The antennas are only 10-60 cm
  apart.
- **All six receivers are 5-8 dB weak toward the ESE below 30° elevation.** Something on the roof is in the way
  there. The empty region to the north is normal at 34° N.

**More:** [`analysis/README.md`](analysis/README.md) has every stretch's figures in three groups, each unit's
frequency against the Rb (basement) and the TF-GNSSDO-10 (roof), all the tables, the three-cornered hat redone
for units that all follow GPS, the board's floor, the methods from the literature, and the receivers' messages.
Every unit's quirks, with the evidence: [`GPSDO_QUIRKS.md`](GPSDO_QUIRKS.md).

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
[`hardware/GPSDO-PYNQ-Z2-revA.zip`](hardware/GPSDO-PYNQ-Z2-revA.zip).

## How it works

![Thirteen 10 MHz inputs each go through a squarer and a flip-flop clocked by one helper clock; the slow beats go to a counter in the FPGA](docs/images/readme_ddmtd.svg)

- **A helper clock 1234.4 Hz away from 10 MHz** samples every input in a flip-flop.
- **Each input comes out as a 1234.4 Hz beat** with the same phase, stretched 8101 times in time.
- **A plain counter in the FPGA** times the beat edges. No carry chains, no calibration: one count is 12.34 ps.
- **The helper is common to every channel**, so its own noise cancels when two channels are compared.
- **Only slow beats cross to the FPGA.** The 10 MHz never leaves the board.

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
| [`hardware/`](hardware/) | the KiCad project, rev B: nineteen schematic sheets, the board, the project's own symbols and footprints (`lib/`); rev A as a zip |
| [`HANDBOOK.md`](HANDBOOK.md) | every connector, jumper and test point, and how to bring a board up |
| [`mfg/release/`](mfg/release/) | what was uploaded to JLCPCB: Gerbers, BOM, placement |
| [`gateware/`](gateware/README.md) | the Verilog, the Vivado build, the Python driver, the bench programs |
| [`PYNQ_SETUP.md`](PYNQ_SETUP.md) | from a blank SD card to a board that records unattended: system, services, network, data |
| [`analysis/`](analysis/README.md) | the results in detail: rev B's floor; the bench, basement and roof runs |
| [`CAMPAIGN_202612.md`](CAMPAIGN_202612.md) | the December 2026 campaign: a basement baseline, then a week on a roof |
| [`PAPER_PLAN.md`](PAPER_PLAN.md) | the month to the paper: what is in hand, the clean-source floor, the tests still to run |
| [`GPSDO_UNITS.md`](GPSDO_UNITS.md) | the thirteen oscillators: maker, purchase date and price, specifications, first lock on the roof |
| [`GPSDO_QUIRKS.md`](GPSDO_QUIRKS.md) | every odd behaviour of the units and of the measurement system, with evidence and what the analysis must do about it |
| `build.py`, `gen/`, `pcb/`, `mfg/` | the scripts that generate the design (`python3 build.py`) |
| [`REVA_RESULTS.md`](REVA_RESULTS.md) | rev A's floor, against the RFSoC 4x2 (October 2026) |
| [`REVB_CHANGES.md`](REVB_CHANGES.md) | what changed from rev A to rev B, and why |
| [`REVC_NOTES.md`](REVC_NOTES.md) | what rev B's bring-up found, for rev C |
| [`REVC_PLATFORM.md`](REVC_PLATFORM.md) | whether rev C should keep the PYNQ-Z2, move to a Zynq module, or carry its own ECP5; channel counts; ideas for rev C |
| [`docs/`](docs/) | the design log ([`DESIGN_LOG.md`](docs/DESIGN_LOG.md)), the handbook's figures, the renders, rev B's design notes ([`revB_progress/`](docs/revB_progress/)) |
| [`design_review/`](design_review/README.md) | three other models' reviews of rev A before the order |
| [`photos/`](photos/README.md) | rev B; rev A on the bench; the December 2026 set-up in the basement and on the roof |
| `mechanical/` | the 1:1 paper mock-up |

The board grew up in a private repository of the research group. Its commits are here; vendor datasheets are
not. Commit hashes quoted in the documents are the old ones: [`docs/COMMIT_MAP.tsv`](docs/COMMIT_MAP.tsv).

## Licence

Hardware under CERN-OHL-P-2.0, software under MIT: [`LICENSE`](LICENSE).
