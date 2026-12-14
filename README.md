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

![Allan deviation of each unit alone (three-cornered hat), undisciplined, every unit on one plot, each labelled](analysis/baseline_20261210/fig2_adev_all.png)

The same in three groups (drone candidates, lab GPSDOs and the Rb, the others), and the time deviation:

![Allan deviation of each unit alone (three-cornered hat), undisciplined, in three groups: drone candidates, lab GPSDOs and the Rb, the others](analysis/baseline_20261210/fig2_adev.png)

![Time deviation of each unit alone, undisciplined, every unit on one plot](analysis/baseline_20261210/fig3_tdev_all.png)

Time deviation in three groups: [`fig3_tdev.png`](analysis/baseline_20261210/fig3_tdev.png).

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

**Status, 05:20 PST Dec 14 (13:20Z):** all 13 units recording, nothing lost since the FIFO
overflow at 03:00 PST Dec 12.
- **The first settings test began at 16:00 PST Dec 13:** the drone LBE-1421 went from PLL to FLL,
  and goes back at 16:00 PST Dec 14; the cart then gets the same day in FLL
  ([`SETTINGS_TESTS.md`](analysis/roof_20261210/SETTINGS_TESTS.md)). So stretch b ended there,
  final at 60.3 h, and stretch c (the drone in FLL, below) began.
- **Overnight the TM4313 lost 10 MHz phase three times,** 1.1-1.2 µs each, at 17:59 and 19:25 PST
  Dec 13 and 05:50 PST Dec 14, its PPS steady. Its earlier jump times in
  [`GPSDO_QUIRKS.md`](GPSDO_QUIRKS.md) were a minute late (a chunk's time stamp is its end, not its
  start) and are corrected: none began on the hour.
- Unit 9 reset 9 times in the sun on Dec 13 (10:14-15:05 PST), as every day, and not at night. The
  roof WiFi dropped at 07:17, 15:22 and 23:26 PST Dec 13, every 8 h 5 min, without touching the
  recording.
- **Fig. 1 of stretches a and b is fixed:** it plotted the minutes after the stretch's end too,
  which moved its panels' medians, peak-to-peak values and scales (the drone's FLL step gave stretch
  b's drone panel 37 ppb). Now each shows its own stretch only.

The roof plots and this section are remade once a day: `update_roof.py` starts at about
05:20 PST, and the results are pushed by about 06:20. Every unit's quirks, with evidence: [`GPSDO_QUIRKS.md`](GPSDO_QUIRKS.md).

How to read the stability plots (figs 2-3):
- **One plot per stretch has every unit on it,** each labelled by a box that points at its trace.
  The three-group plots below it show the same curves.
- **Left of the line at 1 s:** 10 ms phase bins, each 60 s chunk analysed alone and the results
  averaged, which passes noise up to about 50 Hz. **Right of it:** the whole stretch as one
  record of 100 ms means, which passes about 5 Hz.
  - Both exist from 1 to 10 s. The 10 ms version is carried on there as a faint line in the
    unit's colour, and meets the bold one.
  - In ADEV, where a unit's noise is white phase noise (the ZYT, the TF, the Rb, the HP), the
    faint line starts 2-4 times above the bold one at 1 s: ADEV grows with the square root of
    the bandwidth. Where the noise is frequency noise (the LBE-1421s, the PLL-GPSDO boards, the
    TM-4), the two lie on each other.
  - In TDEV they agree for every unit: it averages white phase noise away.
- **Notes on the plot point at what they explain:** the change of method at 1 s, the faint
  lines, hat2's marks and the board's floor. A small key gives the line styles.
- **Open triangles and circles, on a dotted line:** where the three-cornered hat cannot separate
  a unit from its references, hat2 (below) gives an upper bound (triangle) or a value (circle).
- **The spectra (fig. 4)** change method at 0.1 Hz. Below it is the whole stretch as one record
  of 100 ms means; above it are the 10 ms bins, each minute alone. A dotted line joins the two;
  from 0.05 to 0.4 Hz they agree within 10-20 % for all but the TM4313. Where the hat's estimate
  goes negative (the Rb at 0.5-12 mHz), an open triangle gives an upper bound: the unit's
  quietest pair with a free-running unit, S_u <= S_u + S_b. For the Rb and the HP any partner
  qualifies; for a GPSDO only the HP and the Rb do.

![How each unit locked after power-on: its frequency offset from the TF, one point a minute](analysis/roof_20261210/fig0_lock_in.png)

![Allan deviation of each unit alone (three-cornered hat), GPS-locked on the roof, every unit on one plot, each labelled](analysis/roof_20261210/fig2_adev_all.png)

![Allan deviation of each unit alone, GPS-locked on the roof, in three groups](analysis/roof_20261210/fig2_adev.png)

![Time deviation of each unit alone, GPS-locked on the roof, every unit on one plot](analysis/roof_20261210/fig3_tdev_all.png)

![Time deviation of each unit alone, GPS-locked on the roof, in three groups](analysis/roof_20261210/fig3_tdev.png)

![The frequency noise spectrum of each unit alone, every unit on one plot, each labelled](analysis/roof_20261210/fig4_psd_all.png)

![The frequency noise spectrum of each unit alone, in three groups](analysis/roof_20261210/fig4_psd.png)

![Each unit's time error against the TF-GNSSDO-10 over the night, 10 s means](analysis/roof_20261210/fig5_time_error.png)

![Each unit's frequency against the TF-GNSSDO-10, one point a minute, with the thermometers](analysis/roof_20261210/fig1_freq_wander.png)

The same night's MDEV, HDEV, coherence, free-against-locked and height-against-phase figures
(explained in "What the literature does that we had not", below):

![Modified ADEV of each unit alone, the first night, every unit on one plot](analysis/roof_20261210/fig15_mdev_all.png)

![Modified ADEV of each unit alone, the first night, in three groups](analysis/roof_20261210/fig15_mdev.png)

![Hadamard deviation of each unit alone, the first night](analysis/roof_20261210/fig16_hdev_all.png)

![How long each unit stays coherent with the ZYT, the first night](analysis/roof_20261210/fig17_coherence.png)

![Each unit free-running in the basement against GPS-locked on the roof, the first night](analysis/roof_20261210/fig18_free_vs_locked.png)

![Each unit's phase against its own reported height, the first night](analysis/roof_20261210/fig19_height_phase.png)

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

#### After the TM-4's survey: Dec 11 03:40 PST to Dec 13 16:00 PST (11:40Z Dec 11 to 00:00Z Dec 14), 60.3 h

The second stretch with nothing changed. It starts after the TM-4 finished its survey and went
to Static by itself (01:39 PST), and after the TM4313's serial messages were put back as it came
(02:14 PST). The BG7TBL green+silver keeps its extra NMEA and UBX messages, which made no
difference to its 10 MHz (`nmea_check.txt`, fig. 10). The stretch ended at 60.3 h, at the first
settings test (Dec 14 00:00Z, 16:00 PST Dec 13); it is final. Made by
`roof.py` with OUT `roof_b.json` and `ROOF_JSON=roof_b.json plot_roof.py` (figures `*_b.png`).

![Allan deviation of each unit alone, after the TM-4's survey, every unit on one plot](analysis/roof_20261210/fig2_adev_all_b.png)

![Allan deviation of each unit alone, after the TM-4's survey, in three groups](analysis/roof_20261210/fig2_adev_b.png)

![Time deviation of each unit alone, after the TM-4's survey, every unit on one plot](analysis/roof_20261210/fig3_tdev_all_b.png)

![Time deviation of each unit alone, after the TM-4's survey, in three groups](analysis/roof_20261210/fig3_tdev_b.png)

![The frequency noise spectrum of each unit alone, after the TM-4's survey, every unit on one plot](analysis/roof_20261210/fig4_psd_all_b.png)

![The frequency noise spectrum of each unit alone, after the TM-4's survey](analysis/roof_20261210/fig4_psd_b.png)

![Each unit's time error against the TF-GNSSDO-10, after the TM-4's survey](analysis/roof_20261210/fig5_time_error_b.png)

![Each unit's frequency against the TF-GNSSDO-10, after the TM-4's survey, with the thermometers](analysis/roof_20261210/fig1_freq_wander_b.png)

ADEV of each unit alone (the hat), at 1 s (10 ms bins) / 10 s / 100 s / 1000 s / 3000 s:

| Unit | 1 s | 10 s | 100 s | 1000 s | 3000 s |
|---|---|---|---|---|---|
| 12 ZYT | 4.9e-12 | 3.6e-12 | 7.4e-12 | 1.7e-12 | 6.3e-13 |
| 8 TM-4 (Static) | 7.2e-11 | 4.1e-11 | 1.2e-11 | 2.1e-12 | 8.1e-13 |
| 11 TF-GNSSDO-10 | 4.9e-12 | 3.7e-12 | 1.1e-11 | 8.8e-12 | 4.1e-12 |
| 13 FE-5680A Rb (free) | 1.3e-11 | 1.5e-12 | <1.2e-12 | 1.0e-12 | 2.1e-12 |
| 10 HP 10811B (free) | 3.7e-11 | 3.8e-12 | 5.0e-12 | 1.6e-11 | 4.0e-11 |
| 7 BG7TBL green+silver | 8.1e-12 | 8.0e-12 | 2.0e-11 | 3.0e-11 | 2.2e-11 |
| 2 PLL-GPSDO tape | 1.9e-11 | 4.7e-11 | 3.5e-11 | 1.9e-11 | 1.1e-11 |
| 4 PLL-GPSDO no tape | 2.3e-11 | 9.7e-11 | 3.9e-11 | 1.5e-11 | 8.9e-12 |
| 3 LBE-1421 drone | 5.1e-11 | 1.2e-10 | 8.8e-11 | 3.5e-11 | 1.8e-11 |
| 5 LBE-1421 cart | 4.9e-11 | 8.6e-11 | 2.6e-10 | 1.2e-10 | 4.0e-11 |
| 1 TM4313 | 1.4e-10 | 5.1e-10 | 7.0e-10 | 1.1e-10 | 5.2e-11 |

- **The TM-4 in Static** is about three times as quiet as in Dynamic at 1-10 s (7.2e-11 at 1 s, against
  2.0e-10) and 5-7 times at 100-3000 s. At 1000-3000 s it matches the ZYT, the quietest locked
  unit. Its time error stays within 123 ns peak to peak of the TF over 60.3 h; the ZYT's within 127 ns.
- **The TF-GNSSDO-10 has a bump:** 1.1e-11 at 100 s and 8.8e-12 at 1000 s, where the ZYT is
  1.7e-12.
- **The Rb is the quietest unit from 10 s to 1000 s.** Between 32 and 316 s the hat cannot
  separate it, and hat2 bounds it below 1.2e-12 at 100 s (the dotted line).
- **The TM4313's curve is its 01:21 PST jump** (Dec 12): 5.1e-10 at 10 s and 7.0e-10 at 100 s. After it, its 10
  MHz came back 1.2 µs (12 whole cycles) behind, while its PPS did not move. Its three jumps of
  Dec 11 (01:59-03:03 PST, before this stretch) did the same: 4.3 µs of 10 MHz lost against its
  own PPS in four jumps ([`GPSDO_QUIRKS.md`](GPSDO_QUIRKS.md), `tm4313_cycles.py`). In fig. 5 the jump is cut out and the rest moved back
  by it, so that its panel keeps the other lab units' scale. It is marked there.
- **The drone candidates, over a day and a night:**
  - The PLL-GPSDO boards are 2e-11 at 1 s, then 4-10e-11 at 10-100 s and 1.5-2e-11 at 1000 s.
    The taped one's time error dipped to -550 ns at 13:20 PST Dec 11 and to -350 ns at 13:00 PST
    Dec 12, coming back each time, climbed to +305 ns by 06:20 PST Dec 13, and ended at -80 ns
    (858 ns peak to peak). The untaped one climbed to +494 ns by 08:40 PST Dec 13 (530 ns peak to
    peak).
  - **The LBE-1421s: at night the cart is still the quieter, as in the RFSoC test.** In
    September (in a tent's shade) the drone unit was 6.4 times noisier at 20 s. On the roof
    (ADEV against the TF, 3 h windows):
    - at 20 s, the drone is 1.1-1.4e-10 day and night. The cart is 5-6e-11 at night (2-2.5 times
      quieter), but 1.8-1.9e-10 from 11:00 to 17:00 PST, in the sun;
    - at 100 s, the cart is 4.0-4.4e-10 in the day.
    - That daytime noise is why the cart looks worse over the whole stretch: 905 ns peak to peak
      of time error against the drone's 302 ns (1008 ns against 312 ns over all 60.3 h). The drone is not better; it is the same day and
      night ([`GPSDO_QUIRKS.md`](GPSDO_QUIRKS.md), "noisy when warm").
  - The drone LBE-1421 (in PLL) is 5e-11 at 1 s, 1e-10 at 10-100 s and 3.5e-11 at 1000 s. At 01:58 PST
    Dec 12 its phase stepped by -27 ns, a minute before it missed two PPS pulses.
  - **The cart LBE-1421 is noisy when warm:** 0.05 ppb minute to minute at 17 °C, 0.4-0.7 ppb
    at 27-33 °C in the midday sun, with swings of several hundred ns in its time error. The drone unit, same model, same
    settings, same sky, stays at 0.1-0.2 ppb at all temperatures. Hence the cart's 2.6e-10 at 100 s.
- **The BG7TBL green+silver still walks off:** -18.4 µs in 60.3 h, about 305 ns an hour (-8.5e-11).
- **Not trustworthy at long tau:** the Amazon unit (1.3e-9 at 100 s, its frequency jumping
  minute to minute) and unit 9, which reset again in the sun on Dec 11, 12 and 13 (fig. 1,
  09:40-15:35 PST).

#### The drone LBE-1421 in FLL: Dec 13 16:02 PST to Dec 14 05:58 PST (00:02Z to 13:58Z Dec 14), 13.9 h so far

The first settings test ([`SETTINGS_TESTS.md`](analysis/roof_20261210/SETTINGS_TESTS.md)). At
16:00:00 PST Dec 13 (00:00:00Z Dec 14) the drone LBE-1421 (unit 3) went from PLL to FLL. FLL
(frequency-locked loop) steers the oscillator's frequency to GPS and lets its phase go; PLL
(phase-locked loop), as it came, also pulls the phase back. Everything else is as in stretch b,
and the cart LBE-1421 (unit 5) stays in PLL as the control. The stretch runs to 16:00 PST Dec 14,
when the drone goes back to PLL. So far it is one night: compare it with stretch b's nights, not
its days. Made by `roof.py` with OUT `roof_c.json` and `ROOF_JSON=roof_c.json plot_roof.py`
(figures `*_c.png`).

- **The switch itself is a burp:** in its first 40 s the drone's phase stepped +2.31 µs against
  the TF (+1932, +320, +47 and +7 ns in successive 10 s means), about 190 ppb for 10 s. The
  stretch starts 2 minutes after the switch to keep it out.
- **FLL is 4-5 times quieter at 20 s.** ADEV against the TF in 3 h windows by time of day
  (`lbe_fll.py`, `lbe_fll.txt`):

  | ADEV at 20 s | drone (3) | cart (5), the control, PLL |
  |---|---|---|
  | stretch b's nights, drone in PLL | 1.2-1.4e-10 | 4.5-6.1e-11 |
  | this night, drone in FLL | 2.5-3.3e-11 | 4.6-4.9e-11 |

  In PLL the drone was 1.2-1.7e-10 in every window of stretch b, day and night, so the drop is the
  FLL, not the night; the cart did not change. At 100 s the drone is 4.2-7.3e-11 in FLL, against
  7.2-9.5e-11 on stretch b's nights.
- **The hat agrees:** the drone alone is 3.9e-11 at 1 s, 3.4e-11 at 10 s, 5.6e-11 at 100 s,
  3.3e-11 at 1000 s and 9.4e-12 at 3000 s, against 5.1e-11, 1.2e-10, 8.8e-11, 3.5e-11 and 1.8e-11
  in PLL over stretch b. In FLL it is quieter than the cart from 1 to 10 s (4.9e-11, 6.3e-11).
- **But its phase wanders more:** its time error against the TF climbed about +530 ns over the
  night (566 ns peak to peak, about +34 ns an hour). In PLL, over the same hours of the two nights
  before, it moved 146-173 ns peak to peak with no trend. The cart moved 361 ns, against 303-459 ns
  on those nights. That is what a loop that holds frequency only does; the BG7TBL green+silver walks
  off the same way, faster.
- **PEACC's test** (`peacc_test_c.txt`; 200 ms means less each second's mean, against the ZYT): the
  drone is 31 ps sd, at most 189 ps, in FLL, against 60 ps and 2.0 ns in PLL over stretch b; 3 % of
  its seconds reach 0.1 ns, against 24 %. The cart, at night, is 38 ps (108 ps over stretch b, with
  its days). The two LBE-1421s against each other: 56 ps, against 125 ps.
- **Coherence with the ZYT** (`coherence_c.txt`): the drone holds 99 % for 2.4 s at 300 MHz,
  against 1.2 s in PLL.
- **The rest, on a cold night:**
  - the TM-4 is at its best at night: 3.2e-11 at 1 s, 8.1e-12 at 10 s and 6.6e-12 at 100 s,
    against 7.2e-11, 4.1e-11 and 1.2e-11 over stretch b, days included. At 20 s it is 2-8 times
    noisier by day ([`GPSDO_QUIRKS.md`](GPSDO_QUIRKS.md), "Noisier by day"). It stays coherent with
    the ZYT for 17 s at 300 MHz;
  - unit 9, which resets only in the sun, is clean: 5.5e-12 at 1 s and 9.0e-12 at 10 s;
  - the TM4313's three jumps (17:59 and 19:25 PST Dec 13, 05:50 PST Dec 14; -1.24, -1.21 and
    -1.14 µs of 10 MHz phase, its PPS steady) set its curves (1.8e-9 at 10 s). They are cut out of
    fig. 5 and marked.

![Allan deviation of each unit alone, the drone LBE-1421 in FLL, every unit on one plot](analysis/roof_20261210/fig2_adev_all_c.png)

![Allan deviation of each unit alone, the drone LBE-1421 in FLL, in three groups](analysis/roof_20261210/fig2_adev_c.png)

![Time deviation of each unit alone, the drone LBE-1421 in FLL, every unit on one plot](analysis/roof_20261210/fig3_tdev_all_c.png)

![Time deviation of each unit alone, the drone LBE-1421 in FLL, in three groups](analysis/roof_20261210/fig3_tdev_c.png)

![The frequency noise spectrum of each unit alone, the drone LBE-1421 in FLL, every unit on one plot](analysis/roof_20261210/fig4_psd_all_c.png)

![The frequency noise spectrum of each unit alone, the drone LBE-1421 in FLL](analysis/roof_20261210/fig4_psd_c.png)

![Each unit's time error against the TF-GNSSDO-10, the drone LBE-1421 in FLL](analysis/roof_20261210/fig5_time_error_c.png)

![Each unit's frequency against the TF-GNSSDO-10, the drone LBE-1421 in FLL, with the thermometers](analysis/roof_20261210/fig1_freq_wander_c.png)

![The three-cornered hat two ways, ADEV, the drone LBE-1421 in FLL](analysis/roof_20261210/fig12_hat_adev_c.png)

![The three-cornered hat two ways, TDEV, the drone LBE-1421 in FLL](analysis/roof_20261210/fig13_hat_tdev_c.png)

![Modified ADEV of each unit alone, the drone LBE-1421 in FLL, every unit on one plot](analysis/roof_20261210/fig15_mdev_all_c.png)

![Modified ADEV of each unit alone, the drone LBE-1421 in FLL, in three groups](analysis/roof_20261210/fig15_mdev_c.png)

![Hadamard deviation of each unit alone, the drone LBE-1421 in FLL](analysis/roof_20261210/fig16_hdev_all_c.png)

![How long each unit stays coherent with the ZYT, the drone LBE-1421 in FLL](analysis/roof_20261210/fig17_coherence_c.png)

![Each unit free-running in the basement against GPS-locked on the roof, the drone LBE-1421 in FLL](analysis/roof_20261210/fig18_free_vs_locked_c.png)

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

![The same, Dec 11 03:40 to Dec 13 16:00 PST](analysis/roof_20261210/fig12_hat_adev_b.png)

![The three-cornered hat two ways, TDEV, 15:40 to 22:52 PST Dec 10](analysis/roof_20261210/fig13_hat_tdev.png)

![The same, TDEV, Dec 11 03:40 to Dec 13 16:00 PST](analysis/roof_20261210/fig13_hat_tdev_b.png)

- **Almost every unit comes out the same both ways, within its bars, up to 1000 s.** That
  covers the drone candidates, the TM4313, the BG7TBLs and the TM-4 in Dynamic. Their own noise
  is far above anything they share.
- **The quiet lab units become upper bounds at 1000 s and beyond.** Against true time:
  - the ZYT is below 1.9e-12 at 1000 s in both stretches, where the old hat said 1.1e-12 (a)
    and 1.7e-12 (b);
  - in stretch b the TM-4 in Static is below 2.2-2.3e-12 at 1000-3000 s. The TF is resolved at
    9.1e-12 at 1000 s and 7.3e-12 at 3000 s.
  - These are the limits of the two free-running references, not of the units: the Rb is 1.0e-12 at
    1000 s in stretch b and only bounded, below 1.9e-12, in stretch a.
- **The HP 10811B is still settling after being powered on for the roof.** Its drift was
  +3.0e-9 per day in stretch a and +4.9e-10 in stretch b. Even with a linear drift removed, it
  stays above 1e-11 beyond 1000 s: in stretch a its settling bends the line, and over stretch
  b's day its frequency also follows the temperature (fig. 1, about 1.3 ppb peak to peak).
- **The shared GPS part is not resolved, so it is bounded:**
  - stretch b: below 1.3e-12 at 10 s, 2.3e-12 at 100 s, 3.2e-12 at 1000 s and 5.7e-12 at
    3000 s, where the HP's daily wander sets the limit;
  - stretch a, where the HP was drifting faster: below 3.7e-12, 7.5e-12 and 8.7e-12.
- **In stretch a's 7 h, TDEV beyond about 1000 s is bounds for every unit.** Those taus rest on
  a handful of samples (edf 2-10). The old curves' sharp drops at the longest taus were that.
- **Stretch b's 60.3 h tightened all of it:** a pair's ADEV at 3000 s is known to about ±34 %
  from 3.5 h, and to about ±7 % from 60 h.

#### Does the board's noise depend on the offset between two inputs? (2026-12-11)

The board times every channel against one helper. As in JPL's analyzer, which times every
channel against one offset oscillator, the helper's noise cancels between two channels only
where their beat edges fall close together. Two inputs an offset d apart cross the helper
d x 8100 apart in time, up to 0.4 ms. The bench floor used pairs 25-270 ps apart, but every
roof pair sits at its own offset, up to 50 ns. The BG7TBL green+silver gives a sweep for
free: it runs 7e-11 low, so its offset to every locked unit passes through 0-100 ns every
24 minutes (`offset_sweep.py`, 5117 chunks, to 05:20 PST Dec 14).

![Each of unit 7's pairs: noise per transition and per 10 ms bin, against the offset](analysis/roof_20261210/fig14_offset_sweep.png)

- **Per 10 ms bin there is a modest real effect.** For every clean partner (the TF, the ZYT,
  the LBE-1421s, the Amazon unit) the pair's noise is 3.5-3.6 ps below about 0.1 ns and 4.0-4.1
  ps by 2-5 ns, then 3.9-4.0 ps to 50 ns. That is about 1.9 ps added in quadrature once the beat
  edges are more than ~1 us apart: the helper's fast (PLL-band) noise stops cancelling, while its
  slower noise still cancels out to 0.4 ms.
- **Why unit 7:** it is the old-firmware BG7TBL, which holds frequency but sits 7e-11 low and
  never pulls its phase back. Every other locked unit holds a fixed phase against the rest, so
  only unit 7's pairs pass through every offset.
- **This is about the board, not the oscillators.** At 1 ms (per transition) and 10 ms (per bin)
  the board's own noise is far above any of these units'.
- **Some pairs sit higher at every offset.** The ZYT's and TM-4's pairs are 2.6 and 3.1 ps above
  the others per transition (in quadrature). The TM-4's and TM4313's pairs are 1.5-1.9 ps above
  per 10 ms bin.
  - Being flat in offset, this is not the offset effect.
  - It is probably not the oscillators either: at 10 ms the RFSoC put the TM-4 at 2.3e-11, about
    0.2 ps.
  - The cause is not known: each channel's input stage meeting each unit's waveform, or something
    picked up on those cables. Swapping two units' cables for an hour would tell whether it
    follows the unit or the channel.
  - None of it shows from 1 s up, where the ZYT and the TM-4 are the best locked units.
- **Per transition it is hidden** under unit 7's own ~12 ps.
- **So a roof pair's floor at 10 ms can be up to about 20 % above the bench's,** whose pairs sat on the
  rising part. Nothing moves in the 1 min-1 h band. F1 should run at two offsets
  ([`PAPER_PLAN.md`](PAPER_PLAN.md) section 7).

#### What the literature does that we had not: MDEV, HDEV, coherence, height, PEACC's test (2026-12-12)

The literature survey (`DroneSDR/GPSDO-comparison/literature/gpsdo_survey.pdf`) turned up five
more ways to look at the same data. Three come from two collaborators' papers: SimpleClock
(Lau, Pollarolo & Mena-Parra, arXiv:2611.16023, Toronto) and PEACC (Bhopi et al.,
arXiv:2604.09859, WVU and Yale). Each is remade at every refresh; stretch b is shown here,
and stretch a's versions are with its other figures above.

**MDEV: white or flicker phase noise.**
- **What it is:** the modified Allan deviation, MDEV = sqrt(3) x TDEV / tau. ADEV falls as
  1/tau for white and for flicker phase noise alike, so it cannot tell them apart. MDEV falls
  as tau^-1.5 for white and tau^-1 for flicker phase noise; the key at the top right gives the
  slopes.
- **Below 0.1-0.2 s every unit lies on the board's floor,** along tau^-1.5: the white phase noise
  of the 10 ms bins is the board's, not the oscillators'.
- **The ZYT and the TF reach their lowest, 1.1-1.4e-12, at 1 s,** falling as about tau^-1.2 on
  the way: between white and flicker phase noise. Above 1 s their loops' steering takes over and
  MDEV rises.
- **The Rb falls as about tau^-0.5 from 0.5 to 10 s:** white frequency noise, as a rubidium
  should. The HP flattens near 3e-12 (flicker frequency noise), then rises with its drift.
- **The drone candidates rise from 1 s to 10-100 s** (their loops steering) and fall again
  beyond 1000 s, where GPS takes over.

![Modified ADEV of each unit alone, after the TM-4's survey, every unit on one plot](analysis/roof_20261210/fig15_mdev_all_b.png)

![Modified ADEV of each unit alone, after the TM-4's survey, in three groups](analysis/roof_20261210/fig15_mdev_b.png)

**HDEV: frequency drift removed.**
- **What it is:** the Hadamard deviation, built from second differences of frequency, so a
  steady frequency drift drops out. Dotted: ADEV of the two free-running units.
- **It matters only for those two.** On the first night, beyond 1000 s, the HP 10811B's HDEV is
  about a fifth of its ADEV: its ADEV there is its settling drift (hat2 removes the drift
  instead). Over stretch b's day and a half it is about half: its frequency also follows the
  temperature through the day, which HDEV does not remove. The Rb's is 0.6-0.9 of its ADEV. For
  the GPSDOs the two agree within about 30 %: they have no drift to remove.

![Hadamard deviation of each unit alone, after the TM-4's survey](analysis/roof_20261210/fig16_hdev_all_b.png)

**Free-running against locked: what the loops do.**
- **What:** each unit's ADEV from the basement run (no GPS: its oscillator alone, dashed) and from
  the roof (locked, solid), one panel per unit.
- **Where the solid line leaves the dashed one, the receiver takes over.** Below that, GPS helps.
  Above it, the loop adds noise that the oscillator alone does not have.
- **The loops make the good oscillators worse** from about 1 s to a few hundred seconds: the
  TM-4 (even in Static) by up to about 150 times near 10 s, the TM4313 by up to about 350 times
  near 50 s, the ZYT by 3-8 times and the TF and the BG7TBL by 2-3 times. Their loops, not their oscillators, set their 1-300 s
  ranking. The literature says the same (Beasley et al. 2024; the Thunderbolt's time-constant
  studies).
- **For the drone candidates** the two meet near 1-10 s, and GPS wins from about 100 s.

![Each unit free-running in the basement against GPS-locked on the roof, after the TM-4's survey](analysis/roof_20261210/fig18_free_vs_locked_b.png)

**Coherence, SimpleClock's way.**
- **What:** for a pair's phase x, the amplitude a correlator keeps after integrating
  exp(i 2 pi nu x) over a time T (Lau et al., Eq. 4): 1 means no loss. It is averaged over every
  window start, with no trend removed. The plot shows the amplitude *lost*, 1 - C, on a log
  axis, so that their 1 % budget (99 % coherence) is a readable line.
- **Each unit against the ZYT, and like units against each other** (black): the two LBE-1421s
  (3-5) and the two PLL-GPSDO boards (2-4), the nearest to SimpleClock's B - C.
- **Longest integration that keeps 99 %** (`coherence_b.txt`):

  | Pair | 300 MHz | 500 MHz | 1.6 GHz |
  |---|---|---|---|
  | 11 TF - ZYT | 11.0 s | 6.7 s | 2.1 s |
  | 1 TM4313 - ZYT | 3.2 s | 1.9 s | 0.6 s |
  | 2 PLL tape - ZYT | 3.1 s | 1.8 s | 0.6 s |
  | 7 BG7TBL green+silver - ZYT | 2.5 s | 1.6 s | 0.5 s |
  | 8 TM-4 - ZYT | 2.5 s | 1.4 s | 0.4 s |
  | 4 PLL no tape - ZYT | 1.9 s | 1.1 s | 0.3 s |
  | 3 LBE drone - ZYT | 1.2 s | 0.7 s | 0.2 s |
  | 5 LBE cart - ZYT | 0.7 s | 0.4 s | 0.1 s |
  | 2-4 PLL tape - no tape | 1.6 s | 1.0 s | 0.3 s |
  | 3-5 LBE drone - cart | 0.6 s | 0.3 s | 0.1 s |
  | SimpleClock B - C, PPP/HAS | 156 s | 41 s | |
  | SimpleClock B - C, standalone | 33 s | 17 s | |

- **SimpleClock stays coherent 15-250 times longer.** The commercial loops steer frequency by
  about ±3e-11 over a few hundred seconds, and that steering decorrelates any two of them. At the
  drone's 1.6 GHz, a correlation between two of these units must track the phase at a few hertz,
  or use a reference in holdover. The free-running HP and Rb lose coherence in 0.1-0.2 s only
  because their frequency is offset (no trend is removed).

![How long each unit stays coherent with the ZYT, and like units with each other, after the TM-4's survey](analysis/roof_20261210/fig17_coherence_b.png)

**Height into time** (SimpleClock's Fig. 10 plots receiver clock bias against height).
- **What:** a receiver that navigates (solves its position every second rather than holding a
  surveyed one) solves its clock and its height together, so an error in one shows in the other:
  1 m / c = 3.34 ns for each metre. None of our receivers logs its clock bias, so the plot uses
  each unit's 10 MHz phase against the ZYT (which holds its surveyed position) and the unit's own
  reported height. Both are minute means with linear trends removed, and the height is drawn as
  h/c in ns on the same axis (`height_phase.py`, `height_phase.txt`). "Within an hour" means both
  series less their 61-minute running means.

  | Unit | Stretch a (7.2 h): r, slope; within an hour | First 12 h of b: r, slope; within an hour |
  |---|---|---|
  | 1 TM4313 | -0.47, -1.8 ns/m; -0.26, -3.3 ns/m | -0.77, -4.5 ns/m; -0.19, -3.3 ns/m |
  | 3 LBE drone | 0.14; -0.01 | -0.60, -11 ns/m; -0.34, -3.5 ns/m |
  | 11 TF-GNSSDO-10 | -0.41, -2.7 ns/m; -0.36, -5.3 ns/m | -0.30, -3.5 ns/m; -0.08 |
  | 8 TM-4 (Dynamic in a) | -0.29, -0.4 ns/m | Static: height held |
  | 7 BG7TBL green+silver | 0.11; -0.27, -1.4 ns/m | 0.07; 0.00 |

- **Within an hour the TM4313 follows -h/c at -3.3 ns/m in both stretches, the LBE drone at -3.5
  and the TF at -5.3:** a height error goes into time almost metre for metre.
- **The TM-4 in Dynamic** reported heights 7 m rms (a 50 m spike at 03:28Z Dec 11), and its 10 MHz
  did not follow at minutes: its loop is slower. The BG7TBL's loop (thousands of seconds) does
  not pass its height on either.
- **The LBE cart's high r over a stretch (0.5-0.7) is not a coupling:** its phase swings with the
  day's warming while its height barely moves. The two LBE-1421s filter position differently:
  the cart's fixes scatter 0.33 m, the drone's 1.25 m ([`GPSDO_QUIRKS.md`](GPSDO_QUIRKS.md),
  "Height into time").
- **For a drone,** whose receiver must navigate, this is the link between position error and
  time error to expect.

![Each unit's phase against its own reported height, the first 12 h after the TM-4's survey](analysis/roof_20261210/fig19_height_phase_b.png)

**PEACC's clock test** (`peacc_test.txt`).
- **What:** PEACC syncs a drone-borne calibration source to a GPSDO, and needs at most 1.7 ns of
  jitter against the ground unit. Their calibration signal restarts every second, so they
  average the phase over 170 ms and remove each second's mean. Their Furuno GF-8804 in
  Navigation mode, against one in Time-Only mode: sd 0.1 ns over 13 h, with excursions that
  approach 1.7 ns.
- **The same on our pairs** (200 ms means less each second's mean, every second of stretch b,
  215,164 seconds, final):

  | Pair | sd | largest | seconds over 1.7 ns |
  |---|---|---|---|
  | 11 TF - ZYT | 7 ps | 71 ps | 0 |
  | 2 PLL tape - ZYT | 24 ps | 214 ps | 0 |
  | 7 BG7TBL green+silver - ZYT | 28 ps | 109 ps | 0 |
  | 8 TM-4 - ZYT | 32 ps | 148 ps | 0 |
  | 4 PLL no tape - ZYT | 39 ps | 338 ps | 0 |
  | 3 LBE drone - ZYT | 60 ps | 2.0 ns | 2 |
  | 5 LBE cart - ZYT | 108 ps | 1.2 ns | 0 |
  | 2-4 PLL tape - no tape | 46 ps | 426 ps | 0 |
  | 3-5 LBE drone - cart | 125 ps | 2.1 ns | 2 |
  | 1 TM4313 - ZYT | 343 ps | 25 ns | 112 (its loop jumps) |
  | 6 Amazon - ZYT | 786 ps | 15 ns | 15,671 (7.3 %) |
  | 9 PLL black box - ZYT | 44 ns | 462 ns | 38,116 (17.7 %) |

- **The two LBE-1421s against each other look like PEACC's Furunos:** sd 125 ps, reaching 2.1 ns
  in 2 seconds. With the drone in FLL (stretch c, one night) the pair is 56 ps and the drone
  against the ZYT 31 ps. The units that hold position (the ZYT, the TF, the TM-4) are 5-40 ps.
- **A frequency offset leaves a ramp inside each second,** which the mean subtraction keeps:
  the free-running HP and Rb (1070 and 520 ps sd) exceed 0.1 ns in every second for that reason.
  The HP's offset has grown past ~4.3e-9 at times, enough for its ramp alone to pass 1.7 ns: 11 %
  of its seconds in stretch b did.
- **Over 13 h, without the mean subtraction,** the quietest pair (TM-4 - ZYT) moves 15-30 ns
  peak to peak and the two LBE-1421s 0.4-1.0 µs.

The private overlays of SimpleClock's own curves on these plots, for its authors, are not in this
repository.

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

- **Positions** (the whole run so far; `sky_summary.txt`). The ellipses are one standard error of
  each mean position. They come from the scatter of the hourly means, because the 1 s fixes' errors
  wander for hours and are far from independent.
  - Every receiver's mean is within 1.2 m of the ZYT's surveyed position.
  - Each mean is known to ±0.02-0.13 m (87 hours; the TM-4 ±0.5 m, from its 11 h in Dynamic).
    The receivers disagree by 0.3-2 m, far more than that, so the differences are each
    receiver's own bias. The real antennas are only 10-60 cm apart.
  - The LB Mini and the LBE-1421 cart scatter least: 0.22 and 0.26 m rms in their 1 s fixes,
    against 1.0-1.4 m for the others. The Mini is a stationary-model u-blox M8 holding its
    position, not surveying. The drone LBE-1421, on the same kind of receiver as the cart,
    scatters 1.3 m.
  - Heights agree within 3 m (±0.02-0.35 m each), except the TM-4's: 12 m high (±1.8 m). Its
    positions stop at 01:39 PST Dec 11, when it went to Static.
- **The sky:**
  - All six receivers are 5-8 dB weak toward the ESE (azimuth 90-120 deg) below 30 deg
    elevation, and somewhat weak to the NE at 30-40 deg. Something on the roof is in the way
    there.
  - The empty region to the north is normal at 34 deg N: no GPS satellite passes there. The
    Mini's GLONASS satellites cross part of it.

#### The receivers' messages: the extra NMEA, and the BG7TBL's u-blox (2026-12-11)

Jason asked for any helpful NMEA messages the units can give, and a check that the 10 MHz did
not change. At 07:15-07:34Z Dec 11 (23:15-23:34 PST Dec 10) the TM4313 got GST, losing GLL and VTG,
and the BG7TBL green+silver got GST and then UBX binary messages. All are logged in
[`SETTINGS_TESTS.md`](analysis/roof_20261210/SETTINGS_TESTS.md). `nmea_check.py` compares each
changed unit with untouched controls over the two hours before and after.

![Each changed unit's frequency and two controls against the TF, one point a minute, with the changes shaded](analysis/roof_20261210/fig10_nmea_check.png)

- **The BG7TBL's 10 MHz did not change.** Its ADEV after/before is 1.00-1.04 from 10 ms to 1 s and
  0.87 at 10 s. The controls' ratios are 0.97-1.09 and 0.78-1.17.
- **The TM4313's ratios rose at 1 and 10 s** (1.24, 2.20) only because its first oscillator event
  (09:00Z) fell in the "after" window. Its half-hours without an event are unchanged. Its
  messages were put back as they came at 10:14:35Z all the same. Its events went on with the
  original messages ([`GPSDO_QUIRKS.md`](GPSDO_QUIRKS.md)).

The BG7TBL's u-blox 7 now reports its pulse's error (TIM-TP qErr) and its own crystal (NAV-CLOCK)
every second (`bg7_ubx.py`, `bg7_ubx.txt`):
- The pulse sits on an edge of the u-blox's 48 MHz clock, so its error is a ±10.4 ns sawtooth.
- When the crystal runs at a whole number of ticks per second, the sawtooth stops (a "hanging
  bridge"), and the error no longer averages out.

![The BG7TBL green+silver's u-blox: its PPS error, the sawtooth's period, its crystal, and its jamming indicator and satellites](analysis/roof_20261210/fig11_bg7_timtp.png)

- **Over 36 h** (to 11:15 PST Dec 12): qErr spans 20.88 ns, one tick. The sawtooth's period is
  4 s at the median, and over 60 s in 77 of 2142 minutes. The longest, 4167 s, was at 00:07 PST
  Dec 11.
- **The u-blox's crystal moves between +1863 and +2174 ns/s.** It rises sharply at about 08:00 PST
  each morning, so the sawtooth crosses many bridge points a day.
- **The bridges do not reach its 10 MHz.** Its phase wander (6.4 ns rms) is several times the
  slow part of its PPS error (0.7 ns rms), with no correlation (checked by hand at 13:30Z
  Dec 11).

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
| [`REVC_NOTES.md`](REVC_NOTES.md) | what rev B's bring-up found, for rev C |
| [`REVC_PLATFORM.md`](REVC_PLATFORM.md) | whether rev C should keep the PYNQ-Z2, move to a Zynq module, or carry its own ECP5; channel counts; ideas for rev C |
| [`docs/DESIGN_LOG.md`](docs/DESIGN_LOG.md) | the design log: every prompt and answer |
| [`photos/`](photos/README.md) | rev A on the bench |
| [`analysis/photos/`](analysis/photos/README.md) | the December 2026 set-up, in the basement and on the roof |

The board grew up in a private repository of the research group. Its commits are here; vendor datasheets are
not. Commit hashes quoted in the documents are the old ones: [`docs/COMMIT_MAP.tsv`](docs/COMMIT_MAP.tsv).

## Licence

Hardware under CERN-OHL-P-2.0, software under MIT: [`LICENSE`](LICENSE).
