# Rev B's long run (from 2026-11-24 13:46 PST, open-ended)

Night 2 (`../revb_night2/`, two heater steps) ran into an open-ended run with the same bench
and the same schedule. That run is `gateware/board/night3_revb.sh`, run as
`gpsdo-night3.service` on the PYNQ from 2026-11-25 16:06Z, with the heater off:

- every 5 minutes: 20 s of every transition on units 1, 2, 4, 6, 9, 10, 11, 13, plus the
  eight thermometers (from 2026-11-28 15:29Z, units 7 and 8 in place of 6 and 9: see "At 4.1
  days");
- hourly: 300 s on 1, 2, 10, 11 instead.

**Keeping it going**

- **Recordings.** On bell, `gateware/board/night3_sync.sh` moves them off the PYNQ every 30 min
  into `gateware/board/night3_20261125T1606Z/` (not in git). The PYNQ's disk never fills, and
  recording waits if it falls below 1 GB.
- **Bench log.** `night2_host.py ... night3_host.csv` logs the supply currents and +3V3_A once a
  minute, for 30 days.
- **Tests.** `hpcheck.py` tests borrow the board through `night3/pause` (see `../revb_tests/`).
- **Stopping it.** `touch ~/gpsdo-dmtd/night3/stop` on the PYNQ: the recorder turns the heater
  off and disables its service. Then `touch gateware/board/night3_20261125T1606Z/stop` on bell:
  the sync makes its last pass and exits.

```
python3 longrun.py         # -> longrun.json; each recording analysed once (longrun_cache.json)
python3 plot_longrun.py    # -> longrun_series.png, longrun_stability.png
```

`longrun.py` reads night 2's directory and the long run's. Its stability measures:
- `quiet` runs from 90 min after night 2's last heater step, the longest stretch without a
  gap over 20 min (a test or a restart) or hands at the bench (`TOUCHED` in `longrun.py`);
- `tcorr` is the whole run less each pair's fitted ps/K.

## So far (first written at 0.8 days)

- **Per day, the floor holds.** Each pair's median rms per transition and ADEV(1 s) on
  2026-11-24 and -25 agree to 0.1-0.8 ps. 10-1, co-phased on the grid, sits at 4-5 ps; the
  others at 8.4-9.6 ps.
- **TDEV (`longrun_stability.png`):**
  - 0.1-0.2 ps at 300 s, and 0.3-1.3 ps at hours.
  - That is two to four decades below a 10811B (~170 ps at 300 s) or an FE-5680A (~140 ps).
  - So the board will not limit those measurements at any tau.
- **ADEV at long tau depends on the bandwidth for white PM.** The 300 s recordings use 10 ms
  bins (2.6-4.7e-12 at 1 s), and the 5-minute points are 20 s means. Their curves don't join,
  and aren't meant to.
- **Unit 6 flickers** (`REVC_NOTES.md` C7): full in 67 % of the first day's recordings and
  41 % of the second's.

## At 1.0 days (2026-11-25 12:40 PST)

- **Nothing on the board has moved.**
  - Per-day medians are unchanged: rms per transition 4.4-9.5 ps, ADEV(1 s) 2.4-4.7e-12.
  - The quiet stretch is now 9.3 h, with TDEV 0.07-0.14 ps at 300 s and 0.16-0.29 ps at
    3000 s.
- **The first point at a quarter of a day.** Over the whole 22.8 h less each pair's ps/K,
  TDEV at 22 500 s is 0.4-1.6 ps. 11-1 and 11-10, both with unit 11, are the largest. At
  that tau a 10811B at its 1e-12 floor is ~13 ns and an FE-5680A ~1.2 ns: three to four
  decades above the board.
- **The morning's 1.3 K cooling (05:00-07:00 PST)** moved 11-10 by -3 ps and 10-2 by +2 ps.
  Nothing else happened. (This first said "as their ps/K predict". It does not for 11-10:
  see "What sets the TDEV curve's time scales" below.)
- **Unit 6 is now dead most of the time at the room's temperature** (C7 rewritten). It was
  full 89 % of the time on Tuesday afternoon at 23.6-24.3 C, but only 19 % since 07:40
  Wednesday at 22.9-24.0 C, and dead since 08:00 bar two recordings. So it is not the heat
  alone: the connection got worse, perhaps with the first heater cycle.

## The unbroken 4 h recording (2026-11-26 06:31-10:31Z): filling 100-300 s

The two kinds of recording left a hole. 300 s recordings give TDEV and ADEV to ~100 s (T/3),
and the 5-minute points start at 300 s. Their ADEV curves also sit 20-45x apart, because
their bin sizes differ.

`gateware/board/cont_record.py` records every transition without a break, in 60 s chunks.
It only reads the core, so it ran beside the long run, and the long run lost no beats.
Here it recorded units 1, 2, 10 and 11 for 4 h, 22:31-02:31 PST: 239 chunks, 1.6 GB in
`gateware/board/cont_20261126T063133Z/` (not in git).

```
python3 continuous.py ../../gateware/board/cont_20261126T063133Z   # -> cont_<UTC>.json
python3 plot_continuous.py                                          # -> continuous.png
python3 plot_longrun.py                                             # pink in longrun_stability.png
```

Each chunk saves in ~80 ms, so 0.47 % of the 10 ms bins are interpolated; the longest gap
is 0.33 s.

**TDEV, ps, six pairs (10 ms bins):**

| tau | 1 s | 10 s | 30 s | 100 s | 300 s | 1000 s | 3000 s |
|---|---|---|---|---|---|---|---|
| unbroken record | 0.20-0.30 | 0.07-0.10 | 0.06-0.07 | 0.05-0.10 | 0.06-0.14 | 0.07-0.11 | 0.10-0.26 |

- **The gap is filled, and the curves join.** White noise falls to ~0.06 ps by 30 s, then
  the floor is flat at 0.05-0.15 ps out to 1000 s. At 300 s it lands on the long run's
  5-minute points (quiet stretch 0.08-0.12 ps).
- **The 300 s recordings' dip to 0.04 ps at 90 s was an artifact.** A median of records,
  each with few degrees of freedom near T/3, reads low.
- **ADEV at 10 ms bins is white phase noise at every tau:** 4.5e-12/tau, out to 1.5e-15
  at 3000 s.
  - The same record sampled as the long run samples it (a 20 s mean every 300 s) gives
    0.8-1.6e-15 at 300 s, on the long run's 5-minute curve.
  - The 10-15x between them is the bin size, from the same data. Quote ADEV with its bin
    size.
- **Flight-window wander** (`continuous.png`, `GPSDO_COMPARISON_PLAN.md` section 1).
  - With 1 s means, a window of 1-60 min holds a median of 0.19-0.34 ps rms per pair,
    and the 95th percentile is at most 0.57 ps.
  - Removing the slope too makes almost no difference.
  - That is mostly the 1 s means' own white noise, so the board adds 0.3 ps to a
    flight's phase record. At 1.4 GHz that is 0.15 degrees.
- **Small things it shows.**
  - The board warmed 0.5 K from 00:30 PST, and the pairs stepped ~1 ps. That is the room's
    coefficient, not the heater's (below).
  - Pairs with unit 10 carry a 0.05-0.06 ps wobble with a 7.5-15 min period (0.03 ps at
    most in the others): a room cycle on unit 10's cable or splitter port, perhaps.
  - It is invisible at the oscillators' scale. It is also the kind of thing the
    comparison's temperature probes are for.

## At 1.7 days (2026-11-26 06:40 PST)

- **Unit 9 lost its source** at 05:40 PST and has been dead since 06:15 (REVC C6, updated).
  - The generator reads back as set, and the other 33120A still beats, so it is the
    connection.
  - It went as the morning cooling began (board 24.4 to 23.2 C), as unit 6 did at 03:30.
  - The bottom panel of `longrun_series.png` now shows both units.
- **The floor is unchanged.**
  - Per-day medians are 4.4-9.5 ps per transition, ADEV(1 s) 2.5-4.6e-12.
  - Over the 27.3 h quiet stretch, TDEV is 0.13-0.96 ps at 30 000 s.
  - The morning cooling moved the pairs as it did the day before, by the room's coefficients
    (below).

## At 4.1 days (2026-11-28 07:30 PST): the dead channels' cables moved

- **To 4 days, nothing moved on the board.**
  - Per-day medians held: 8.4-10.2 ps per transition on the pairs away from the grid,
    ADEV(1 s) 4.1-4.7e-12.
  - Pairs with unit 10 drifted along the 2-count grid and back (10-1 5.0 -> 8.1 -> 5.2 ps per
    transition), as C3 says they should.
  - The quiet stretch reached 75 h, with TDEV 0.18-0.42 ps at 71 100 s.
  - With each pair's ps/K taken out, the whole 88.5 h gives 0.13-0.39 ps at 94 800 s, just
    over a day.
- **Units 6 and 9 had been dead since 11-25 and 11-26** (REVC C6, C7). At ~07:20 PST Jason
  moved their cables, each with 50R:
  - the bottom 33120A from unit 9 to unit 7;
  - splitter port 8 from unit 6 to unit 8;
  - 6 and 9 parked.
- **Both beat at once.** In a 20 s check (`gateware/board/cablecheck_20261128T152606Z/`):
  - 7-1 read 44.25 ns at 11.6 ps per transition, where 9-1 had wandered over 43.85-44.78 ns;
  - 8-1 read -49.40 ns at 9.7 ps, against port 8's -49.31 ns on unit 6, so the two channels
    differ by ~90 ps.
- **The handling moved unit 2 by ~2 ps.**
  - Between the 15:14Z and 15:24Z recordings, every pair with unit 2 stepped: 2-1 by -1.8 ps,
    10-2 by +2.6 ps, and 11-2 by +2.1 ps.
  - The pairs without it (11-10, 10-1, 11-1) moved 0.5 ps or less.
  - So moving the neighbouring cables shifted unit 2's cable or splitter port. That is the
    step at the right of `longrun_series.png`, and it breaks the quiet stretch's "nothing
    touched".
  - At the GPSDOs' scale it is nothing. In a drone flight it would be 1 degree at 1.4 GHz,
    so cables want strain relief and no hands near them while recording.
- **The long run now records 7 and 8 in their places.** `night3_revb.sh` was restarted at
  15:28Z through `night3/pause`, and bringup passed 30 of 30 checks.
- **Code changes.**
  - `night2.py` pairs 8 with the splitter units and 7 with unit 1.
  - `longrun.py` reads the new recordings and reports, per day, how often each of 6, 9, 8 and
    7 got every beat.
  - The bottom panel of `longrun_series.png` keeps each source's colour across the move.
- **If 7 and 8 stay full through cool mornings,** the fault was channels 6 and 9 or the
  reseated plugs. If they drop out, it is the cables or the sources' connectors.

## At 5.4 days (2026-11-30 00:45 PST): a ramp the board's thermometers don't see

- **From ~13:30 PST Sunday (11-29 21:30Z), the pairs have ramped steadily, and still are.**
  - By 00:40 PST: 11-10 +9 ps, 10-2 -7 ps, 2-1 +3.6 ps. That is the largest move of the
    run outside the heater steps (right-hand end of `longrun_series.png`).
  - Against unit 1: unit 2 +3.6 ps, unit 10 -3.3 ps, unit 11 +4.5 ps.
- **The board stayed put.**
  - Its mean temperature rose 0.5 K to 24.3 C by 15:45 PST and then held flat while the
    ramp went on.
  - The supply current (0.324 A, hourly mean) and +3V3_A did not move.
  - The parity lock held (odd shares 0.996-1.000).
- **So it is outside the board.**
  - Heating the board moves every channel the same way: the heater steps gave +0.7 to
    +2.1 ps/K of added delay against unit 1.
  - Here the channels move with mixed signs, as the box's ports, cables and adapters do
    (the room coefficients above), but by more than a 0.5 K room change would give.
- **The PYNQ saw it too.** Over the same hours the helper, read against the PYNQ's PS clock,
  rose 20 Hz (2 ppm).
  - The TCXO is not what moved: the splitter against it stayed within its usual
    170-300 ppb.
  - So the PS clock's crystal moved, on the PYNQ board under rev B. Either the PYNQ warmed,
    or something at the bench changed.
- **The rising noise per transition is not more noise.** It is the pairs moving along the
  2-count grid (C3): 11-10 now sits near mid-grid, at 12 ps.
- **Following it.** `gateware/board/xadc_log.sh` logs the Zynq die temperature (XADC) once a
  minute into `night3/xadc.txt`, from 08:49Z (45.8 C). It only reads sysfs, and it stops on
  `night3/stop`. The die reads 44-46 C, scattered by the recordings' own load, and fell to
  43.7 C in the morning cooling.
- **At 5.6 days (06:45 PST): the room has changed, and the pairs now follow it closely.**
  - The board warmed overnight, to 25.4 C at 05:00 PST. On earlier nights it cooled, to
    22.7 C the night before. Then it cooled again from 05:30.
  - The pairs went on moving with it. 11-10 reached +15 ps from Sunday 13:30 PST, and came
    back 3.7 ps as the board cooled 1.0 K after 05:00.
  - Each pair's phase against the board temperature:

    | pair | four days before Sunday 13:30 PST | since Sunday 19:30 PST |
    |---|---|---|
    | 2-1 | +0.6 ps/K (r = 0.43) | +2.6 ps/K (r = 0.91) |
    | 11-10 | +0.2 (r = 0.06) | +8.5 (r = 0.96) |
    | 10-1 | -0.1 (r = -0.07) | -4.3 (r = -0.96) |
    | 11-1 | +0.1 (r = 0.04) | +4.2 (r = 0.95) |
    | 10-2 | -0.7 (r = -0.31) | -6.9 (r = -0.95) |
    | 11-2 | -0.5 (r = -0.30) | +1.6 (r = 0.92) |

  - These fits include the ramp, so they overstate the response. The morning cooling
    alone gives 11-10 ~3.6 ps/K. That is still 4-10x the first four days.
  - Units 10 and 11 move in opposite directions, so the change is outside the board.
    Something that tracks the room now reaches the box's ports 5 and 6 or their cables far
    more than it did. A heating vent blowing on that part of the bench would do it, and so
    would an SMA there worked loose.

## At 5.7 days (2026-11-30 08:36 PST): the cables back on 6 and 9; channel 9 is the fault

- **The test.** Jason moved both cables back, after two days with every beat on units 7
  and 8: port 8 to unit 6, and the bottom 33120A to unit 9. 7 and 8 are parked.
- **Unit 6 is full.** 6-1 reads -49,314.6 ps, within 2 ps of its last good reading on 11-26.
- **Unit 9 is not.**
  - It gave full beats for one 2 s look as the cable went on (16:37:13Z).
  - Then it fell to 4-10 % within a minute.
  - By 16:39Z it had 51 scattered edges in 20 s, in bursts, and no beat
    (`gateware/board/swapback_20261130/`).
  - The same cable and generator had given every beat on unit 7 for two days. So the fault
    is channel 9's (REVC C6).
- **The long run records 6 and 9 again** from 16:41Z (restarted through `night3/pause`), so
  that it watches both channels. `TOUCHED` marks 16:36Z.

## At 5.9 days (2026-11-30 10:44 PST): recabled to try every channel

Before the real GPSDOs go on, Jason moved the sources onto the channels not yet measured
(18:16-18:42Z, parking each channel before moving its cable).

| source | was on unit | now on unit |
|---|---|---|
| splitter (BG7TBL) port 6 | 1 | 3 |
| port 5 | 11 | 5 |
| port 2 | 2 | 7 |
| port 1 | 10 | 9 |
| port 8 (the inverted half) | 6 | 12 |
| top 33120A | 4 | 6 |
| bottom 33120A | 9 | 8 |
| HO | 13 | 13 |

- Units 1, 2, 4, 10 and 11 are parked. Unit 8's IN U.FL and HCLK's U.FL go to the scope, on
  new pigtails and new SMA-to-BNC cables (REVC C1).
- Correction to earlier notes: unit 1 had port 6 and unit 10 had port 1. The night-3 header
  had them the other way round. Nothing in the analysis depends on which port is which.
- **The 20 s check at 18:43Z** (`gateware/board/recable_20261130/`): every driven channel
  beats, with every transition in the two clusters.
  - Units 3, 5, 7, 9 (the splitter) are parity-locked (odd share 0.996-0.997). Their pairs
    run 9.2-11.5 ps per transition, with 0.19-0.32 ps in 1 s means: the same floor as 1, 2,
    10, 11.
  - Unit 12 (port 8) reads -49.48 ns from unit 3, at 7.6 ps per transition, odd share 0.81,
    as port 8 did on units 6 and 8.
  - Unit 6 (the top 33120A) reads 34.4 ps per transition with 1.14 rising edges per
    transition. That is what unit 4 always showed. So the extra edges and the 36 ps are the
    top generator's, not channel 4's.
  - Unit 8 (the bottom 33120A) reads 11.9 ps, as on 7 and 9.
- **The long run records units 3, 5, 6, 7, 8, 9, 12, 13** from 18:44Z, with hourly 300 s
  recordings of 3, 5, 7, 9. The floor pairs are now `SAME2` in `night2.py`: the same splitter
  ports as before, on the new channels (2-1 becomes 7-3, 11-10 becomes 5-9, ...).
- **Channel 9 recovered by itself.** After the swap-back it was dead for about 5 minutes
  (757 beats in the 16:41Z recording). It then got every beat in every recording until the
  recabling, and it does now on port 1. It still counts as unreliable: it failed for two
  days from a cool morning, and again for minutes after a cable went on.
- **The channel reliability map** (`longrun_series.png`, bottom panel) now shows every unit in
  every 20 s recording. `longrun.py` prints, per day and unit, the share of recordings with
  every beat.
- **At 12:30 PST: every channel full, but port 2 on unit 7 wandered.**
  - All eight driven units got every beat in all 19 recordings since 18:44Z.
  - 7-3 held at -100.5 ps until 19:15Z, dipped 3 ps, then rose 12 ps by 20:21Z. The pairs
    without unit 7 (5-9, 9-3, 5-3, 12-3) held within 0.5 ps, and unit 7's parity lock held.
  - The board cooled 0.3 K at 19:25Z, likely someone at the bench.
  - Port 2's cable is the one that stepped 2 ps when the neighbouring cables were handled on
    11-28. So this is that cable or port being sensitive to handling and air, or channel 7
    itself. Moving the cable to another port would tell which.
  - **By 18:30 PST it had moved +32 ps, in jumps.** The largest 5-minute jumps were +9.4 ps
    (14:54-14:59 PST), +4.5, +4.2 and +3.7 ps, all between 11:15 and 15:00 PST, while the
    bench was busy. It has been flat since 15:00.
  - The other pairs held: 9-3 within 1.4 ps, 5-3 within 2.5 ps, 12-3 within 2.2 ps.
  - Jumps of this kind, all one way, look like a connector or a strained cable on port 2's
    path being disturbed, not temperature. Check that its SMAs are tight, at the box and at
    the board.
  - **12-01: it jumped back.** Flat within 2 ps overnight, then -20.8 ps in one step between
    11:05 and 11:10 PST, unit 7 alone. Around 12:00 PST unit 3 moved 3.6 ps as well, seen in
    every pair with it. Both happened by day, when the bench is in use. Port 2's path moves
    ~10-20 ps when disturbed; the other cables move up to ~4 ps. It stepped again, -18 ps
    between 15:43 and 15:58 PST, and has been flat since.

## What sets the TDEV curve's time scales (from the unbroken recording)

The six pairs' TDEV has three parts (`longrun_stability.png`, pink). Each was tested
against the 4 h record and the long run. Scratch scripts are in the session's scratchpad.
The numbers are below.

1. **White phase noise, down to the corner at ~20-30 s.**
   - TDEV ≈ σ_edge / √(f_beat τ): 9 ps per transition at 1228 transitions/s gives
     0.26 ps/√τ. That matches 0.20-0.30 ps at 1 s.
   - It meets the ~0.06 ps floor at τ ≈ (0.26/0.06)² ≈ 20 s. So the corner is where two
     levels cross, not a time constant.
   - With this source, the per-transition noise is set by each pair's offset on the
     2-count grid (C3). 10-1, co-phased on the grid, has 4-6 ps per transition and
     reaches the floor earlier.
   - A cleaner source, or a higher beat, moves the corner earlier.
2. **A flat floor from ~30 s to ~1000 s: 0.05-0.07 ps on 2-1, 11-1 and 11-2.**
   - Flat TDEV is flicker-like. Pairs with unit 10 add a 0.05-0.06 ps wobble with a
     7.5-15 min period, which makes their 0.13-0.15 ps bump at 200-300 s.
   - **Ruled out:**
     - **The helper's vernier.** The TCXO moved the beat period P between 8108 and 8122
       helper cycles (about one whole cycle per 100 s while moving), so frac(P) swept
       0-1 repeatedly. Binned by frac(P), or by P mod 2 for the parity lock, the pair
       phase changes 0.03-0.09 ps peak to peak, the same as a control binned by P
       shifted an hour. The vernier residual is below ~0.03 ps.
     - **The PYNQ's own activity.** Averaged over the long run's 40 recordings in the
       window (a second process busy, pynq startup, I2C reads of the thermometers),
       the pair phase moves at most 0.015 ps (standard error ~0.01). There are no lines
       at 1/300 Hz or its harmonics.
   - **Left, not yet separated:**
     - small, fast room-temperature changes (HVAC) on the BG7TBL box and the cables:
       0.03-0.05 K at the ~2 ps/K found in item 3 would do it, and the unit-10 wobble
       looks like this;
     - flicker phase noise in the box's port amplifiers;
     - the board's own flicker (the squarers' thresholds).
   - Rev A, on the same box, read about the same (0.08-0.1 ps at 100-300 s) despite a
     very different front end, which points at the setup.
3. **The rise beyond ~1000 s is the room, mostly outside the board.**
   - Over the 27 h quiet stretch, pair 2-1 follows the board's mean temperature at
     **+1.42 ps/K (r = 0.92)**.
   - Heating the board alone (night 2's steps) moved it **-0.64 and -0.80 ps/K**: the
     opposite sign, half the size.
   - So when the room changes, about +2 ps/K of 2-1 comes from outside the board: the
     box's ports, the cables, the adapters. The board temperature is only the room's
     proxy.
   - The other pairs also disagree with their heater coefficients:

     | pair | heater steps (ps/K) | room, heater off (ps/K) |
     |---|---|---|
     | 2-1 | -0.64, -0.80 | +1.42 (r = 0.92) |
     | 11-10 | -0.63, -0.27 | +0.87 (r = 0.31) |
     | 10-1 | -1.45, -1.62 | +0.24 (r = 0.15) |
     | 11-1 | -2.08, -1.89 | +1.11 (r = 0.56) |
     | 10-2 | -0.82, -0.82 | -1.18 (r = -0.60) |
     | 11-2 | -1.44, -1.09 | -0.31 (r = -0.21) |

   - The low correlations mean the room reaches the box, the cables and the board with
     different lags.
   - The time scale is the room's (HVAC minutes, the day's hours), filtered by those
     parts' thermal time constants.

**What would separate them (hands):**
- feed the pairs from one port through a passive resistive splitter, not four ports of
  the active box;
- put the box, splitter and cables in an insulated box with a thermometer;
- warm the box alone for an hour.

If the floor and the rise drop, they were the setup. Hands-free, the most that can be
done is to log the board's thermometers every 10 s during an unbroken recording and look
for coherence at 100-1000 s.
