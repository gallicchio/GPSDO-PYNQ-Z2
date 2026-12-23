# Rev B's measurement floor under the thirteen units

The rev B version of [`../floor_compare/floor_compare_adev.png`](../floor_compare/README.md).
That figure set rev A's floor beside the RFSoC 4x2's and two GPSDO pairs measured on the RFSoC.
This one sets rev B's floor under every unit that rev B itself measured. The aim is to show, at
each averaging time, whether a curve is the board or the oscillator.

```
python3 floor_revb.py                                   # basement: floor_revb_adev.png, _tdev.png, tables
python3 floor_revb.py ../roof_20261210/roof_e.json      # the roof, GPS-locked, Dec 15-20: ..._roof.png
```

![ADEV: each unit alone over rev B's floor, in three groups, with the ratio to the floor below](floor_revb_adev.png)

![TDEV: the same](floor_revb_tdev.png)

## What is on the plots

**Rev B floor, one channel (black).**
- **The bench.** One 10 MHz source through the BG7TBL 8-port distribution amplifier into units
  1, 2, 10 and 11. The noise of a pair is two channels' worth, so a pair divided by sqrt 2 is
  one channel. The curve is the median of the six pairs. That median, not the best pair, is
  the floor that applies to two independent oscillators: see "Why the median" below.
- **Up to 1000 s.** The unbroken 4 h recording of 2026-11-26
  ([`../revb_longrun/`](../revb_longrun/README.md), `cont_20261126T063133Z.json`), which has
  every transition.
- **Beyond 1000 s.** The long run's 76 h quiet stretch: a 20 s mean every 5 minutes, heater
  off, nobody at the bench.
- **Where they overlap,** from 300 to 4000 s, the two agree within 3 % in ADEV and within
  about 25 % in TDEV.

**Units, each alone (coloured).** The three-cornered hat from
[`../baseline_20261210/`](../baseline_20261210/DATASET.md): 13.7 h in the basement, no GPS, so
each unit is its own free-running oscillator. The groups and colours are the baseline's
figures'.

**Lower panels.** Each unit divided by the floor. Within the shaded band (3x) the board's
noise is at least a tenth of the measured variance, so the curve is mostly the board.

**Bins.**
- **TDEV** hardly depends on the bin size, so each curve is a single curve.
- **ADEV** of white phase noise goes as the square root of the bandwidth, so the bin size must
  match.
  - The campaign's units use 10 ms bins below 1 s and 100 ms means from 1 s.
  - The floor is binned the same way. `continuous.py` gained a 100 ms view for this
    (`bins100ms`).
  - So both step down at 1 s, by up to sqrt 10.
  - The thin dashed black line is the floor kept at 10 ms bins.

**Thin lines, one channel, 10 ms bins throughout:**
- **Rev B's co-phased pair, 10-1 (dark grey).** From the same recordings as the black line.
- **Rev A's co-phased pair, 2-1 (dotted).** Units 2 and 1 on one helper buffer, October 2026,
  from `../floor_compare/floor_compare.json`. Its 300 s recording is cut at 30 s, a tenth of
  its length; the quiet night N3b takes over from 240 s.
- **The RFSoC 4x2 null (dashed grey).** One LBE-1421 split into two ADCs, 8.5 h outdoors.
- **In the ADEV plot, compare these with the dashed black line, not the solid one, right of
  1 s.** The solid line has moved to 100 ms means there, which lowers white phase noise by
  sqrt 10. The thin lines have not.
- The analog DMTD estimate stays in `../floor_compare/`: it was never measured.

## Where the board limits

Read off the lower panels and the tables below:

- **Up to 0.1 s the board limits almost every unit.**
  - At 10 and 100 ms, ten of the thirteen are 0.8 to 2.2 times the floor in ADEV, and 0.8 to
    3.4 times in TDEV.
  - What the campaign shows there is mostly rev B's white phase noise, about 1.8 ps per
    channel at 10 ms, not the oscillators.
  - Three exceptions, which are their own:
    - the HP 10811B, 14 to 16x;
    - the black-box PLL-GPSDO, 5 to 42x (its input chatters);
    - the FE-5680A Rb, 3 to 4x.
- **At 1 s the best lab units are still near the floor.**
  - ADEV: ZYT-Samsung 1.2x, TF-GNSSDO 1.7x, TM-4 2.1x.
  - TDEV: 1.6x, 2.9x, 2.4x.
  - So their published 1 s numbers would need rev B's noise subtracted, or a quieter channel.
  - The drone candidates are 13 to 37x above the floor by 1 s (TDEV 36 to 91x): their own noise.
- **From 10 s, every unit is at least 5x the floor**, the TM-4 the closest (5.7x).
- **From 100 s, at least 50x** (the ZYT-Samsung); from 1000 s, at least 6000x.
- **The 1 min to 1 h wander the campaign is after** is therefore the oscillators'.
  - At one minute they are at least 45x the floor (the ZYT-Samsung's ADEV).
  - At an hour, at least 60 000x.

## How far to trust the floor

- **Why the median (`../../REVC_NOTES.md` C3).**
  - The bench's distribution amplifier puts out a 5 MHz component: alternate cycles of its
    10 MHz are early and late by at least ~6 ps.
  - So each channel's beat edge locks to one parity of input cycle, and a pair can read its
    phase only in steps of 2 counts (24.68 ps).
  - A pair's noise per transition then depends on where its fixed phase offset falls on that
    grid. A pair that sits on a grid point (co-phased) is quiet. Most pairs are not.
  - In the 4 h record: 10-1, co-phased, 6.0 ps rms per transition; the other five, 8.4-9.5 ps.
  - Two independent oscillators sweep through every offset, so for them it is the average over
    offsets that counts. The median of six pairs stands in for it.
  - Rev A's 2-1 was co-phased too (-1.4 ps). Like for like, rev B's 10-1 matches it within
    about 10 % (ADEV 3.1e-12 against 2.8e-12 at 1 s, 10 ms bins). That is why the dotted line
    sits 1.6x under the black one.
- **The floor may be pessimistic.** C3 predicts about 5 ps per transition, averaged over offsets,
  for a source with no 5 MHz component, against ~10 ps for this one. Whether a unit's output
  has such a component is now known: only the two green PLL-GPSDO boards (units 2 and 4) carry
  it ([`../../PAPER_PLAN.md`](../../PAPER_PLAN.md) section 3, from `parity_units.py`). So for
  the other units the true floor could be up to about 1.8x below the black line at short tau.
  C3's test, a clean source into two channels, is test F1 there.
- **Inputs differ.** A unit whose own output drives the input differently could raise its own
  channel's short-tau noise. The HP 10811B's 15x is either that or its own noise: nothing here
  separates them.
- **Temperature.** The floor is from a quiet bench, the room at 22.9-25.1 °C.
  - Rev B and its cables move about 1.4 to 2.6 ps per kelvin per pair (`../revb_longrun/`,
    "What sets the TDEV curve's time scales").
  - On the roof, with swings of 10 K and more, that adds some tens of ps over hours.
  - That is still well under every unit measured in the basement at those times, and under every
    locked unit on the roof (next section).
- **The ratio at long tau** uses free-running oscillators. Locked on the roof, the GPSDOs
  are far lower at hours: next section.

## On the roof, GPS-locked

The same figures over the roof run's longest stretch, 123 h (Dec 15 17:02 to Dec 20 20:00 PST). The floor is the
bench's; it was not measured again on the roof.

![ADEV: each unit alone on the roof over rev B's floor, in three groups](floor_revb_adev_roof.png)

![TDEV: the same](floor_revb_tdev_roof.png)

- **Up to 0.1 s the board again limits most units:** 0.8 to 2.2 times the floor for ten of the thirteen. The exceptions are
  the same three: the HP 10811B (12-13x), the Rb (4x) and the black-box PLL-GPSDO (19-211x: its daytime resets).
- **At 1 s the ZYT-Samsung and the TF are at 2.1-2.2x the floor,** the BG7TBL green+silver at 4.5x, every other unit at 6x or more.
- **From 10 s every unit is at least 16x the floor** (the Rb; the ZYT-Samsung 31x), **from 100 s at least 600x** (the HP and
  the ZYT-Samsung). At 1000 s the closest are 1000x (the ZYT-Samsung and the Rb). So the wander from 1 min to 1 h is the
  units', locked or not.

## The numbers

`python3 floor_revb.py` prints these. Each unit is shown as a multiple of the floor. The ADEV
bins are as on the plot (10 ms below 1 s, then 100 ms means).

**ADEV, one channel**

| | 0.01 s | 0.1 s | 1 s | 10 s | 100 s | 1000 s | 10000 s |
|---|---|---|---|---|---|---|---|
| rev B floor | 3.1e-10 | 3.1e-11 | 1.0e-12 | 1.0e-13 | 1.0e-14 | 1.0e-15 | 1.2e-16 |
| 1 TM4313 | 0.8 | 1.6 | 3.2 | 31 | 370 | 9e3 | 4e5 |
| 2 PLL-GPSDO (tape) | 1.4 | 1.4 | 13 | 854 | 6e4 | 3e6 | 6e7 |
| 3 LBE-1421 (drone) | 1.5 | 1.6 | 35 | 800 | 6e4 | 2e6 | 3e7 |
| 4 PLL-GPSDO (no tape) | 1.5 | 1.5 | 22 | 2e3 | 1e5 | 5e6 | 1e8 |
| 5 LBE-1421 (cart) | 1.4 | 1.8 | 37 | 814 | 5e4 | 2e6 | 3e7 |
| 6 Amazon (knob, screen) | 0.9 | 1.5 | 9.9 | 175 | 743 | 1e4 | 5e5 |
| 7 BG7TBL green+silver | 1.8 | 2.2 | 4.1 | 45 | 749 | 6e4 | 5e6 |
| 8 TM-4 | 1.4 | 2.0 | 2.1 | 5.7 | 125 | 1e4 | 8e5 |
| 9 PLL-GPSDO (black box) | 5.5 | 18 | | | | | |
| 10 HP 10811B | 16 | 14 | 11 | 34 | 591 | 3e4 | 2e6 |
| 11 TF-GNSSDO-10 | 0.8 | 1.5 | 1.7 | 24 | 426 | 1e4 | 8e5 |
| 12 ZYT-Samsung GPSDO | 1.0 | 1.6 | 1.2 | 8.3 | 50 | 7e3 | 5e5 |
| 13 FE-5680A Rb | 3.1 | 3.5 | 5.6 | 16 | 98 | 6e3 | 5e5 |

**TDEV, one channel (floor in ps)**

| | 0.01 s | 0.1 s | 1 s | 10 s | 100 s | 1000 s | 10000 s |
|---|---|---|---|---|---|---|---|
| rev B floor (ps) | 1.8 | 0.57 | 0.20 | 0.066 | 0.055 | 0.057 | 0.29 |
| 1 TM4313 | 0.8 | 2.6 | 6.8 | 238 | 3e3 | 8e4 | 8e5 |
| 2 PLL-GPSDO (tape) | 1.4 | 1.6 | 36 | 7e3 | 6e5 | 3e7 | 7e7 |
| 3 LBE-1421 (drone) | 1.5 | 3.1 | 88 | 7e3 | 6e5 | 1e7 | 4e7 |
| 4 PLL-GPSDO (no tape) | 1.5 | 1.7 | 64 | 2e4 | 1e6 | 5e7 | 1e8 |
| 5 LBE-1421 (cart) | 1.4 | 3.4 | 91 | 7e3 | 6e5 | 2e7 | 3e7 |
| 6 Amazon (knob, screen) | 0.9 | 1.3 | 27 | 1e3 | 6e3 | 1e5 | 1e6 |
| 7 BG7TBL green+silver | 1.8 | 2.8 | 9.5 | 341 | 8e3 | 7e5 | 1e7 |
| 8 TM-4 | 1.4 | 2.9 | 2.4 | 41 | 1e3 | 1e5 | 2e6 |
| 9 PLL-GPSDO (black box) | 5.5 | 42 | | | | | |
| 10 HP 10811B | 16 | 14 | 13 | 252 | 6e3 | 3e5 | 6e6 |
| 11 TF-GNSSDO-10 | 0.8 | 2.3 | 2.9 | 194 | 4e3 | 1e5 | 2e6 |
| 12 ZYT-Samsung GPSDO | 1.0 | 1.8 | 1.6 | 64 | 438 | 7e4 | 1e6 |
| 13 FE-5680A Rb | 3.1 | 4.3 | 11 | 100 | 965 | 7e4 | 1e6 |

The black box stops at 1 s: its long-tau curve is not used, because its chatter breaks the
joins between chunks.

## Rev B against the other instruments

These come from the grey curves, one channel, 10 ms bins:

- **Rev A.**
  - Its co-phased pair (2-1) and rev B's (10-1) agree within about 10 % up to 30 s.
  - Rev A's other pairs were 4-12x worse at 1 s (1.1-3.5e-11); rev A had five helper buffers.
    Rev B has one tree, and its five other pairs are at 4.1-4.6e-12.
  - From 300 s on, rev B is the quieter: TDEV 0.057 ps against 0.137 ps at 1000 s.
- **The RFSoC 4x2.**
  - Below about 1 s it is lower. It logs a phase already averaged over 1 ms; the DDMTD times
    one beat edge of a few ps every 0.8 ms.
  - TDEV is the fair measure of slow wander. From 10 s to 1000 s rev B's TDEV is 3.5 to 7
    times lower: 0.055-0.066 ps against 0.23-0.38 ps.
  - Beyond about 3000 s the two are within 2x of each other.
  - At 10 ms bins, the RFSoC's ADEV is the lower one at every tau, 2 to 3x below 1000 s. Rev
    B's ADEV at that bandwidth is its white phase noise, which coarser bins remove; the
    RFSoC's is its slow wander, which they do not.
