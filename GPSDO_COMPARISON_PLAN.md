# Comparing the thirteen oscillators: the plan

Written 2026-11-26, after rev B's first two days on the bench (`REVC_NOTES.md`,
`analysis/revb_*`). It is meant to be followed, then corrected as it meets reality.

**Since then:** the campaign ran as [`CAMPAIGN_202612.md`](CAMPAIGN_202612.md) (a basement baseline,
then ten days on the roof with an antenna per unit); its results are in
[`analysis/README.md`](analysis/README.md). The remaining measurements, from 2026-12-11, are in
[`PAPER_PLAN.md`](PAPER_PLAN.md). That plan replaces the 10811B as phase 1's source: its output
crosses twice per transition (`PAPER_PLAN.md` section 3).

## 0. In one page

**The questions**, in Jason's words:
1. Which oscillators are good and which are bad?
2. Is each one as locked as its serial port claims?
3. Which are the best value for money, and which are not worth it?
4. What does each steering algorithm look like? How continuously and smoothly are its
   corrections applied?

**The application** that sets the yardstick: drone flights that map a radio telescope's
antenna pattern last **a few minutes to an hour**. Phase wander in that range matters most.
It is also the range where temperature moves oscillators and cables, and the range rev B's
long run first left uncovered (lesson L1).

**How:**
- All thirteen oscillators on the board's thirteen channels, recorded **continuously**:
  every beat transition, no 5-minute snapshots. Their 1 pps on the board's twelve pps
  inputs, and every GPSDO's serial status, logged on the same clock.
- About **10 days** at the minimum: 2 to prepare, 1 to qualify the board on all 13
  channels, 1 of cold starts, then 7 untouched on a common antenna.
- About **4 weeks** in full: add holdover, temperature, power and mobile-mode tests,
  separate antennas, and a channel swap.

**The answers come as:**
- a scorecard, one row per oscillator;
- the phase wander in a flight-length window, per oscillator, at 1, 3, 10, 30 and 60
  min;
- a picture of each steering loop;
- a measured-against-claimed lock timeline;
- price against performance.

**Is the board good enough?** Yes, by two to four decades in that range, with one thing
still to measure (section 3):
- The board's own floor, as TDEV, is 0.05-0.15 ps from 30 s to 1000 s and 0.10-0.26 ps
  at 3000 s (the 4 h unbroken recording). It is ≤ 1.6 ps at 6 h.
- In flight terms it adds 0.2-0.34 ps rms to any 1-60 min window of 1 s means, at most
  0.57 ps at the 95th percentile: 0.15° at 1.4 GHz (`analysis/revb_longrun/continuous.png`).
- The oscillators will wander 30 ps to tens of ns over 1 min to 1 h.
- The unmeasured item is how much a source's **slew rate** changes the board's
  sensitivity to its own temperature and supply. The splitter-fed floor tests could not
  see it, because every channel had the same source.

**What Jason has to supply or decide** (section 10):
- prices;
- the RF frequency and how phase enters the antenna-pattern measurement;
- whether GPSDO settings may be changed;
- the antenna, the splitter and the serial adapters;
- disk space;
- an hour at the bench for each hands-on step.

---

## 1. What the application needs, and the measures that answer it

A flight compares phase at two ends, the drone and the ground. Each end has its own
reference, and nothing ties the two together during the flight except GPS.

- **What matters** is the phase difference between two independent references over a
  window T, from 1 min to 1 h. Either the mean is removed (only wander matters), or the
  mean and slope are removed (the frequency offset is calibrated at the start of the
  flight).
- **Why one-number ADEV misleads here.** One ADEV number at 1 s, or a TDEV quoted
  without its bandwidth, hides exactly this range (L1, L2).

The measures, all from one continuous record per oscillator:

| measure | what it answers | how |
|---|---|---|
| **Flight-window wander** W(T) | the phase error a flight of length T sees | Slide windows of T = 1, 3, 10, 30, 60 min over the whole campaign (step T/4). In each, the rms and peak-to-peak of the phase after removing (a) the mean, (b) mean and slope. Report the median, 95th percentile and worst case over all windows. Per pair directly; per oscillator by the N-cornered hat (variances add: W²(A−B) = W²(A) + W²(B)). |
| **TDEV(τ)**, 10 ms to days | the wander's spectrum; where each loop hands over from oscillator to GPS | One record at one bin size (10 ms; 100 ms for the long campaign), N-cornered hat per oscillator, with confidence intervals. |
| **ADEV / MDEV(τ)** | comparison with datasheets | Always quoted with the bin size (L2). |
| **MTIE(T)** | the worst excursion in T | Per pair and per oscillator. |
| **Glitch rate** | how often a flight is spoiled | Phase steps above X ps and frequency steps above Y, per day, from a change-point search. |

**What the numbers mean at RF.** The phase error is φ = 360° × f_RF × Δt:

| f_RF | 1 ps is | 10° needs Δt below |
|---|---|---|
| 150 MHz | 0.054° | 185 ps |
| 400 MHz | 0.144° | 69 ps |
| 1.4 GHz | 0.50° | 20 ps |
| 10 GHz | 3.6° | 2.8 ps |

At 1.4 GHz, a rubidium's ~200 ps of TDEV at 10 min is already 100°. So the answer may be
"which oscillator keeps the error below X for a T-minute flight". Section 10 asks for f_RF
so the scorecard can say it in degrees.

---

## 2. The oscillators

From HANDBOOK section 5, with unit 13 changed from the null channel to the 10811B. The
10811B has no 1 pps, and unit 13 has no pps input, so it fits there. The null channel is
not needed: every pair cancels the helper, and the board's floor is measured on its own
(phase 1).

| unit | source | output at the SMA | slew | shunt | pps |
|---:|---|---|---|---|---|
| 1 | Spectrum Instruments TM-4 | 2.00 Vpp sine (8.0 open) | 63 mV/ns | **50R first** | P1 |
| 2 | ZED-F9T #1 | 3.3 V CMOS | ~1650 | **never 50R** | P2 |
| 3 | ZED-F9T #2 | 3.3 V CMOS | ~1650 | **never 50R** | P3 |
| 4 | Leo Bodnar LBE-1421 #1 | 1.64 Vpp CMOS | ~820 | 50R | P4 |
| 5 | Leo Bodnar LBE-1421 #2 | 1.64 Vpp CMOS | ~820 | 50R | P5 |
| 6 | LB Precision GPS Ref 2021 | 2.30 Vpp CMOS | ~1150 | 50R | P6 |
| 7 | LB Mini Precision | 1.20 Vpp CMOS | ~600 | 50R | P7 |
| 8 | BG7TBL GPSDO green+silver 2019 | 2.60 Vpp sine (4.2 open) | 82 | **50R first** | P8 |
| 9 | TM4313 | 2.00 Vpp sine | 63 | 50R | P9 |
| 10 | ZYT-Samsung GPSDO (UCCM) | 1.50 Vpp sine | 47 | 50R | P10 |
| 11 | TF-GNSSDO-10 IRIG-B | 2.20 Vpp sine (4.3 open) | 69 | **50R first** | P11 |
| 12 | FE-5680A rubidium | 1.56 Vpp sine | 49 | 50R | P12 (if it has one) |
| 13 | HP 10811B | ~1.5 Vpp sine | ~49 | 50R | none |

**Notes on the line-up:**
- **Two same-model pairs: the ZED-F9Ts (2, 3) and the LBE-1421s (4, 5).** Each pair is
  exactly a drone-and-ground pair of one model. Their difference is the most direct
  answer to "what would a flight see with two of these", with no hat needed.
- **Unit 6 is the intermittent channel (C7).** Fix it before the campaign. If it cannot
  be fixed, put the least important source on it.
- **Two kinds of source.**
  - Seven slow sines (47-82 mV/ns) and five fast CMOS edges (600-1650 mV/ns).
  - The board's threshold errors (AM-to-PM, rail drift, temperature) act through 1/slew,
    so the sines are 10-30x more exposed (section 3).
- **Fill in the rest per unit:** price; serial interface and protocol; what it reports;
  whether its settings can be changed; GNSS bands; power draw; size and weight. The
  serial logger needs it, and so does the value question (Q3).

**What to expect, to be tested rather than assumed:**
- **The ZED-F9Ts are not disciplined oscillators.** Their 10 MHz is the receiver's own
  synthesized clock, so expect nanosecond-scale steps at short τ and excellent behaviour
  at long τ. They show the extreme of "how smoothly are corrections applied".
- **The Leo Bodnar units are GPS-locked synthesizers,** probably with a TCXO behind them.
- **The UCCM, TM-4, TM4313, BG7TBL and TF-GNSSDO** are, as far as we know, OCXOs steered
  through an EFC DAC.
- **The ZED-F9T needs a dual-band (L1/L2 or L1/L5) antenna and splitter** to use its
  ionospheric correction. On an L1-only feed it is a single-band receiver.

---

## 3. Lessons from rev B's bring-up, and what each changes

| # | Lesson (where) | What the plan does about it |
|---|---|---|
| **L1** | **Snapshots leave holes.** 300 s recordings reach τ ≈ 100 s and 5-minute points start at 300 s, so nothing covered 1-5 min (`analysis/revb_longrun/`, 2026-11-26). | Record every transition continuously for the whole campaign (`cont_record.py`, chunks every 60 s). The 4 h test recording joined the two curves: the TDEV floor is flat at 0.05-0.15 ps from 30 s to 1000 s. |
| **L2** | **ADEV depends on the bin size for white phase noise.** 10 ms bins and 20 s means differ 20-45x at the same τ. The board's ADEV at 10 ms bins is 4.5e-12/τ at every τ we can reach. | Quote ADEV with its bin size. Compare oscillators and board at one bin size. Rank by TDEV and W(T), which barely depend on it. |
| **L3** | **A median of short records reads low near T/3.** The 300 s recordings gave TDEV 0.04 ps at 90 s; the unbroken record gave 0.06-0.09. | Take TDEV from one long record, with equivalent-degrees-of-freedom confidence intervals; never as a median of short-record estimates. |
| **L4** | **The source can make the noise.** The BG7TBL distribution amplifier's alternate cycles differ by 24-32 ps, which locks the beat parity (C3). Harmless to means and wander, but per-edge noise becomes a function of offset. | Before cabling, put each source on the DSA875: harmonics, the 5 MHz subharmonic, spurs. Report each unit's odd-step share. No distribution amplifier between an oscillator and the board. |
| **L5** | **AM-to-PM is -81 to -134 ps/dB** for a 1.47 Vpp sine (C8). The replica bias gained at most ~2x. | Log each source's level on the scope before, after and weekly. A 0.05 dB drift on a sine source is 4-7 ps. Not a limit, but it goes in the error budget. |
| **L6** | **Slew sets the exposure to threshold drift.** The design review's arithmetic: up to 20-44 ps per mV of threshold shift on the slowest sines, ~1 ps on CMOS. The self-bias and replica bias should cancel most of it, but it has **never been measured**. +3V3_A wanders ~3 mV (3.2805-3.2841 V logged). The splitter floor tests used one slew, so they could not see it. | Phase 1b measures it with one source in two slews. If it matters, correct for it from the logged +3V3_A and board temperature. |
| **L7** | **The board has small, repeatable temperature coefficients:** 0 to -0.85 ps/K within a buffer group, -0.7 to -2.1 ps/K across (C4). **The room's coefficient is different:** +1.42 ps/K for 2-1 against -0.7 for the board alone. About 2 ps/K comes from the distribution box, cables and adapters, and the room sets the TDEV curve's rise past ~1000 s (`analysis/revb_longrun/README.md`). | Heater off, board temperature logged. Measure all 13 channels' coefficients in phase 1. **Log the room at the cables, and keep the cables bundled and out of drafts.** At a few ps/K against oscillator wander of hundreds of ps, it is bookkeeping, not a limit. But it is the same effect the flight's cables will show (phase 6). |
| **L8** | **Channels fail quietly.** Unit 6 dropped out (C7); unit 9's connection worked loose (C6); a bumped reset left no helper (C5). | Fix unit 6 first. Tie every cable down. Cable first, then power and `bringup.py`. The recorder is a service that re-runs `bringup.py` after a reset. An alarm fires within 5 min if any unit's beat rate drops. Check every unit's beat after any cabling. |
| **L9** | **Units 3, 5, 7, 8 and 12 have never carried a signal on rev B.** | Phase 1 runs all 13 on one source for 24 h before any oscillator goes on. |
| **L10** | **A source that is off leaves its channel at threshold,** drawing 10-15 mA and sometimes oscillating. More than ~3 idle unparked channels can overrun +3V3_A (HANDBOOK). | Cold starts are done in groups of three or fewer, each group's shunts moved from PARK as its sources go on (phase 2). A powered-down source's channel goes on PARK. |
| **L11** | **Crosstalk is below 0.2 ps** (`analysis/revb_tests/`). Rev A saw 1.4-1.9 ps when a neighbour went driven to undriven. | A GPSDO's holdover or power cycle won't disturb the others measurably. Watch it anyway in phase 4. |
| **L12** | **Pairs survive gaps only if the 100 ns cycle can be recovered.** A beat timestamp is modulo 100 ns. Across a recorder restart, two oscillators 1e-9 apart drift 100 ns in 100 s. | Record the twelve pps continuously. `driver.absolute_phases_ps()` resolves the integer cycle, given each unit's pps-to-10 MHz alignment, which phase 2 measures. |
| **L13** | **The helper frequency is not critical.** Means are equal to ±0.15 ps and the 1 s floor is flat from a 630 to a 3690 Hz beat. | Keep the standard 1234.4 Hz. With 13 units, polling takes ~390 µs a loop against an 810 µs beat, so it still catches every transition. |
| **L14** | **A read-only second process can record beside another** (the 4 h test ran beside the long run, which lost no beats). | Tests and diagnostics never need to stop the campaign's recording. |

---

## 4. The setup

**Cabling** (hands; HANDBOOK sections 5 and 8):
- **Cables.** One per oscillator, all the same type and similar length, bundled together
  so they share a temperature, and tied down. Label both ends.
- **Rules.** 50R on before the cable for the TM-4, the BG7TBL and the TF-GNSSDO. Never
  50R on the F9Ts. PARK any channel whose source is off.
- **After cabling,** run `bringup.py --inputs 1,...,13` and check that every unit beats.

**GPS antennas:**
- **One good dual-band antenna** with a clear sky, into an active splitter that passes
  L1 and L2/L5 to 11 ports. DC to one port only; the others DC-blocked with a load.
- **Note each GPSDO's reported C/N0.** If any is below ~40 dB-Hz, the splitter's gain
  budget is wrong.
- **Record every splitter-to-GPSDO cable length.** It shifts each pps by ~5 ns/m.
  That doesn't matter for wander, but it does for the pps comparison.
- **To take a GPSDO's antenna away** (phase 4), unplug at the GPSDO and cap the cable
  with a 50 Ω load, so the splitter's other ports see no change.

**Pps:** each GPSDO's 1 pps goes to its unit's P jack (0-5.5 V; high above 2.3 V). The
board stamps them at 10 ns in the PS clock domain. The PS clock is asynchronous to GPS,
so averaging a minute gives sub-ns means.

**Serial logging** (`serial_logger.py`, to be written):
- **One USB-serial port per GPSDO,** on bell, named by `/dev/serial/by-id`.
- **Timestamps.** Every line or message is stamped with NTP time and monotonic time, and
  kept raw and parsed.
- **Query-only by default.** Any command that changes a setting (mobile mode, time
  constant, cable delay, survey) is a logged step Jason approves.
- **Parsers per protocol.**
  - UCCM: SCPI queries, e.g. lock state, TFOM/FFOM, EFC, phase offset.
  - ZED-F9T: UBX TIM-TP (with qErr), NAV-PVT, NAV-TIMEUTC, TIM-SVIN, MON-RF.
  - The rest: NMEA plus each one's own status sentences.
  - Leo Bodnar: their USB status, where it exists.

**Temperatures and supplies:**
- **Board.** The eight TMP1075s every minute (`temps.py`, as now).
- **Room and cable bundle.** DS18B20 probes on the board's 1-Wire bus (needs C2's plug-in
  blocks) or standalone USB loggers. One on each oscillator's case, one on the cable
  bundle, two in the room at bench height and near the HVAC outlet.
- **HVAC cycles** of 10-30 min sit inside the flight range, so they are worth seeing.
- **Supply.** +3V3_A and the PYNQ's supply once a minute (`night2_host.py`, as now).

**Data pipeline:**
- **On the PYNQ.** `cont_record.py`, extended to 13 units and the pps slots, runs as a
  systemd service. It writes a 60 s raw chunk at a time (renamed when complete).
- **Off the PYNQ.** bell moves chunks every 5 min and turns each into a reduced product:
  each unit's beat phase on a 100 ms grid of helper time, which any pair can be formed
  from later.
- **What is kept.** 60 s of raw every hour, plus raw around every event (cold starts,
  antenna tests, temperature steps).
- **Size.** Raw is 33 GB a day for 13 units; the kept data is ~0.5 GB a day.
- **Check before trusting it.** The reduced product is validated against the full
  pair-series method on raw data in phase 1.
- **Disk.** bell's data disk has 34 GB free: enough, but free more or add a disk before a
  four-week campaign.

**Clocks:**
- **Host time.** The PYNQ and bell are both on NTP, and their offsets are logged
  (`chronyc tracking`).
- **Alignment to the pps.** Most GPSDOs send their status at the second, and the board
  stamps the same seconds' pps. That checks the serial-to-measurement alignment to
  better than 10 ms.

---

## 5. The phases

"Hands" means Jason at the bench; everything else runs remotely.

### Phase 0: prepare (2 days; mostly hands-free, in parallel with the long run)

| step | who |
|---|---|
| Extend `cont_record.py` to 13 units plus pps; systemd service with reset recovery; beat-rate alarm | Claude |
| bell pipeline: sync, reducer, keep-raw policy, disk guard; validate on the 4 h recording | Claude |
| `serial_logger.py` with per-model parsers, from each unit's documentation | Claude, with Jason's inventory |
| Analysis scripts: ensemble (N-hat), windows (W(T)), steering, lock check, events, scorecard | Claude |
| Fix unit 6 (C7): reseat JP601 and the SMA, then warm the spot while watching `bringup.py --inputs 6` | hands |
| Inventory: price, serial interface, settings, bands, power; DSA875 and scope on each source (level, waveform, harmonics, the 5 MHz subharmonic, spurs) | hands |
| Antenna, splitter, 11 serial adapters, temperature probes, cable ties | hands |

### Phase 1: qualify the board on all 13 channels (1-2 days)

- **1a: one source into all 13 channels for 24 h.** The source is the 10811B through
  **passive resistive splitters from one output**, not the BG7TBL box's ports.
  - The box's port-to-port differences and room sensitivity may be part of today's
    0.06 ps floor and its rise.
  - Splitters and cables go in an insulated box with a thermometer.
  - For 12 h of it, the box's ports instead, to see what the box itself adds.
  - Gives every channel's floor and temperature coefficient (with one heater step), and
    exercises units 3, 5, 7, 8 and 12 for the first time.
  - Validates the 13-unit recorder and the reducer.
  - Pass: every pair's TDEV ≤ 0.3 ps from 1 s to 1 h, and ps/K ≤ 3.
- **1b: one source in two slews (L6).** A CMOS source (an LBE-1421) through a resistive
  splitter: one copy straight in (fast edges), the other through a 10 MHz low-pass
  filter (a slow sine).
  - Twelve hours with one heater step gives the slew-dependent sensitivity to board
    temperature and +3V3_A.
  - The filter's own temperature coefficient is measured by warming the filter alone for
    an hour.
- **1c: the pps inputs.** One GPSDO's pps split to all twelve P jacks. Check the 10 ns
  counter and the inputs' relative delays.

### Phase 2: cold starts and the pps-to-10 MHz alignment (1 day)

- **Start cold.** All oscillators unpowered overnight. Power them on in groups of three or
  fewer (L10), recording from t = 0. A group's shunts go from PARK to 50R (none for the
  F9Ts) just before its sources go on.
- **Measure** warm-up and time to lock: when the serial port says "locked" against when
  the frequency is within 1e-11 and 1e-12, and when the wander reaches its steady-state
  W(10 min).
- **Why it matters for flights:** a drone's GPSDO powered at take-off flies its warm-up.
- **Also:** each unit's pps against its own 10 MHz edge, needed to resolve the 100 ns
  cycle (L12), and whether it stays put.

### Phase 3: steady state on a common antenna (≥ 7 days, 14 better; untouched)

- **This is the core data set:** W(T), TDEV per oscillator from 10 ms to days, glitch
  rates, the steering pictures and the lock timelines.
- **Seven days gives 168 independent one-hour windows**, and TDEV to two days.
- **Survey-in first.** Each timing receiver's position survey completes before day 0;
  the serial log shows it.
- **Sidereal repeats.** GPS geometry repeats every 23 h 56 min, so multipath shows as a
  sidereal-day pattern. Compare consecutive days shifted by 4 min.

### Phase 4: disturbances (2-3 days, scheduled, one or two GPSDOs at a time)

| test | what it shows |
|---|---|
| **Antenna off 10 min, then 60 min** (cap the cable at the GPSDO end) | Holdover drift; how fast and honestly the status says "holdover". On reconnection, **the loop's step response**: time constant, overshoot, maximum slew, and whether the phase comes back (a phase-locked loop) or only the frequency does (a frequency-locked loop). |
| **Temperature step:** a GPSDO in an insulated box with a small heater and fan, ±5 K over 10 min | ps per K and ps per (K/min). A drone's temperature changes in flight, and this is the number for it. |
| **Supply step:** ±10 % on the GPSDO's input, and ripple at 1-10 kHz from a bench supply | Sensitivity to the drone's power. |
| **Warm restart:** power off 5 min, on again | Lock reacquisition and phase recovery after a brief outage. |
| **Channel swap:** two oscillators' cables exchanged at the board for 24 h | The oscillator's signature should follow its cable. Separates oscillator from channel. |

### Phase 5: flight-like conditions (3-7 days each, optional but the most relevant)

- **5a: mobile mode.** Every receiver that allows it with position-hold or timing mode
  off, as it must fly.
  - A timing receiver held at a fixed position (as on the bench) has better timing than
    one solving for position every second.
  - The bench result in timing mode overstates flight performance. This phase measures
    by how much.
- **5b: separate antennas.** Two or three different antennas and cables. A common
  antenna cancels part of the GPS error between GPSDOs, and the drone and the ground do
  not share one.
- **5c: weak signal (optional).** 10-20 dB of attenuation in one GPSDO's antenna feed (a
  DC-passing attenuator). Emulates shading during manoeuvres.

### Phase 6: cables and vibration (optional, 1-2 days)

- **Cable temperature coefficient** of the cables that fly.
  - One source split into two channels, one path through the test cable in the warm box.
  - With the board's 0.07 ps floor, coefficients resolve to ~0.01 ps/K.
  - Include the PTFE "knee" near 19 °C if flights cross it.
  - Also phase against flexing.
- **Vibration.** A GPSDO on a speaker driven at 50-400 Hz, with an accelerometer (a
  phone).
  - The per-transition record samples phase at 1228 Hz, so vibration sidebands up to
    ~600 Hz are visible.
  - An OCXO's g-sensitivity (~1e-9/g) is likely the largest in-flight term for the
    better units.

**Minimum:** phases 0-3, ~10 days. **Full:** all, ~4 weeks.

---

## 6. Analysis, question by question

### Q1. Which are good and which are bad?

- **Per-oscillator TDEV and W(T)** come from the **N-cornered hat** over all 78 pairs
  (least-squares, full covariance), with bootstrap confidence intervals by day.
- **Correlated noise is the hat's trap.**
  - On a common antenna, the GPSDOs share part of their GPS error, so the hat
    *underestimates* them at long τ. A negative variance is the sign.
  - The 10811B and the FE-5680A share nothing with GPS, so their pairs with each GPSDO
    are clean.
  - Phase 5b gives the uncorrelated long-τ answer.
- **Rank** by W(10 min) and W(60 min), mean and slope removed, 95th percentile: the
  flight numbers. Also by TDEV at 1 s, 100 s, 1000 s and 1 day, and by glitches per day.
- **Same-model pairs** (F9T, LBE-1421) are read directly, with no hat.

### Q2. As locked as the serial port claims?

- **An independent lock state from the measurements.** "Measured-locked" means:
  - the frequency is within the unit's own steady-state band (from phase 3);
  - no phase excursion above 3x its steady-state W(T);
  - its pps within ±50 ns of the ensemble median.
- **A confusion matrix** against the claimed state, from phases 2-5. Plus the latencies:
  how long after losing the antenna it says so, and how long after "locked" it really is.
- **Reported against measured.**
  - EFC or DAC against measured frequency: a fit gives the DAC's gain, its lag and the
    residual. A residual larger than the DAC step means the report is not the control.
  - Reported phase error, TFOM/FFOM or qErr against what was measured.
  - Reported pps offset against the board's pps measurement.
- **Silent failures.** Phase jumps, frequency steps or pps walk while "locked".

### Q3. Value for money

- **Price against performance** on the flight measure, W(10 min) and W(60 min) at the
  95th percentile, as a Pareto plot.
- **Annotated with:** warm-up time, lock honesty, holdover, temperature and supply
  sensitivity, glitches a day, power, size and weight (a drone carries one).
- **Verdicts:** "best for the drone", "best for the ground", "good enough for ≤ 10 min
  flights", "not worth it".

### Q4. The steering algorithms

- **A frequency series per GPSDO** at 1 s and 10 s, against a quiet reference: the
  10811B up to ~100 s, the ensemble beyond.
  - The board adds ~3e-13 at 1 s (1 s means).
  - DAC steps of a few 1e-12 are visible one by one; smaller ones from 10-100 s averages.
- **Extract:**
  - update cadence (the spectrum of the frequency's derivative; the change-point
    intervals);
  - the step-size histogram (quantization shows as a comb);
  - the maximum step;
  - the share of the variance that arrives in steps rather than smoothly;
  - phase kinks;
  - the loop's time constant and damping, from phase 4's step responses;
  - the loop bandwidth, from the ratio of locked TDEV to holdover TDEV for the same
    unit (holdover shows the free oscillator, so the ratio is the loop's noise transfer).
- **Look for "hanging bridges".**
  - A receiver whose 1 pps quantization (sawtooth) is not corrected steers to an error
    that drifts slowly through ±10 ns patterns.
  - They show up as bursts of wander lasting minutes to hours: exactly the flight
    range.
  - Check against each receiver's reported qErr, where it gives one.
- **Deliverable:** one page per GPSDO with
  - its frequency against time for a quiet day and a disturbance;
  - the reported DAC against measured frequency;
  - the step histogram;
  - its loop's step response;
  - a one-paragraph description of how it steers.

---

## 7. The error budget (to be filled in by phase 1)

| term | size in 1 min to 1 h | source |
|---|---|---|
| Board floor (TDEV) | 0.05-0.15 ps (30-1000 s), 0.10-0.26 ps (3000 s), ≤ 1.6 ps (6 h, ps/K corrected) | 4 h unbroken recording; long run |
| Board in a flight window (rms, 1 s means) | 0.2-0.34 ps median, ≤ 0.57 ps 95th pct, 1-60 min | 4 h unbroken recording |
| Board temperature | ≤ 2 ps/K × the room's 1-2 K | C4; phase 1a for all channels |
| AM-to-PM | 4-7 ps for 0.05 dB on a sine source | C8 |
| Threshold drift against slew | unknown: 0 to tens of ps on the sines | L6; phase 1b |
| Cables (bundled, ~1 m) | ~0.1-1 ps/K each | phase 6 |
| **Oscillators being measured** | **~30 ps (10811B, 1 min) to tens of ns (worst GPSDO, 1 h)** | to be measured |

---

## 8. Deliverables

- `analysis/campaign/`: the scripts; a README per phase with its plots.
- **The scorecard:** one row per oscillator, with every number from section 6, the
  verdict and the price. Published as a page Jason can share.
- **One steering page per GPSDO** (Q4).
- **A one-page answer to the flight question:** for a T-minute flight at f_RF, which
  pairs of these oscillators keep the phase error below X, and for how long after power-on.
- Updates to `REVC_NOTES.md` for anything the board itself shows.

---

## 9. Risks

| risk | mitigation |
|---|---|
| A channel drops out (C6, C7) | Beat-rate alarm in 5 min; fix unit 6 first; ties on every cable |
| The Zynq resets (C5) | The service re-runs `bringup.py`; pps recover the cycle count (L12) |
| Disk fills | Keep-raw policy; bell's disk guard; free space before phase 3 |
| Common-antenna correlation biases the hat | The 10811B and Rb pairs are clean; phase 5b |
| A source's level drifts (AM-to-PM) | Weekly scope levels; it is small (L5) |
| Slew-dependent threshold drift is large | Measured in phase 1b; corrected from +3V3_A and temperature logs |
| A serial command changes a GPSDO's setting | The logger only queries; changes are approved and logged steps |
| HVAC or a door changes the room | Temperature probes; the analysis flags windows with fast temperature change |

---

## 10. From Jason

1. **Prices** paid, or today's, for each unit.
2. **f_RF**, and how phase enters the antenna-pattern measurement: are the drone and the
   ground both on GPSDOs, and is the frequency offset calibrated per flight? This decides
   which W(T) (mean, or mean and slope) is the headline.
3. **May GPSDO settings be changed** (mobile mode, time constant, survey, cable delay)?
   Default: no.
4. **Hardware:**
   - a dual-band antenna and an 11-port active splitter;
   - 11 serial adapters and a powered hub;
   - temperature probes;
   - the warm box (insulated box, small heater, fan);
   - a 10 MHz low-pass filter for phase 1b;
   - a resistive splitter, so one source can reach all 13 channels.
5. **Disk:** ~15 GB for the full campaign at the kept rate. bell's data disk has 34 GB
   free.
6. **Bench time:** about an hour each for phase 0's fixes, the phase 1 cabling, the
   phase 2 cold start, the phase 4 steps (spread over two days) and the phase 5
   reconfigurations.
