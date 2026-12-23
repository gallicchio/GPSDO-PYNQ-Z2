# Results in detail

Everything rev B has measured so far, figure by figure. The [top-level README](../README.md) shows the headline
plots; this page has every stretch of the roof run, the plots split into three groups, each unit's frequency over
time, and all the tables.

- [Rev B's floor: what the board can measure](#rev-bs-floor-what-the-board-can-measure)
- [In the basement, with no GPS signal (2026-12-10)](#in-the-basement-with-no-gps-signal-2026-12-10)
- [On the roof, GPS-locked (2026-12-10 to 12-20)](#on-the-roof-gps-locked-2026-12-10-to-12-20): how the run ended, how to
  read the plots, each stretch, [the antennas unplugged](#the-antennas-unplugged-88-minutes-of-holdover-2157-pst-dec-20)
  (holdover), the three-cornered hat redone, the offset sweep, the literature's methods, the antennas and the
  sky, and the receivers' messages
- Vector (PDF) copies of the main figures, for the paper: [`paper_figs/`](paper_figs/)

The units are numbered by their input, 1 to 13. Their makers, prices and specifications are in
[`GPSDO_UNITS.md`](../GPSDO_UNITS.md); their quirks, with the evidence, in [`GPSDO_QUIRKS.md`](../GPSDO_QUIRKS.md);
the plan in [`CAMPAIGN_202612.md`](../CAMPAIGN_202612.md). The set-up, in photos: the
[top-level README](../README.md#thirteen-gpsdos-at-once) and [`photos/`](../photos/README.md).

## Rev B's floor: what the board can measure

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

![Allan deviation of each unit alone over rev B's floor, in three groups, with each unit's ratio to the floor below](floor_compare_revb/floor_revb_adev.png)

![Time deviation of each unit alone over rev B's floor](floor_compare_revb/floor_revb_tdev.png)

- **Up to 0.1 s the board limits almost every unit.** At 10 and 100 ms, ten of the thirteen are within
  0.8-3.4x of the floor. The exceptions are the HP 10811B (15x), the Rb (3-4x) and a chattering input (5-42x).
- **At 1 s the three best lab units are still within 3x.** These are the ZYT-Samsung, the TF-GNSSDO and the TM-4.
  The drone candidates are 13-90x above the floor.
- **From 10 s every unit is at least 5x the floor, from 100 s at least 50x.** At one minute the closest is
  45x; at an hour, 60 000x. The 1 min to 1 h wander is the oscillators', not the board's.
- Rev B's co-phased pair matches rev A's within 10 %. Rev A's curve was a co-phased pair, so it sits 1.6x
  under rev B's median. Rev A's other pairs were 4-12x worse; it had five helper buffers, where rev B has one
  tree (rev A's results: [`REVA_RESULTS.md`](../REVA_RESULTS.md)).
- Figures and tables: [`floor_compare_revb/`](floor_compare_revb/README.md). The bench
  runs: [`revb_longrun/`](revb_longrun/README.md), with
  [`revb_night1/`](revb_night1/README.md), [`revb_night2/`](revb_night2/README.md) and
  [`revb_tests/`](revb_tests/README.md).

## In the basement, with no GPS signal (2026-12-10)

The control run: 13.7 h unbroken, no unit able to lock, so each shows its own oscillator.
Findings: [`FINDINGS.md`](baseline_20261210/FINDINGS.md); data and method:
[`baseline_20261210/`](baseline_20261210/DATASET.md).

![Allan deviation of each unit alone (three-cornered hat), undisciplined, every unit on one plot, each labelled](baseline_20261210/fig2_adev_all.png)

The same in three groups (drone candidates, lab GPSDOs and the Rb, the others), and the time deviation:

![Allan deviation of each unit alone (three-cornered hat), undisciplined, in three groups: drone candidates, lab GPSDOs and the Rb, the others](baseline_20261210/fig2_adev.png)

![Time deviation of each unit alone, undisciplined, every unit on one plot](baseline_20261210/fig3_tdev_all.png)

Time deviation in three groups: [`fig3_tdev.png`](baseline_20261210/fig3_tdev.png).

Each unit's frequency against the FE-5680A Rb over the night, one point a minute, with the thermometers:

![Each unit's frequency against the Rb over the night, one point a minute, with the thermometers](baseline_20261210/fig1_freq_wander.png)

- The four drone candidates are 100 to 1000 times worse than the lab units beyond a few seconds, and
  follow temperature at tens of ppb per degree.
- The TM-4 and the ZYT-Samsung are the quietest from 1 to 30 s, the Rb from 30 to 300 s; drift rules beyond.

## On the roof, GPS-locked (2026-12-10 to 12-20)

Recorded from 22:36Z Dec 10 to the evening of Dec 20 on the roof of Parsons, every unit locked within an hour. The run is cut into
stretches at every settings change, and no plot crosses one ([`SETTINGS_TESTS.md`](roof_20261210/SETTINGS_TESTS.md)). Data and
method: [`roof_20261210/`](roof_20261210/) (`roof.py`, `plot_roof.py`, `sky.py`, `holdover.py`; `update_roof.py` runs them
all; each stretch's numbers are in `roof_summary*.txt`).

**This is the final analysis** (2026-12-22), from the complete run: 14,793 one-minute chunks, 22:36Z Dec 10 to
07:30Z Dec 21 (23:30 PST Dec 20), every one readable. The figures of all five stretches and of the whole run were
made again with one version of the code.

**How the run ended.** Jason took the set-up down on the evening of Dec 20, ahead of a wind advisory, rain and a
two-day campus power outage.
- 20:00 PST: the takedown began. The last stretch and every whole-run figure stop here, except the temperatures
  and the holdover.
- 20:49 PST: the cover came off. 21:15 PST: the Rb's fan was moved, and its case warmed from 21 to 35 °C.
- 21:57 PST: the antennas were unplugged, with the units left powered and recording:
  [88 minutes of holdover](#the-antennas-unplugged-88-minutes-of-holdover-2157-pst-dec-20).
- 23:30 PST: the recorder was stopped.

Over the ten days the recorder lost events in 26 chunks, each a stall of 2-18 s while the PYNQ's SD card was slow
([`GPSDO_QUIRKS.md`](../GPSDO_QUIRKS.md), "Recorder FIFO overflows"). They are left out of the statistics.

How to read each unit's frequency (fig. 1):
- **Every panel's scale is set by the unit's ordinary minutes,** so that a jump does not flatten the rest. A small
  triangle at a panel's edge marks minutes that are off the scale.

How to read the stability plots (figs 2-3):
- **One plot per stretch has every unit on it,** each labelled by a box that points at its trace.
  The three-group plots below it show the same curves.
- **Left of the line at 1 s:** 10 ms phase bins, each 60 s chunk analysed alone and the results
  averaged, which passes noise up to about 50 Hz. **Right of it:** the whole stretch as one
  record of 100 ms means, which passes about 5 Hz.
  - Both exist from 1 to 10 s. The 10 ms version is carried on there as a faint line in the
    unit's colour, and meets the bold one.
  - In ADEV, where a unit's noise is white phase noise (the ZYT-Samsung, the TF, the Rb, the HP), the
    faint line starts 2-4 times above the bold one at 1 s: ADEV grows with the square root of
    the bandwidth. Where the noise is frequency noise (the LBE-1421s, the PLL-GPSDO boards, the
    TM-4), the two lie on each other.
  - In TDEV they agree for every unit: it averages white phase noise away.
- **Notes on the plot point at what they explain:** the change of method at 1 s, the faint
  lines, the second hat's marks and the board's floor. A small key gives the line styles.
- **Open triangles and circles, on a dotted line:** where the three-cornered hat cannot separate
  a unit from its references, the second hat ([below](#the-three-cornered-hat-redone-for-units-that-all-follow-gps-2026-12-11),
  `hat2.py`) gives an upper bound (triangle) or a value (circle).
- **The spectra (fig. 4)** change method at 0.1 Hz. Below it is the whole stretch as one record
  of 100 ms means; above it are the 10 ms bins, each minute alone. A dotted line joins the two;
  from 0.05 to 0.4 Hz they agree within 10-20 % for all but the TM4313. Where the hat's estimate
  goes negative (the Rb at 0.5-12 mHz), an open triangle gives an upper bound: the unit's
  quietest pair with a free-running unit, S_u <= S_u + S_b. For the Rb and the HP any partner
  qualifies; for a GPSDO only the HP and the Rb do.

### The first night: 15:40 to 22:52 PST Dec 10 (23:40Z Dec 10 to 06:52Z Dec 11), 7.2 h

Every unit locked and nothing changed. At 06:52:57Z the TM-4 was set to Auto Survey, which ends the
stretch.

![How each unit locked after power-on: its frequency offset from the TF, one point a minute](roof_20261210/fig0_lock_in.png)

![Allan deviation of each unit alone (three-cornered hat), GPS-locked on the roof, every unit on one plot, each labelled](roof_20261210/fig2_adev_all.png)

![Allan deviation of each unit alone, GPS-locked on the roof, in three groups](roof_20261210/fig2_adev.png)

![Time deviation of each unit alone, GPS-locked on the roof, every unit on one plot](roof_20261210/fig3_tdev_all.png)

![Time deviation of each unit alone, GPS-locked on the roof, in three groups](roof_20261210/fig3_tdev.png)

![The frequency noise spectrum of each unit alone, every unit on one plot, each labelled](roof_20261210/fig4_psd_all.png)

![The frequency noise spectrum of each unit alone, in three groups](roof_20261210/fig4_psd.png)

![Each unit's time error against the TF-GNSSDO-10 over the night, 10 s means](roof_20261210/fig5_time_error.png)

Each unit's frequency against the TF-GNSSDO-10 (11), one point a minute, with the thermometers:

![Each unit's frequency against the TF-GNSSDO-10, one point a minute, with the thermometers](roof_20261210/fig1_freq_wander.png)

The same night's MDEV, HDEV, coherence, free-against-locked and height-against-phase figures
(explained in "What the literature does that we had not", below):

![Modified ADEV of each unit alone, the first night, every unit on one plot](roof_20261210/fig15_mdev_all.png)

![Modified ADEV of each unit alone, the first night, in three groups](roof_20261210/fig15_mdev.png)

![Hadamard deviation of each unit alone, the first night](roof_20261210/fig16_hdev_all.png)

![How long each unit stays coherent with the ZYT-Samsung, the first night](roof_20261210/fig17_coherence.png)

![Each unit free-running in the basement against GPS-locked on the roof, the first night](roof_20261210/fig18_free_vs_locked.png)

![Each unit's phase against its own reported height, the first night](roof_20261210/fig19_height_phase.png)

- **The ZYT-Samsung and the TF-GNSSDO-10 are the quietest locked units:** ADEV 3-5e-12 at 10 s and
  1e-12 to 1e-11 at 1000 s.
- **The TM-4 in Dynamic mode was not.** Its ADEV is about 2e-10 at 1 s, some 40 times the ZYT-Samsung's,
  although in the basement, free-running, it was among the quietest from 1 to 30 s.
  - In Dynamic mode it fixes its position every second, from 5-9 satellites at HDOP 2-5. Its
    height wandered by 7 m rms, about 25 ns of timing error that its loop has to average out.
  - At 06:52Z it was set to Auto Survey, then Static. In the next stretch it is 2-7 times quieter from 1 s up.
- **Time error over the night:**
  - The TM4313, the ZYT-Samsung and the TM-4 stay within about 50 ns of each other.
  - The BG7TBL green+silver walks off steadily, -1.9 us in 7 h, and is never pulled back: its
    loop holds frequency, not phase, here (-0.075 ppb against the TF).
  - The taped PLL-GPSDO board walks +540 ns.
  - The LBE-1421 cart fell to -800 ns at 16:40 PST and then climbed back.
- **The drone candidates:**
  - The LBE-1421s are about 5e-11 at 1 s and 1e-10 from 10 to 100 s.
  - The PLL-GPSDO boards are about 2e-11 at 1 s.
- **Not trustworthy at long tau:**
  - The Amazon unit's frequency jumps by up to ±20 ppb from minute to minute.
  - Unit 9 (the black-box PLL-GPSDO) resets itself in daylight: its 10 MHz drops for ~1.1 s and its PPS
    for ~5 s together, and its 10 MHz then wanders up to ~1 ppm for 10-30 min. 29 resets on the roof by
    2026-12-11 15:30 PST, all in daylight (about 300 in the whole run). (This was first taken for a loose cable.)

![Rev B's floor under each unit on the roof, ADEV](floor_compare_revb/floor_revb_adev_roof.png)

### After the TM-4's survey: Dec 11 03:40 PST to Dec 13 16:00 PST (11:40Z Dec 11 to 00:00Z Dec 14), 60.3 h

The second stretch with nothing changed. It starts after the TM-4 finished its survey and went
to Static by itself (01:39 PST), and after the TM4313's serial messages were put back as it came
(02:14 PST). The BG7TBL green+silver keeps its extra NMEA and UBX messages, which made no
difference to its 10 MHz (`nmea_check.txt`, fig. 10). The stretch ended at 60.3 h, at the first
settings test (Dec 14 00:00Z, 16:00 PST Dec 13); it is final. Made by
`roof.py` with OUT `roof_b.json` and `ROOF_JSON=roof_b.json plot_roof.py` (figures `*_b.png`).

![Allan deviation of each unit alone, after the TM-4's survey, every unit on one plot](roof_20261210/fig2_adev_all_b.png)

![Allan deviation of each unit alone, after the TM-4's survey, in three groups](roof_20261210/fig2_adev_b.png)

![Time deviation of each unit alone, after the TM-4's survey, every unit on one plot](roof_20261210/fig3_tdev_all_b.png)

![Time deviation of each unit alone, after the TM-4's survey, in three groups](roof_20261210/fig3_tdev_b.png)

![The frequency noise spectrum of each unit alone, after the TM-4's survey, every unit on one plot](roof_20261210/fig4_psd_all_b.png)

![The frequency noise spectrum of each unit alone, after the TM-4's survey](roof_20261210/fig4_psd_b.png)

![Each unit's time error against the TF-GNSSDO-10, after the TM-4's survey](roof_20261210/fig5_time_error_b.png)

![Each unit's frequency against the TF-GNSSDO-10, after the TM-4's survey, with the thermometers](roof_20261210/fig1_freq_wander_b.png)

ADEV of each unit alone (the hat), at 1 s (10 ms bins) / 10 s / 100 s / 1000 s / 3000 s:

| Unit | 1 s | 10 s | 100 s | 1000 s | 3000 s |
|---|---|---|---|---|---|
| 12 ZYT-Samsung | 4.9e-12 | 3.6e-12 | 7.4e-12 | 1.7e-12 | 6.3e-13 |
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
  2.0e-10) and 5-7 times at 100-3000 s. At 1000-3000 s it matches the ZYT-Samsung, the quietest locked
  unit. Its time error stays within 123 ns peak to peak of the TF over 60.3 h; the ZYT-Samsung's within 127 ns.
- **The TF-GNSSDO-10 has a bump:** 1.1e-11 at 100 s and 8.8e-12 at 1000 s, where the ZYT-Samsung is
  1.7e-12.
- **The Rb is the quietest unit from 10 s to 1000 s.** Between 32 and 316 s the hat cannot
  separate it, and hat2 bounds it below 1.2e-12 at 100 s (the dotted line).
- **The TM4313's curve is its 01:21 PST jump** (Dec 12): 5.1e-10 at 10 s and 7.0e-10 at 100 s. After it, its 10
  MHz came back 1.2 µs (12 whole cycles) behind, while its PPS did not move. Its three jumps of
  Dec 11 (01:59-03:03 PST, before this stretch) did the same: 4.3 µs of 10 MHz lost against its
  own PPS in four jumps ([`GPSDO_QUIRKS.md`](../GPSDO_QUIRKS.md), `tm4313_cycles.py`). In fig. 5 the jump is cut out and the rest moved back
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
      night ([`GPSDO_QUIRKS.md`](../GPSDO_QUIRKS.md), "noisy when warm").
  - The drone LBE-1421 (in PLL) is 5e-11 at 1 s, 1e-10 at 10-100 s and 3.5e-11 at 1000 s. At 01:58 PST
    Dec 12 its phase stepped by -27 ns, a minute before it missed two PPS pulses.
  - **The cart LBE-1421 is noisy when warm:** 0.05 ppb minute to minute at 17 °C, 0.4-0.7 ppb
    at 27-33 °C in the midday sun, with swings of several hundred ns in its time error. The drone unit, same model, same
    settings, same sky, stays at 0.1-0.2 ppb at all temperatures. Hence the cart's 2.6e-10 at 100 s.
- **The BG7TBL green+silver still walks off:** -18.4 µs in 60.3 h, about 305 ns an hour (-8.5e-11).
- **Not trustworthy at long tau:** the Amazon unit (1.3e-9 at 100 s, its frequency jumping
  minute to minute) and unit 9, which reset again in the sun on Dec 11, 12 and 13 (fig. 1,
  09:40-15:35 PST).

### The drone LBE-1421 in FLL: Dec 13 16:02 PST to Dec 14 16:00 PST (00:02Z Dec 14 to 00:00Z Dec 15), 24.0 h, final

The first settings test ([`SETTINGS_TESTS.md`](roof_20261210/SETTINGS_TESTS.md)). At 16:00:00 PST Dec 13
(00:00:00Z Dec 14) the drone LBE-1421 (unit 3) went from PLL to FLL. FLL (frequency-locked loop) steers the
oscillator's frequency to GPS and lets its phase go; PLL (phase-locked loop), as it came, also pulls the phase
back. Everything else was as in stretch b, and the cart LBE-1421 (unit 5) stayed in PLL as the control. At
16:00:04 PST Dec 14 the drone went back to PLL; its phase stepped +8 ns. Made by `roof.py` with OUT
`roof_c.json` and `ROOF_JSON=roof_c.json plot_roof.py` (figures `*_c.png`).

- **The switch itself is a burp:** in its first 40 s the drone's phase stepped +2.31 µs against the TF (+1932,
  +320, +47 and +7 ns in successive 10 s means), about 190 ppb for 10 s. The stretch starts 2 minutes after the
  switch to keep it out.
- **At 20 s FLL is 4-5 times quieter at night, and less so in the day.** ADEV against the TF in 3 h windows by
  time of day (`lbe_fll.py`, `lbe_fll.txt`):

  | ADEV at 20 s | drone (3) | cart (5), the control, PLL |
  |---|---|---|
  | stretch b's nights (18:00-06:00 PST), drone in PLL | 1.2-1.4e-10 | 4.5-6.1e-11 |
  | this stretch's night, drone in FLL | 2.5-3.3e-11 | 4.6-4.9e-11 |
  | stretch b, 09:00-15:00 PST, drone in PLL | 1.2-1.3e-10 | 1.6-2.2e-10 |
  | this stretch, 09:00-12:00 and 12:00-15:00 PST, drone in FLL | 4.2e-11, 9.5e-11 | 1.5e-10, 1.6e-10 |

  In PLL the drone was 1.2-1.7e-10 in every window of stretch b, day and night, so the drop is the FLL; the cart
  did not change.
- **At 100 s FLL is better at night, and its midday excess is the day's warmth, not FLL:** 4.2-7.3e-11 at
  night (7.2-9.5e-11 in PLL), and 1.9e-10 from 12:00 to 15:00 PST, against 0.67-1.3e-10 in PLL over the
  cooler days of stretch b. Back in PLL on Dec 15 (stretch d), a day as warm as Dec 14, the drone read
  2.2e-10 in those hours. (Until Dec 16 this README put the excess down to FLL.)
- **The hat, over the whole day:** the drone alone is 3.9e-11 at 1 s, 4.0e-11 at 10 s, 8.9e-11 at 100 s,
  5.1e-11 at 1000 s and 1.8e-11 at 3000 s, against 5.1e-11, 1.2e-10, 8.8e-11, 3.5e-11 and 1.8e-11 in PLL over
  stretch b. So against stretch b, FLL is better from 1 to 75 s (up to 3.4 times at 10-20 s), the same at
  100 s, and PLL is better by up to 1.5 times from 130 to 1000 s. Against its PLL day after (stretch d, Dec 15,
  as warm), FLL is better from 0.5 to 316 s (3.2 times at 10-18 s, 1.3 times at 100 s), and PLL by at most
  1.17 times from 562 to 1000 s. The top README's headline plot takes the drone from this stretch.
- **Its phase wanders more:** the largest excursion of its 10 s phase means against the ZYT-Samsung, in 13 h windows, is
  432-695 ns (median 541 ns) in FLL, against 159-366 ns (median 212 ns) in PLL over stretch b and 158-316 ns
  (median 299 ns) in PLL on Dec 15 (stretch d)
  (`peacc_test_c.txt`, `peacc_test.txt`). That is what a loop that holds frequency only does; the BG7TBL
  green+silver walks off the same way, faster.
- **PEACC's test** (`peacc_test_c.txt`; 200 ms means less each second's mean, against the ZYT-Samsung): the drone is
  43 ps sd, at most 451 ps, in FLL, against 60 ps and 2.0 ns in PLL over stretch b; 8.6 % of its seconds reach
  0.1 ns, against 24.5 %. The cart is 82 ps (108 ps over stretch b). The two LBE-1421s against each other:
  72 ps, against 125 ps.
- **Coherence with the ZYT-Samsung** (`coherence_c.txt`): the drone holds 99 % for 1.7 s at 300 MHz, against 1.2 s in
  PLL; the cart 0.9 s.
- **The rest:**
  - the TM-4 is 3.5e-11 at 1 s, 1.4e-11 at 10 s, 7.8e-12 at 100 s, 1.7e-12 at 1000 s and 5.7e-13 at 3000 s,
    against 7.2e-11, 4.1e-11, 1.2e-11, 2.1e-12 and 8.1e-13 over stretch b. It stays coherent with the ZYT-Samsung for
    11.4 s at 300 MHz. It is 2-8 times noisier by day at 20 s ([`GPSDO_QUIRKS.md`](../GPSDO_QUIRKS.md),
    "Noisier by day");
  - the TM4313's 10 MHz phase jumps set its curves (1.4e-9 at 10 s); they are cut out of fig. 5 and marked;
  - unit 9's daytime resets set its curves (1.6e-8 at 1 s).

![Allan deviation of each unit alone, the drone LBE-1421 in FLL, every unit on one plot](roof_20261210/fig2_adev_all_c.png)

![Allan deviation of each unit alone, the drone LBE-1421 in FLL, in three groups](roof_20261210/fig2_adev_c.png)

![Time deviation of each unit alone, the drone LBE-1421 in FLL, every unit on one plot](roof_20261210/fig3_tdev_all_c.png)

![Time deviation of each unit alone, the drone LBE-1421 in FLL, in three groups](roof_20261210/fig3_tdev_c.png)

![The frequency noise spectrum of each unit alone, the drone LBE-1421 in FLL, every unit on one plot](roof_20261210/fig4_psd_all_c.png)

![The frequency noise spectrum of each unit alone, the drone LBE-1421 in FLL](roof_20261210/fig4_psd_c.png)

![Each unit's time error against the TF-GNSSDO-10, the drone LBE-1421 in FLL](roof_20261210/fig5_time_error_c.png)

![Each unit's frequency against the TF-GNSSDO-10, the drone LBE-1421 in FLL, with the thermometers](roof_20261210/fig1_freq_wander_c.png)

![The three-cornered hat two ways, ADEV, the drone LBE-1421 in FLL](roof_20261210/fig12_hat_adev_c.png)

![The three-cornered hat two ways, TDEV, the drone LBE-1421 in FLL](roof_20261210/fig13_hat_tdev_c.png)

![Modified ADEV of each unit alone, the drone LBE-1421 in FLL, every unit on one plot](roof_20261210/fig15_mdev_all_c.png)

![Modified ADEV of each unit alone, the drone LBE-1421 in FLL, in three groups](roof_20261210/fig15_mdev_c.png)

![Hadamard deviation of each unit alone, the drone LBE-1421 in FLL](roof_20261210/fig16_hdev_all_c.png)

![How long each unit stays coherent with the ZYT-Samsung, the drone LBE-1421 in FLL](roof_20261210/fig17_coherence_c.png)

![Each unit free-running in the basement against GPS-locked on the roof, the drone LBE-1421 in FLL](roof_20261210/fig18_free_vs_locked_c.png)

### The cart LBE-1421 in FLL: Dec 14 17:02 PST to Dec 15 17:00 PST (01:02Z Dec 15 to 01:00Z Dec 16), 24.0 h, final

The second settings test, the first's mirror: at 17:00:00 PST Dec 14 (01:00:00Z Dec 15) the cart LBE-1421
(unit 5) went from PLL to FLL, and the drone (unit 3) was back in PLL as the control. Its phase stepped +3.59 µs
against the TF over about 60 s (+535, +2345, +572, +87, +16 and +7 ns in successive 10 s means), so the stretch
starts at 17:02. At 17:00:05 PST Dec 15 a timer on the PYNQ put the cart back in PLL; its phase stepped +4.24 µs,
settled by 17:00:50, and the stretch ends at 17:00. Made by `roof.py` with OUT `roof_d.json` and
`ROOF_JSON=roof_d.json plot_roof.py` (figures `*_d.png`).

- **Each LBE-1421 had one warm day in each mode:** the drone in FLL on Dec 14 (stretch c) and in PLL on Dec 15
  (this stretch), the cart the other way round. The two days were alike: the LBE-1421s' probe read 33-37 °C from
  12:00 to 15:00 PST on both, against 28-34 °C on Dec 11-13 (stretch b). So the fair comparison is each unit's
  FLL day against its own PLL day; stretch b's 60 h were cooler.
- **The hat, FLL day against PLL day** (overlapping ADEV of each unit alone):

  | tau | drone, FLL (c) | drone, PLL (d) | cart, PLL (c) | cart, FLL (d) |
  |---|---|---|---|---|
  | 1 s | 3.8e-11 | 5.1e-11 | 4.9e-11 | 3.9e-11 |
  | 10 s | 4.0e-11 | 1.2e-10 | 7.7e-11 | 5.5e-11 |
  | 100 s | 8.9e-11 | 1.2e-10 | 1.8e-10 | 2.0e-10 |
  | 1000 s | 5.1e-11 | 4.9e-11 | 9.5e-11 | 8.9e-11 |
  | 3000 s | 1.8e-11 | 2.0e-11 | 3.6e-11 | 3.1e-11 |

  - **FLL wins below 25 s for both:** the drone by up to 3.2 times (10-18 s), the cart by up to 1.7 times (3-6 s).
  - **Beyond, neither mode is clearly better.** PLL wins by at most 1.12 times for the cart (32-316 s) and 1.17
    times for the drone (562-1000 s); FLL wins elsewhere, by up to 1.35 times (the cart at 4000 s). One unit in
    one mode moves more than that from day to day: the drone in PLL is 1.2-1.44 times noisier from 56 to 1000 s
    on Dec 15 than over stretch b.
  - Against stretch b's 60 h in PLL, the cart in FLL is better at every tau from 0.5 to 13 000 s (1.75 times at
    3-6 s, 1.3 times at 100 s), but stretch b's days were cooler.
  - **So both LBE-1421s are best in FLL.** The top README's headline plot takes the drone from stretch c and the
    cart from this stretch.
- **By time of day** (`lbe_fll.txt`; the cart against the TF in 3 h windows): at 20 s, FLL is 2-3 times quieter
  from 00:00 to 09:00 PST (2.0-2.9e-11, against 4.5-6.4e-11 in PLL), and about the same in the evening
  (4.4-5.1e-11 against 4.8-5.7e-11) and at midday (1.4-1.5e-10 against 1.5-2.2e-10). At 100 s the midday hours
  read the same on the two warm days, 3.2e-10 (09-12 PST) and 3.5e-10 (12-15 PST) in PLL on Dec 14 and in FLL
  on Dec 15: there temperature, not the loop, sets the cart's wander.
- **Within a second, the cart's gain was the night's, not FLL's:** in PEACC's test (`peacc_test_d.txt`; 200 ms
  means less each second's mean, against the ZYT-Samsung) it is 83 ps over the whole FLL day, as over its PLL day
  (82 ps, stretch c). The 43 ps of its first night in FLL was the night: back in PLL, the next night (stretch
  e) it is 47 ps. Its coherence at 300 MHz says the same: 0.9 s over the day (`coherence_d.txt`), 1.7 s the
  FLL night, 1.6 s the PLL night. The drone's gain here holds: 43 ps in FLL, 60-68 ps in PLL by day or night.
- **The cart's phase does not wander more in FLL:** the largest excursion of its 10 s phase means against the
  ZYT-Samsung in 13 h windows has a median of 381 ns, against 400 ns (stretch c) and 536 ns (stretch b) in PLL.
  The drone's did (541 ns in FLL, 212-299 ns in PLL). In the afternoon the cart's phase walked about 0.8 µs
  against the TF (fig. 5).
- **The drone, back in PLL, reads as it did before** (the control): 1.2-1.5e-10 at 20 s in every window, and
  68 ps in PEACC's test (60 ps in stretch b).
- **Glitches:** the TM4313's eighth 10 MHz jump, at 09:40 PST Dec 15 (-0.90 µs, cut out of fig. 5 and marked),
  sets its curves; unit 9's daytime resets set its (1.5e-8 at 1 s). The recorder lost events in two chunks (06:54
  and 12:43 PST Dec 15); they do not show in the curves.
- **The rest:** the TM-4 is 4.0e-11 at 1 s, 1.9e-11 at 10 s, 8.4e-12 at 100 s, 1.7e-12 at 1000 s and 6.4e-13
  at 3000 s; the ZYT-Samsung 5.0e-12, 4.0e-12, 8.0e-12, 1.5e-12 and 5.1e-13.

![Allan deviation of each unit alone, the cart LBE-1421 in FLL, every unit on one plot](roof_20261210/fig2_adev_all_d.png)

![Allan deviation of each unit alone, the cart LBE-1421 in FLL, in three groups](roof_20261210/fig2_adev_d.png)

![Time deviation of each unit alone, the cart LBE-1421 in FLL, every unit on one plot](roof_20261210/fig3_tdev_all_d.png)

![Time deviation of each unit alone, the cart LBE-1421 in FLL, in three groups](roof_20261210/fig3_tdev_d.png)

![The frequency noise spectrum of each unit alone, the cart LBE-1421 in FLL, every unit on one plot](roof_20261210/fig4_psd_all_d.png)

![The frequency noise spectrum of each unit alone, the cart LBE-1421 in FLL](roof_20261210/fig4_psd_d.png)

![Each unit's time error against the TF-GNSSDO-10, the cart LBE-1421 in FLL](roof_20261210/fig5_time_error_d.png)

![Each unit's frequency against the TF-GNSSDO-10, the cart LBE-1421 in FLL, with the thermometers](roof_20261210/fig1_freq_wander_d.png)

![The three-cornered hat two ways, ADEV, the cart LBE-1421 in FLL](roof_20261210/fig12_hat_adev_d.png)

![The three-cornered hat two ways, TDEV, the cart LBE-1421 in FLL](roof_20261210/fig13_hat_tdev_d.png)

![Modified ADEV of each unit alone, the cart LBE-1421 in FLL, every unit on one plot](roof_20261210/fig15_mdev_all_d.png)

![Modified ADEV of each unit alone, the cart LBE-1421 in FLL, in three groups](roof_20261210/fig15_mdev_d.png)

![Hadamard deviation of each unit alone, the cart LBE-1421 in FLL](roof_20261210/fig16_hdev_all_d.png)

![How long each unit stays coherent with the ZYT-Samsung, the cart LBE-1421 in FLL](roof_20261210/fig17_coherence_d.png)

![Each unit free-running in the basement against GPS-locked on the roof, the cart LBE-1421 in FLL](roof_20261210/fig18_free_vs_locked_d.png)

### Every unit as it came, after the tests: Dec 15 17:02 PST to Dec 20 20:00 PST (01:02Z Dec 16 to 04:00Z Dec 21), 123.0 h

The longest stretch, and the base of the top README's headline plot. From 17:00 PST Dec 15 both LBE-1421s are back
in PLL and every unit is as it came, but the TM-4 in Static: stretch b's settings. The ZYT-Samsung's holdover (the
third test, planned for 18:00 PST) did not happen: the unit refused both forms of the command ("Undefined Header"),
though its HELP lists it ([`SETTINGS_TESTS.md`](roof_20261210/SETTINGS_TESTS.md)). The stretch ends as the takedown
began: five nights and Dec 16-20, the warmest days of the run. Made by `roof.py` with OUT `roof_e.json` and
`ROOF_JSON=roof_e.json plot_roof.py` (figures `*_e.png`).

ADEV of each unit alone (the hat), at 1 s (10 ms bins) / 10 s / 100 s / 1000 s / 3000 s:

| Unit | 1 s | 10 s | 100 s | 1000 s | 3000 s |
|---|---|---|---|---|---|
| 12 ZYT-Samsung | 5.0e-12 | 3.2e-12 | 6.9e-12 | 1.5e-12 | 6.1e-13 |
| 8 TM-4 (Static) | 4.7e-11 | 2.0e-11 | 8.2e-12 | 1.8e-12 | 6.7e-13 |
| 11 TF-GNSSDO-10 | 4.9e-12 | 4.0e-12 | 1.1e-11 | 9.7e-12 | 3.7e-12 |
| 13 FE-5680A Rb (free) | 1.3e-11 | 1.6e-12 | <1.1e-12 | 1.3e-12 | 3.2e-12 |
| 10 HP 10811B (free) | 4.0e-11 | 3.7e-12 | 6.6e-12 | 1.9e-11 | 3.9e-11 |
| 7 BG7TBL green+silver | 8.0e-12 | 8.0e-12 | 2.0e-11 | 2.9e-11 | 2.1e-11 |
| 2 PLL-GPSDO tape | 1.6e-11 | 4.9e-11 | 3.3e-11 | 1.5e-11 | 9.8e-12 |
| 4 PLL-GPSDO no tape | 2.2e-11 | 1.1e-10 | 4.6e-11 | 1.6e-11 | 8.1e-12 |
| 3 LBE-1421 drone (PLL) | 5.4e-11 | 1.3e-10 | 1.3e-10 | 5.3e-11 | 2.0e-11 |
| 5 LBE-1421 cart (PLL) | 5.0e-11 | 7.5e-11 | 1.6e-10 | 7.4e-11 | 3.3e-11 |
| 1 TM4313 | 2.0e-10 | 7.0e-10 | 9.6e-10 | 1.4e-10 | 6.0e-11 |

- **Unit 9, the black-box PLL-GPSDO, is among the best at night and useless by day.** On the first night alone
  (to 05:28 PST Dec 16) it was 5.8e-12 at 1 s, 8.1e-12 at 10 s and 1.5e-11 at 100 s, and 8.6 ps in PEACC's
  test against the ZYT-Samsung, second only to the TF. From 09:27 to 16:28 PST Dec 16, 10:51 to 16:32 PST
  Dec 17, 09:28 to 16:49 PST Dec 18, 09:21 to 16:48 PST Dec 19 and 09:55 to 16:17 PST Dec 20 it reset itself
  again, its frequency swinging by up to 1 ppm, so over the whole stretch it is 1.7e-8 at 1 s and is shown to
  1 s only.
- **The quietest:** the ZYT-Samsung, 5.0e-12 at 1 s, 3.2e-12 at 10 s, 1.5e-12 at 1000 s and 6.1e-13 at 3000 s;
  the TF, 4.9e-12 and 4.0e-12. The TM-4 matches the ZYT-Samsung from 1000 s (1.8e-12 and 6.7e-13). Against true
  time (the second hat's "total", the HP and the Rb as references) the ZYT-Samsung is below 2.0e-12 at 1000 s and
  3.3e-12 at 3000 s, the TM-4 below 2.3e-12 and 3.3e-12, the TF below 9.8e-12 and 4.9e-12: bounds set by the
  Rb. At 300 MHz the TF stays coherent with the ZYT-Samsung for 10.7 s and the TM-4 for 7.4 s (10.4 s on the first night alone:
  the TM-4's daytime noise) (`coherence_e.txt`).
- **The free-running references:** the Rb 1.3e-11 at 1 s, 1.6e-12 at 10 s and 1.3e-12 at 1000 s, drifting
  -8.2e-13 a day; the HP 4.0e-11, 3.7e-12 and 1.9e-11, drifting +9.9e-11 a day (a straight line through five
  days of the HP's daily swing: +6.7e-11 over the first four).
- **The LBE-1421s, in PLL, day and night:** the cart 5.0e-11 at 1 s, 7.5e-11 at 10 s and 1.6e-10 at 100 s
  (4.9e-11, 8.6e-11 and 2.6e-10 over stretch b), the drone 5.4e-11, 1.3e-10 and 1.3e-10
  (5.1e-11, 1.2e-10 and 8.8e-11). Against true time they are the same to two digits at 10-1000 s: their own
  wander is far above the GPS part. In PEACC's test against the ZYT-Samsung: the cart 72 ps, the drone 73 ps,
  the TF 7.0 ps, the TM-4 18 ps (`peacc_test_e.txt`).
- **Time error against the TF, peak to peak** (fig. 5): the TM-4 124 ns, the ZYT-Samsung 134 ns, the TM4313 174 ns
  (its four jumps, of 0.9-1.2 µs each, cut out), the drone LBE-1421 373 ns, the PLL-GPSDO boards 726 ns (no tape)
  and 864 ns (tape), the cart LBE-1421 1.15 µs. The BG7TBL green+silver walked 40.7 µs.
- **Glitches:** the TM4313 jumped a ninth, tenth and eleventh time (00:37, 01:29 and 16:00 PST Dec 16; 9, 12
  and 12 cycles) and a twelfth (06:15 PST Dec 19, 12 cycles), all four cut out of fig. 5. The twelfth's slew
  crossed two chunk boundaries, joins up to 33 ns off their line, past `roof.py`'s 20 ns limit; they were
  checked by hand against the 12-cycle step and let through (`JOIN_CHECKED` in `roof.py`).
  The recorder lost events in nineteen chunks (21:53 PST Dec 15; 05:31, 05:43, 06:28 and 11:31 PST Dec 16;
  03:07 and 15:42 PST Dec 17; 04:40, 09:55, 11:10, 16:46, 17:50, 19:55 and 21:09 PST Dec 18; 02:02, 10:54,
  14:14, 17:16 and 23:45 PST Dec 19), left out of fig. 1, of the short taus, and of the joined records of the
  pairs more than 7e-11 off (the HP's, the Rb's, the Amazon unit's and unit 9's). A pair of a wandering unit
  (an LBE-1421, a PLL-GPSDO, the TM4313) with the HP or the Rb is made through the TF instead,
  (unit - TF) - (HP - TF), each from a record with those chunks left out: bridging two minutes of an
  LBE-1421's wander had put its joins with the HP and the Rb 28-42 ns off; now the worst is 11 ns. The drone LBE-1421 missed PPS pulses at 03:50 and 04:01 PST
  Dec 17, 19:58 PST Dec 19 and 02:12 PST Dec 20.

![Allan deviation of each unit alone, every unit as it came, every unit on one plot](roof_20261210/fig2_adev_all_e.png)

![Time deviation of each unit alone, every unit as it came, every unit on one plot](roof_20261210/fig3_tdev_all_e.png)

![The frequency noise spectrum of each unit alone, every unit as it came, every unit on one plot](roof_20261210/fig4_psd_all_e.png)

![Each unit's time error against the TF-GNSSDO-10, every unit as it came](roof_20261210/fig5_time_error_e.png)

![Each unit's frequency against the TF-GNSSDO-10, every unit as it came, with the thermometers](roof_20261210/fig1_freq_wander_e.png)

The rest of its figures, as for the other stretches: [ADEV in three groups](roof_20261210/fig2_adev_e.png),
[TDEV in three groups](roof_20261210/fig3_tdev_e.png), [spectra in three groups](roof_20261210/fig4_psd_e.png),
[MDEV](roof_20261210/fig15_mdev_all_e.png) (and [in three groups](roof_20261210/fig15_mdev_e.png)),
[HDEV](roof_20261210/fig16_hdev_all_e.png), [coherence](roof_20261210/fig17_coherence_e.png) and
[free against locked](roof_20261210/fig18_free_vs_locked_e.png).

### The antennas unplugged: 88 minutes of holdover, 21:57 PST Dec 20

At the takedown the antennas were unplugged and the units were left powered and recording. The first receiver lost
its fix at 21:57:20 PST (05:57:20Z Dec 21), and the window ends at 23:26:20 PST, when the TM-4 was power-cycled. In
holdover a GPSDO runs on its own oscillator, from the last frequency its loop had learned (`holdover.py`,
`holdover.txt`).

![Each unit's time error after the antennas were unplugged, against the Rb, on a log scale and in time](roof_20261210/fig21_holdover.png)

- **The clock is the free-running Rb,** its frequency taken from the last 74 minutes before the takedown touched it
  (20:00-21:14 PST). The same prediction tried on 90 night windows of the run misses by 16 ns rms after 88 minutes, so
  a time error below about 30 ns is not resolved. The HP is 20 times worse (316 ns rms).

Time error against the Rb after 10 / 30 / 60 / 88 minutes, and the mean frequency error over the 88:

| Unit | 10 min | 30 min | 60 min | 88 min | mean |
|---|---|---|---|---|---|
| 12 ZYT-Samsung | +5 ns | +24 ns | +23 ns | +18 ns | +0.003 ppb |
| 8 TM-4 | +11 ns | +31 ns | +39 ns | +49 ns | +0.009 ppb |
| 7 BG7TBL green+silver | +25 ns | -2 ns | -0.19 µs | -0.33 µs | -0.06 ppb |
| 11 TF-GNSSDO-10 | -13 ns | +0.13 µs | +0.41 µs | +0.69 µs | +0.13 ppb |
| 6 Amazon | -62 ns | -0.31 µs | -0.66 µs | -0.84 µs | -0.16 ppb |
| 1 TM4313 | +59 ns | +0.43 µs | +1.2 µs | +1.9 µs | +0.35 ppb |
| 3 LBE-1421 drone | -3.3 µs | +22 µs | +53 µs | +58 µs | +11 ppb |
| 5 LBE-1421 cart | +2.4 µs | -61 µs | -145 µs | -199 µs | -38 ppb |
| 2 PLL-GPSDO tape | -0.7 µs | -0.1 µs (crossing zero) | +0.59 ms | +1.25 ms | +236 ppb |
| 9 PLL-GPSDO black box (still on GPS?) | +32 ns | +24 ns | +18 ns | +51 ns | +0.01 ppb |
| 4 PLL-GPSDO no tape (still on GPS?) | +0.12 µs | +0.24 µs | +0.18 µs | +0.22 µs | +0.04 ppb |
| the Rb as the clock, rms | 3 ns | 6 ns | 11 ns | 16 ns | |

- **The ZYT-Samsung and the TM-4 hold time to 50 ns for 88 minutes.** For the ZYT-Samsung that is within the Rb's own
  error. Both reported by themselves that they had lost GPS.
- **The cheap OCXO units come next:** the BG7TBL green+silver, the TF-GNSSDO-10 and the Amazon unit stay within 1 µs,
  the TM4313 within 2 µs.
- **The LBE-1421s are 2-4 µs out after 5 minutes** and 58 and 200 µs out after 88: up to +39 and -74 ppb. Their
  oscillators move 20-24 ppb/°C, so a few degrees would do it, though these two went opposite ways. **For a drone
  that loses GPS, an LBE-1421 is good to 1 µs for about 2 minutes.**
- **The taped PLL-GPSDO board lets go altogether.** It held to 1 µs for 10 minutes, was 37 µs behind after 25, then
  ran 210-410 ppb fast, to 1.25 ms. (Its chunk joins reach 44 ns here, so whole 100 ns cycles could be miscounted: µs
  at most.)
- **Units 4 and 9 show no sign that they lost GPS.** Neither drifts. Unit 4 keeps the minute-to-minute scatter it had
  before, and unit 9 does not start the 1.6 ppm sweep it had in the basement (its scatter rose from 0.012 to 0.047 ppb).
  Neither reports its state. Their antennas may have been missed in the dark; it is not known. Do not read their
  rows as holdover.
- **The Amazon unit is steadier without GPS:** its frequency scatters 0.004 ppb from minute to minute, against
  0.39 ppb in the hour before. What it does to its oscillator while it has GPS is what makes it noisy.
- **One evening, one try each,** with the cover off and the board at 12-15 °C. A repeat, with every antenna's loss
  confirmed, would show how much of this is luck.

### The three-cornered hat, redone for units that all follow GPS (2026-12-11)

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

The first hat's curves are unchanged. Top row: the first hat; bottom row: the second (dots against true
time, dashed the unit's own part).

![The three-cornered hat two ways, ADEV, 15:40 to 22:52 PST Dec 10](roof_20261210/fig12_hat_adev.png)

![The same, Dec 11 03:40 to Dec 13 16:00 PST](roof_20261210/fig12_hat_adev_b.png)

![The same, stretch e, Dec 15 17:02 to Dec 20 20:00 PST](roof_20261210/fig12_hat_adev_e.png)

![The three-cornered hat two ways, TDEV, 15:40 to 22:52 PST Dec 10](roof_20261210/fig13_hat_tdev.png)

![The same, TDEV, Dec 11 03:40 to Dec 13 16:00 PST](roof_20261210/fig13_hat_tdev_b.png)

![The same, TDEV, stretch e, Dec 15 17:02 to Dec 20 20:00 PST](roof_20261210/fig13_hat_tdev_e.png)

- **Almost every unit comes out the same both ways, within its bars, up to 1000 s.** That
  covers the drone candidates, the TM4313, the BG7TBLs and the TM-4 in Dynamic. Their own noise
  is far above anything they share.
- **The quiet lab units become upper bounds at 1000 s and beyond.** Against true time:
  - the ZYT-Samsung is below 1.9e-12 at 1000 s in both stretches, where the old hat said 1.1e-12 (a)
    and 1.7e-12 (b);
  - in stretch b the TM-4 in Static is below 2.2-2.3e-12 at 1000-3000 s. The TF is resolved at
    8.9e-12 at 1000 s and is below 4.4e-12 at 3000 s;
  - in stretch e the ZYT-Samsung is below 2.0e-12 at 1000 s and 3.3e-12 at 3000 s, the TM-4 below 2.3e-12 and
    3.3e-12, the TF below 9.8e-12 and 4.9e-12.
  - These are the limits of the two free-running references, not of the units: the Rb is 1.0e-12 at
    1000 s in stretch b and only bounded, below 1.9e-12, in stretch a.
- **The HP 10811B is still settling after being powered on for the roof.** Its drift was
  +3.0e-9 per day in stretch a and +4.9e-10 in stretch b. Even with a linear drift removed, it
  stays above 1e-11 beyond 1000 s: in stretch a its settling bends the line, and over stretch
  b's day its frequency also follows the temperature (fig. 1, about 1.3 ppb peak to peak).
- **The shared GPS part is never resolved, so it is bounded:**
  - stretch e, the longest: below 7.7e-13 at 10 s, 1.7e-12 at 100 s, 2.0e-12 at 1000 s, 3.3e-12 at 3000 s and 6.9e-12 at 5 h;
  - stretch b: below 1.3e-12 at 10 s, 2.3e-12 at 100 s, 1.9e-12 at 1000 s and 2.1e-12 at 3000 s;
  - stretch a: below 3.5e-12, 7.3e-12, 1.9e-12 and 1.8e-12.
- **The two free-running references are not independent beyond about 1000 s** (found in the final analysis). Both
  follow the day's temperature: over 5 h in stretch e, the HP's frequency steps correlate with the board's
  temperature steps at -0.90 and the Rb's at -0.71. Then the hat's estimate against true time also holds the HP's and
  the Rb's common swing, and it came out at 2.3e-11 for the ZYT-Samsung at 5 h, where its plain pair with the Rb is
  6.9e-12. A unit cannot be noisier than its own pair. So wherever the estimate is above the unit's quieter pair with a
  free-running reference, `hat2.py` now gives that pair as an upper bound (a triangle). Earlier versions of these
  figures drew it as a value and called it the GPS part every GPSDO shares; that was wrong.
- **In stretch a's 7 h, TDEV beyond about 1000 s is bounds for every unit.** Those taus rest on
  a handful of samples (edf 2-10). The old curves' sharp drops at the longest taus were that.
- **Stretch b's 60.3 h tightened all of it:** a pair's ADEV at 3000 s is known to about ±34 %
  from 3.5 h, and to about ±7 % from 60 h.

### Does the board's noise depend on the offset between two inputs? (2026-12-11)

The board times every channel against one helper. As in JPL's analyzer, which times every
channel against one offset oscillator, the helper's noise cancels between two channels only
where their beat edges fall close together. Two inputs an offset d apart cross the helper
d x 8100 apart in time, up to 0.4 ms. The bench floor used pairs 25-270 ps apart, but every
roof pair sits at its own offset, up to 50 ns. The BG7TBL green+silver gives a sweep for
free: it runs 7e-11 low, so its offset to every locked unit passes through 0-100 ns every
24 minutes (`offset_sweep.py`; the whole run, 14,526 chunks, to 20:00 PST Dec 20).

![Each of unit 7's pairs: noise per transition and per 10 ms bin, against the offset](roof_20261210/fig14_offset_sweep.png)

- **Per 10 ms bin there is a modest real effect.** For every clean partner (the TF, the ZYT-Samsung,
  the LBE-1421s, the Amazon unit) the pair's noise is 3.5-3.6 ps below about 0.1 ns and 3.9-4.2
  ps by 2-5 ns, then 3.8-4.1 ps to 50 ns. That is about 1.9 ps added in quadrature once the beat
  edges are more than ~1 us apart: the helper's fast (PLL-band) noise stops cancelling, while its
  slower noise still cancels out to 0.4 ms.
- **Why unit 7:** it is the old-firmware BG7TBL, which holds frequency but sits 7e-11 low and
  never pulls its phase back. Every other locked unit holds a fixed phase against the rest, so
  only unit 7's pairs pass through every offset.
- **This is about the board, not the oscillators.** At 1 ms (per transition) and 10 ms (per bin)
  the board's own noise is far above any of these units'.
- **Some pairs sit higher at every offset.** The ZYT-Samsung's and TM-4's pairs are 2.6 and 3.1 ps above
  the others per transition (in quadrature). The TM-4's and TM4313's pairs are 1.5-1.9 ps above
  per 10 ms bin.
  - Being flat in offset, this is not the offset effect.
  - It is probably not the oscillators either: at 10 ms the RFSoC put the TM-4 at 2.3e-11, about
    0.2 ps.
  - The cause is not known: each channel's input stage meeting each unit's waveform, or something
    picked up on those cables. Swapping two units' cables for an hour would tell whether it
    follows the unit or the channel.
  - None of it shows from 1 s up, where the ZYT-Samsung and the TM-4 are the best locked units.
- **Per transition it is hidden** under unit 7's own ~12 ps.
- **So a roof pair's floor at 10 ms can be up to about 20 % above the bench's,** whose pairs sat on the
  rising part. Nothing moves in the 1 min-1 h band. F1 should run at two offsets
  ([`PAPER_PLAN.md`](../PAPER_PLAN.md) section 7).

### What the literature does that we had not: MDEV, HDEV, coherence, height, PEACC's test (2026-12-12)

The literature survey (`DroneSDR/GPSDO-comparison/literature/gpsdo_survey.pdf`) turned up five
more ways to look at the same data. Three come from two collaborators' papers: SimpleClock
(Lau, Pollarolo & Mena-Parra, arXiv:2611.16023, Toronto) and PEACC (Bhopi et al.,
arXiv:2604.09859, WVU and Yale). Stretch b is shown here; the other stretches' versions are with
their figures above.

**MDEV: white or flicker phase noise.**
- **What it is:** the modified Allan deviation, MDEV = sqrt(3) x TDEV / tau. ADEV falls as
  1/tau for white and for flicker phase noise alike, so it cannot tell them apart. MDEV falls
  as tau^-1.5 for white and tau^-1 for flicker phase noise; the key at the top right gives the
  slopes.
- **Below 0.1-0.2 s every unit lies on the board's floor,** along tau^-1.5: the white phase noise
  of the 10 ms bins is the board's, not the oscillators'.
- **The ZYT-Samsung and the TF reach their lowest, 1.1-1.4e-12, at 1 s,** falling as about tau^-1.2 on
  the way: between white and flicker phase noise. Above 1 s their loops' steering takes over and
  MDEV rises.
- **The Rb falls as about tau^-0.5 from 0.5 to 10 s:** white frequency noise, as a rubidium
  should. The HP flattens near 3e-12 (flicker frequency noise), then rises with its drift.
- **The drone candidates rise from 1 s to 10-100 s** (their loops steering) and fall again
  beyond 1000 s, where GPS takes over.

![Modified ADEV of each unit alone, after the TM-4's survey, every unit on one plot](roof_20261210/fig15_mdev_all_b.png)

![Modified ADEV of each unit alone, after the TM-4's survey, in three groups](roof_20261210/fig15_mdev_b.png)

**HDEV: frequency drift removed.**
- **What it is:** the Hadamard deviation, built from second differences of frequency, so a
  steady frequency drift drops out. Dotted: ADEV of the two free-running units.
- **It matters only for those two.** On the first night, beyond 1000 s, the HP 10811B's HDEV is
  about a fifth of its ADEV: its ADEV there is its settling drift (hat2 removes the drift
  instead). Over stretch b's day and a half it is about half: its frequency also follows the
  temperature through the day, which HDEV does not remove. The Rb's is 0.6-0.9 of its ADEV. For
  the GPSDOs the two agree within about 30 %: they have no drift to remove.

![Hadamard deviation of each unit alone, after the TM-4's survey](roof_20261210/fig16_hdev_all_b.png)

**Free-running against locked: what the loops do.**
- **What:** each unit's ADEV from the basement run (no GPS: its oscillator alone, dashed) and from
  the roof (locked, solid), one panel per unit.
- **Where the solid line leaves the dashed one, the receiver takes over.** Below that, GPS helps.
  Above it, the loop adds noise that the oscillator alone does not have.
- **The loops make the good oscillators worse** from about 1 s to a few hundred seconds: the
  TM-4 (even in Static) by up to about 150 times near 10 s, the TM4313 by up to about 350 times
  near 50 s, the ZYT-Samsung by 3-8 times and the TF and the BG7TBL by 2-3 times. Their loops, not their oscillators, set their 1-300 s
  ranking. The literature says the same (Beasley et al. 2024; the Thunderbolt's time-constant
  studies).
- **For the drone candidates** the two meet near 1-10 s, and GPS wins from about 100 s.

![Each unit free-running in the basement against GPS-locked on the roof, after the TM-4's survey](roof_20261210/fig18_free_vs_locked_b.png)

**Coherence, SimpleClock's way.**
- **What:** for a pair's phase x, the amplitude a correlator keeps after integrating
  exp(i 2 pi nu x) over a time T (Lau et al., Eq. 4): 1 means no loss. It is averaged over every
  window start, with no trend removed. The plot shows the amplitude *lost*, 1 - C, on a log
  axis, so that their 1 % budget (99 % coherence) is a readable line.
- **Each unit against the ZYT-Samsung, and like units against each other** (black): the two LBE-1421s
  (3-5) and the two PLL-GPSDO boards (2-4), the nearest to SimpleClock's B - C.
- **Longest integration that keeps 99 %** (`coherence_b.txt`):

  | Pair | 300 MHz | 500 MHz | 1.6 GHz |
  |---|---|---|---|
  | 11 TF - ZYT-Samsung | 11.0 s | 6.7 s | 2.1 s |
  | 1 TM4313 - ZYT-Samsung | 3.2 s | 1.9 s | 0.6 s |
  | 2 PLL tape - ZYT-Samsung | 3.1 s | 1.8 s | 0.6 s |
  | 7 BG7TBL green+silver - ZYT-Samsung | 2.5 s | 1.6 s | 0.5 s |
  | 8 TM-4 - ZYT-Samsung | 2.5 s | 1.4 s | 0.4 s |
  | 4 PLL no tape - ZYT-Samsung | 1.9 s | 1.1 s | 0.3 s |
  | 3 LBE drone - ZYT-Samsung | 1.2 s | 0.7 s | 0.2 s |
  | 5 LBE cart - ZYT-Samsung | 0.7 s | 0.4 s | 0.1 s |
  | 2-4 PLL tape - no tape | 1.6 s | 1.0 s | 0.3 s |
  | 3-5 LBE drone - cart | 0.6 s | 0.3 s | 0.1 s |
  | SimpleClock B - C, PPP/HAS | 156 s | 41 s | |
  | SimpleClock B - C, standalone | 33 s | 17 s | |

- **SimpleClock stays coherent 15-250 times longer.** The commercial loops steer frequency by
  about ±3e-11 over a few hundred seconds, and that steering decorrelates any two of them. At the
  drone's 1.6 GHz, a correlation between two of these units must track the phase at a few hertz,
  or use a reference in holdover. The free-running HP and Rb lose coherence in 0.1-0.2 s only
  because their frequency is offset (no trend is removed).

![How long each unit stays coherent with the ZYT-Samsung, and like units with each other, after the TM-4's survey](roof_20261210/fig17_coherence_b.png)

**Height into time** (SimpleClock's Fig. 10 plots receiver clock bias against height).
- **What:** a receiver that navigates (solves its position every second rather than holding a
  surveyed one) solves its clock and its height together, so an error in one shows in the other:
  1 m / c = 3.34 ns for each metre. None of our receivers logs its clock bias, so the plot uses
  each unit's 10 MHz phase against the ZYT-Samsung (which holds its surveyed position) and the unit's own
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
  the cart's fixes scatter 0.33 m, the drone's 1.25 m ([`GPSDO_QUIRKS.md`](../GPSDO_QUIRKS.md),
  "Height into time").
- **For a drone,** whose receiver must navigate, this is the link between position error and
  time error to expect.

![Each unit's phase against its own reported height, the first 12 h after the TM-4's survey](roof_20261210/fig19_height_phase_b.png)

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
  | 11 TF - ZYT-Samsung | 7 ps | 71 ps | 0 |
  | 2 PLL tape - ZYT-Samsung | 24 ps | 214 ps | 0 |
  | 7 BG7TBL green+silver - ZYT-Samsung | 28 ps | 109 ps | 0 |
  | 8 TM-4 - ZYT-Samsung | 32 ps | 148 ps | 0 |
  | 4 PLL no tape - ZYT-Samsung | 39 ps | 338 ps | 0 |
  | 3 LBE drone - ZYT-Samsung | 60 ps | 2.0 ns | 2 |
  | 5 LBE cart - ZYT-Samsung | 108 ps | 1.2 ns | 0 |
  | 2-4 PLL tape - no tape | 46 ps | 426 ps | 0 |
  | 3-5 LBE drone - cart | 125 ps | 2.1 ns | 2 |
  | 1 TM4313 - ZYT-Samsung | 343 ps | 25 ns | 112 (its loop jumps) |
  | 6 Amazon - ZYT-Samsung | 786 ps | 15 ns | 15,671 (7.3 %) |
  | 9 PLL black box - ZYT-Samsung | 44 ns | 462 ns | 38,116 (17.7 %) |

- **The two LBE-1421s against each other look like PEACC's Furunos:** sd 125 ps, reaching 2.1 ns
  in 2 seconds. With the drone in FLL (stretch c, one night) the pair is 56 ps and the drone
  against the ZYT-Samsung 31 ps. The units that hold position (the ZYT-Samsung, the TF, the TM-4) are 5-40 ps.
- **A frequency offset leaves a ramp inside each second,** which the mean subtraction keeps:
  the free-running HP and Rb (1070 and 520 ps sd) exceed 0.1 ns in every second for that reason.
  The HP's offset has grown past ~4.3e-9 at times, enough for its ramp alone to pass 1.7 ns: 11 %
  of its seconds in stretch b did.
- **Over 13 h, without the mean subtraction,** the quietest pair (TM-4 - ZYT-Samsung) moves 15-30 ns
  peak to peak and the two LBE-1421s 0.4-1.0 µs.

The private overlays of SimpleClock's own curves on these plots, for its authors, are not in this
repository.

### The antennas and the sky

These come from the receivers' own serial logs (`sky.py`). The LB Mini's come from its u-blox
binary messages, logged from 07:37Z (23:37 PST). The PLL-GPSDO boards and the Amazon unit are not
logged. Each receiver has its own antenna, all on one steel sheet:

- The TM-4: the large white cone antenna bought with it.
- The ZYT-Samsung: the white UFO-shaped antenna.
- The two LBE-1421s: medium-sized u-blox multi-channel pucks.
- The LB Mini: the small antenna that came with it (Leo Bodnar logo).
- All the others: small generic magnetic antennas.

So C/N0 compares antenna and receiver together. The receivers and the serial commands that work
are in [`GPSDO_UNITS.md`](../GPSDO_UNITS.md#gnss-receivers-antennas-and-serial-commands-roof-2026-12-11).

![Where each receiver puts its antenna: means, hourly means, 95 % ellipses, and heights](roof_20261210/fig6_positions.png)

![The sky over the roof: every tracked satellite's track, coloured by C/N0, six receivers](roof_20261210/fig7_sky.png)

![C/N0 against each receiver's own elevation curve, on the sky, and by azimuth below 30 degrees](roof_20261210/fig8_sky_residual.png)

![Satellites used, HDOP and C/N0 of each receiver over the night](roof_20261210/fig9_gnss_time.png)

- **Positions** (the whole run; `sky_summary.txt`). The ellipses are one standard error of
  each mean position. They come from the scatter of the hourly means, because the 1 s fixes' errors
  wander for hours and are far from independent.
  - Every receiver's mean is within 1.2 m of the ZYT-Samsung's surveyed position.
  - Each mean is known to ±0.01-0.07 m (245 hours; the TM-4 ±0.5 m, from its 11 h in Dynamic).
    The receivers disagree by 0.3-2 m, far more than that, so the differences are each
    receiver's own bias. The real antennas are only 10-60 cm apart.
  - The LB Mini and the LBE-1421 cart scatter least: 0.20 and 0.19 m rms in their 1 s fixes,
    against 1.0-1.4 m for the others. The Mini is a stationary-model u-blox M8 holding its
    position, not surveying. The drone LBE-1421, on the same kind of receiver as the cart,
    scatters 1.3 m.
  - Heights agree within 2.3 m (±0.01-0.19 m each), except the TM-4's: 12 m high (±1.8 m). Its
    positions stop at 01:39 PST Dec 11, when it went to Static.
- **The sky:**
  - All six receivers are 5-8 dB weak toward the ESE (azimuth 90-120 deg) below 30 deg
    elevation, and somewhat weak to the NE at 30-40 deg. Something on the roof is in the way
    there.
  - The empty region to the north is normal at 34 deg N: no GPS satellite passes there. The
    Mini's GLONASS satellites cross part of it.

### The receivers' messages: the extra NMEA, and the BG7TBL's u-blox (2026-12-11)

Jason asked for any helpful NMEA messages the units can give, and a check that the 10 MHz did
not change. At 07:15-07:34Z Dec 11 (23:15-23:34 PST Dec 10) the TM4313 got GST, losing GLL and VTG,
and the BG7TBL green+silver got GST and then UBX binary messages. All are logged in
[`SETTINGS_TESTS.md`](roof_20261210/SETTINGS_TESTS.md). `nmea_check.py` compares each
changed unit with untouched controls over the two hours before and after.

![Each changed unit's frequency and two controls against the TF, one point a minute, with the changes shaded](roof_20261210/fig10_nmea_check.png)

- **The BG7TBL's 10 MHz did not change.** Its ADEV after/before is 1.00-1.04 from 10 ms to 1 s and
  0.87 at 10 s. The controls' ratios are 0.97-1.09 and 0.78-1.17.
- **The TM4313's ratios rose at 1 and 10 s** (1.24, 2.20) only because its first oscillator event
  (09:00Z) fell in the "after" window. Its half-hours without an event are unchanged. Its
  messages were put back as they came at 10:14:35Z all the same. Its events went on with the
  original messages ([`GPSDO_QUIRKS.md`](../GPSDO_QUIRKS.md)).

The BG7TBL's u-blox 7 now reports its pulse's error (TIM-TP qErr) and its own crystal (NAV-CLOCK)
every second (`bg7_ubx.py`, `bg7_ubx.txt`):
- The pulse sits on an edge of the u-blox's 48 MHz clock, so its error is a ±10.4 ns sawtooth.
- When the crystal runs at a whole number of ticks per second, the sawtooth stops (a "hanging
  bridge"), and the error no longer averages out.

![The BG7TBL green+silver's u-blox: its PPS error, the sawtooth's period, its crystal, and its jamming indicator and satellites](roof_20261210/fig11_bg7_timtp.png)

- **Over the whole run** (851,064 pulses): qErr spans 20.88 ns, one tick. The sawtooth's period is
  4 s at the median, and over 60 s in 497 of 14,186 minutes. The longest is 20,833 s, 5.8 h, at 09:25 PST
  Dec 13 (top panel).
- **The u-blox's crystal moves between +1808 and +2191 ns/s.** It rises sharply at about 08:00 PST
  each morning, so the sawtooth crosses many bridge points a day.
- **The bridges do not reach its 10 MHz.** Its phase wander (6.4 ns rms) is several times the
  slow part of its PPS error (0.7 ns rms), with no correlation (checked by hand at 13:30Z
  Dec 11).
