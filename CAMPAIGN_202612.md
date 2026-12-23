# December 2026 campaign: an undisciplined baseline, then ten days on the roof

All 13 references on the rev B board, run in two stages:

- **The baseline.** One night in the basement, with no GPS, from 2026-12-10 03:41Z.
- **The roof run.** Ten days on a campus roof with GPS, 2026-12-10 22:40Z to 2026-12-21 07:30Z. Every GPSDO has its own
  antenna.

**It is done.** The results are in [`analysis/README.md`](analysis/README.md), with a table per unit in
[`GPSDO_UNITS.md`](GPSDO_UNITS.md). The plan below is kept as it was written, with what came of it noted.

The questions come from `GPSDO_COMPARISON_PLAN.md` §0/§1/§6 and
`DroneSDR/GPSDO-comparison/README.md` §0/§7. The cabling is in `gateware/driver/cabling.py`
and `DroneSDR/GPSDO-comparison/GPSDO-PCB-Test-Setup.md`.

## 1. What the writeup and the paper must answer

1. **Which units are good, and at what.** This is phase wander over flight windows
   (W(T) at T = 1, 3, 10, 30, 60 min: rms and peak-to-peak, median, p95 and worst). It is
   reported in ps and in degrees at f_RF, alongside ADEV, MDEV, HDEV and TDEV from 10 ms to
   days (always with their bin size), and S_y(f).
2. **Is each unit as locked as it says?** This needs a confusion matrix of the reported lock
   state against the measured phase, with latencies, and how much lock information each unit
   offers a drone operator.
3. **Value for money.** A verdict for the drone, for a cart in the field (beam mapping),
   and for a permanent lab setup, plus a Pareto plot of price against W(10 min) and W(60 min).
4. **How each unit steers.** One page per unit:
   - frequency against time at 1 s, 10 s and 100 s, over minutes, hours and days;
   - the step histogram (a DAC comb shows as discrete frequencies; a sawtooth or triangular
     phase shows as steps with dwell);
   - smooth against stepped steering;
   - the loop's time constant, from the ADEV knee and from the ratio of locked to free-run
     TDEV;
   - for the ZYT-Samsung, its EFC against the measured frequency.
5. **Time to lock and to stabilize.** For each unit, time from power-on to its first fix,
   to its own lock flags, and to the time when the measured phase settles. Then: how long
   after "locked" before it is fit to fly.

**f_RF is the observing frequency** of the telescope being beam-mapped. For CHORD it is
300 MHz to 1.5 GHz, so every result is quoted in ps and in degrees at the band's two edges:

| | 300 MHz | 1.5 GHz |
|---|---|---|
| 1 ps is | 0.108 deg | 0.54 deg |
| 1 deg is | 9.3 ps | 1.85 ps |
| 10 deg is | 93 ps | 18.5 ps |

## 2. What is recorded, all the time

`gpsdo-week.service` (`gateware/board/gpsdo_week.sh`) and `serial-log.service` run on the
PYNQ. `RUN` in `~/gpsdo-dmtd/gpsdo-week.env` names the run directory: `baseline_20261210`
tonight, `roof_<date>` on the roof.

| What | How often | Where in RUN |
|---|---|---|
| Every rising edge of every unit's beat, chatter included, without a break, on the core's counter: from gateware 1.2's event FIFO (`week_record.py`, FIFO mode) | always | `cont_<UTC>/chunk_*.npz.bz2`, 60 s each |
| Every pps edge, on the core's counter (FIFO) and the PS clock (registers) | always | the same chunks (`f_pps<n>`, `p<n>`) |
| FIFO health: events, heartbeats, sequence gaps, `FIFO_DROPS`, largest read; drain gaps over 100 ms | always | the same chunks (`fifo_stats`, `stalls`); the log line |
| Every pps edge on P1-P12, on the beats' own counter and the PS clock | always | the same chunks (`p<n>`) |
| Helper counter against PS counter | 1 s | the same chunks (`live`) |
| Every unit's serial output, timestamped (NMEA incl. GSV/C/N0; TM-4 broadcast #80/#61/#64/#65/#59/#76/#69...; the ZYT-Samsung box's 4 s poll of its UCCM: EFC %, TINT, TFOM/FFOM, alarms, survey, tracking table) | as sent | `serial_<UTC>/<unit>_<hour>.log(.bz2)` |
| TF-GNSSDO `clock` / `gnss` / `uptime` | 10 s / 30 s / 10 min | `tf_gnssdo_*.log` |
| FE-5680A `S` | 10 min | `fe5680a_rb_*.log` |
| LBE-1421 HID: gps_lock, pll_locked, antenna_ok | 20 s | `lb_status.txt` |
| Board TMP1075s and the five 1-Wire probes | 60 s | `temps.txt` |
| Uptime, free space, NTP offset, last chunk | 5 min | `status.txt` |
| Supervisor events (starts, bringups, restarts) | as they happen | `events.txt` |
| **Hand events** (power, antennas, cables, touches, fan, tent) | as they happen | `notes.txt` (`gateware/board/gpsdo_note.sh 'text'` on bell) |

- **Nothing is sent to the ZYT-Samsung, the TM-4 or the NMEA units** in normal recording. The exceptions, each with
  Jason's OK, are logged in [`SETTINGS_TESTS.md`](analysis/roof_20261210/SETTINGS_TESTS.md).
  - The ZYT-Samsung box's own controller already polls everything, and a write could collide with
    it.
  - TM-4 commands can reach its NVRAM.
- **The queries, and their cadences, are in `gateware/board/week_queries.sh`.** It is re-read
  every 10 s, so it can change without a restart.
- **Lossless, and checked, chunk by chunk.**
  - Every count and core timestamp is stored exactly: steps in the smallest integer type that
    holds them, in a plain .npz, bzip2'd.
  - After writing each chunk, the writer reads it back from the disk, decodes it and compares
    it with what it recorded. The log line says `verified`, or `VERIFY FAILED`; on a failure
    the raw rows are also saved (`rawchunk_*`).
  - A raw witness copy is kept for the first two chunks of every start and then hourly.
  - `gateware/board/test_week_encoding.py` checks the scheme. It runs edge cases (empty
    units, a 32-bit count wrap, every integer limit, timestamps near 2^62), real chunks,
    and injected changes, which `verify()` must catch. A flipped bit or a truncated file
    must fail to load: 200 of 200 and 4 of 4 did. It passes on bell and on the PYNQ.
  - **Dropped by design:** each row's host (poll) time other than the first. It is when the
    PYNQ noticed an edge, not when the edge happened (the core's timestamp, kept). chunkio
    rebuilds it from `live` to within ~0.5 ms, and when polling stalled is kept in `stalls`.
- **Nothing is lost to polling any more (gateware 1.2, from 2026-12-10 06:51Z).**
  - Until then, polling the per-channel registers lost the timestamps of edges that came
    during a stall (~2 %, at best), because between polls the core keeps only the last edge.
  - From v1.2 the core also writes every edge into a 1.7 s FIFO, and the recorder drains it.
    A drain gap shorter than that loses nothing; one at a chunk's end is ~0.3 s.
  - Every event carries a sequence number, and the core counts what it could not write. Any
    loss would show as `EVENTS LOST` in the log line. None in the basement after 07:12Z; on the roof, 26 of the
    14,793 chunks lost some, most likely in stalls of the PYNQ's SD card ([`GPSDO_QUIRKS.md`](GPSDO_QUIRKS.md)).
  - The capture path (where each beat is sampled) is physically the v1.1 one: see
    `gateware/README.md`, "What v1.2 added".
  - Measured before and after: the 10 ms floor did not move, and the FIFO is drained busily,
    because 2 ms bursts measurably (~1.3 %) raised channel 13's 10 ms noise. Same section.
  - The chunks are now ~0.4 MB a minute (~0.6 GB/day), since every chatter edge is kept: the
    HP's channel alone gives 2.5 edges a beat.
  - The poll loop has CPU 1 to itself at nice -20. Everything else is on CPU 0
    (`gpsdo-cpu.conf`, the services' CPUAffinity, the interrupts). Each chunk is written by
    a child forked for it, which inherits the data copy-on-write: no copy, and no shared
    interpreter lock.
  - (In polling mode, ~1.3 s a minute of short stalls remained, from kernel threads on CPU 1;
    with the FIFO they no longer matter.)
- **Checked again on bell.** `gateware/board/verify_run.py RUN_DIR` checks that:
  - every chunk that arrived decodes, and the chunk numbers run without a hole;
  - counts and timestamps continue across every chunk boundary;
  - every witness matches its chunk exactly.
  It also reports the PYNQ's own `verified` lines and the stall share. Run on the baseline's
  first two hours (2026-12-10 05:57Z): 0 failures.
  - (Along the way: `haveged` crash-looped under the CPU pinning, ~3 s a restart, each one
    a core dump for `apport`. Both are disabled on the PYNQ.)
- **Data volume.**
  - The chunks are ~0.6 GB/day for 13 units. Each is a bzip2'd plain .npz (`bunzip2` gives a
    normal numpy file); `chunkio.load()` reads it.
  - The serial logs are ~350 MB/day raw, bzip2'd hourly.
  - A week fits on the PYNQ's SD card (4.8 GB free) even with no network.
- **Off the PYNQ.** `gpsdo_sync.sh` on bell moves finished files into
  `gateware/board/gpsdo_units_20261209/<run>/`, from cron every 15 min.
- **Recovery, tested by three reboots on 2026-12-10.**
  - The front-end board stays powered through a soft reboot, and the helper keeps running.
    So the supervisor reloads only the bitstream (`load_bit.py`), checks the helper
    (`core_ok.py`), and records.
  - It runs bringup only if the helper is dead, as after a real power cut.
  - Every step that touches I2C, USB or the PL has a timeout. Bringup once hung for good in
    pynq's `XIic_Send` after a reboot (05:03Z).
  - Reboot to recording took 6 min, most of it the PYNQ's own boot.
  - A recorder whose poll loop stops marking `alive` is restarted.
- **Stopping and updating.**
  - `touch RUN/stop` stops everything.
  - `sudo systemctl restart gpsdo-week` updates the supervisor without stopping the recorder.

## 3. What each unit tells us about its lock

From the passive logs, the manuals and the control scripts (2026-12-10):

| Unit | Lock state | Quality | Steering (EFC/DAC) |
|---|---|---|---|
| 1 TM4313 | GPS fix only (NMEA), antenna OK/OPEN | GGA/GSV | no |
| 2, 4 PLL-GPSDO boards | LEDs only (LOCK; ALM = off by >1e-8) | no | no |
| 3, 5 LBE-1421 | `gps_lock`; `pll_locked` is the synthesizer, not GPS | GGA/GSV | no |
| 6 Amazon | LCD only | no | no |
| 7 BG7TBL green+silver | GPS fix only (NMEA) | GGA (GSV lists satellites without a fix) | no |
| 8 TM-4 | #80 (0 warm-up ... 9 locked), #64, #61 Time Valid, #65 alarms | GQ, HDOP, satellites | no |
| 9 black box | LEDs only (serial jack not connected) | no | no |
| 10 HP 10811B | free-running | - | - |
| 11 TF-GNSSDO | `clock` state | `gnss` satellites, quality | no |
| 12 ZYT-Samsung (UCCM) | Master/Unlock, Normal/ALARM, 1PPS valid | TFOM, FFOM, TINT (ns) | **EFC %, every 4 s** |
| 13 FE-5680A | hardware pin only | no | no |

- **Only the ZYT-Samsung gives numbers a flight rule could use:** Master, FFOM 0, TFOM ≤ 1,
  |TINT| < 10 ns.
- **The LBE-1421, the drone unit, gives only lock bits.** This week has to measure the
  minimum time after `gps_lock` before it is fit to fly.

## 4. Tonight: the undisciplined baseline

Every unit is free-running or in holdover. This gives:
- each oscillator's own noise and drift, with no loop in the way (the reference for
  locked/free-run TDEV, the loop's time constant);
- test H1 on the LBE pair: is the drone unit's extra noise on the sky day its oscillator,
  or its loop and GNSS?
- the free-run rows of the Pareto plot;
- the HP 10811B's retrace after the oven test.

The 2026-12-09 recordings (`analysis/gpsdo_units_20261209/`) are the first 1.4 h, recorded
before this recorder.

**The baseline as recorded:** `analysis/baseline_20261210/`.
- `DATASET.md` describes the data set for the paper: units, conditions and caveats, every
  session with its gateware and problems, where each copy is, and the SHA-256 manifest.
- `baseline.py` and `plot_baseline.py` make the summary figures, fig1-fig5.
- The main session is `cont_20261210T075014Z`: gateware 1.2, unbroken, with no lost event.

## 5. On the roof: procedure

**Before moving**
- Stop cleanly with `touch ~/gpsdo-dmtd/baseline_20261210/stop`. Set
  `RUN=/home/xilinx/gpsdo-dmtd/roof_<YYYYMMDD>` in `gpsdo-week.env`.
- Note every cable that moves, and update `cabling.py` and the setup doc if a channel
  changes.
- Fit a fan on the FE-5680A. Its case was 49-50 C indoors with the top off. Under a tent in
  the sun it will be hotter, and it lost lock once already.

**Set-up**
- **Shade:** the tent, with airflow. Probe 1C28 stays on shaded ambient.
- **Probes:**
  - one probe on the antenna cable run (~6 ps/C per 30 m of LMR-240, outside every loop);
  - keep the Rb case, the ZYT-Samsung, the Vectron cans and the LBEs.
- **Antennas:** every GPSDO has its own, so their GNSS noise is independent and the hat sees
  each unit whole.
  - Write down which antenna is on which unit, and where each sits, when setting up.
  - Measure the cable lengths (~5 ns/m) when packing up.
- **Mechanical:** weigh the tent down and tie down every cable. A disturbed cable jumps
  10-20 ps, and the roof is windy.
- **Power:** a UPS if possible. Without one, a blip costs ~6 min of record and re-locks every
  unit.

**Power-up, for time-to-lock**
- Power everything at once: the PYNQ, the board and every source. Note the time with
  `./gpsdo_note.sh 'power on: all'`.
- The one limit is the board's. A channel on 50R whose source is off sits at threshold and
  draws 10-15 mA (HANDBOOK, L10). All 13 idle would be 290-420 mA through a 300 mA LDO. So
  the board should not sit powered for minutes with many sources off. Powering everything
  together keeps that window to a few seconds.
  - (The plan's "groups of three" was for switching units on one by one with the board
    running. It is not needed here.)
- The recorder starts ~3-6 min after power-on, and no unit locks that fast (~12 min for the
  TM-4 and the ZYT-Samsung on the sky day).
  - Lock times are counted from the noted power-on time. The ZYT-Samsung, the TM-4 and the TF also
    report their own uptime.
  - Every unit's frequency is measured against the others from the recorder's start. The
    Rb and the HP warm up too, so the first ~30 min have no settled anchor. If the Rb and
    the HP can stay powered (on the UPS) through the move, they will be.

**Hands off for at least 7 days**, apart from the designed tests, each logged with
`gpsdo_note.sh`:
- around day 5, antennas off for 10 min, then later for 60 min: holdover, and how each unit
  reports the loss and re-acquires. (Done once, at the takedown, all units together, for 88 min. The re-acquiring was
  not recorded.)
- at the end, a warm restart (power-cycle one group). (Not done: the run ended early, ahead of the power outage. Only
  the TM-4 was power-cycled, to see whether it kept its Static mode.)
- Sidereal-day comparisons (23 h 56 min) need the 7 days untouched.

**Network:** check the campus WiFi on the roof with a phone first. Without it, the SD card
holds the week and nothing is lost, but nobody can watch it.

- **2026-12-10, basement: the board lost the network for 6 h** (13:30-19:23Z).
  - The recorder never stopped: 0 drops, and the data waited on the SD card.
  - The campus WiFi kept dropping the board, and its old DHCP lease no longer passed traffic.
    A re-join with a fresh DHCP exchange fixed it at once.
  - The WiFi watchdog now does that by itself, after 3 minutes with no gateway
    (`PYNQ_SETUP.md` section 6.3).
- **The set-up moves as one piece.** Everything is on a magnetic board, which the puck antennas
  hold to as a ground plane. No cable moves, so `cabling.py` stays as it is.
  - Tape the coax runs and the WiFi adapter's extension cable down before carrying it.
- **All the antennas are within a metre of each other.** They see the same sky, the same
  atmosphere and much of the same multipath. Those errors are common to every unit and cancel
  in every pair, so the pairs measure each unit's receiver, oscillator and discipline, not its
  absolute time against UTC. That matches what a drone and a nearby ground station share, but
  the paper should say it.

**Weather for Dec 10-16** (NWS, Time and Date, Weather Underground on 2026-12-09): dry, highs
63-76 F, lows 44-54 F. The Farmer's Almanac's showers on the 11th-14th are the only
dissent. Check the wind before leaving the tent.

**The takedown (evening of Dec 20):** the run ended early, ahead of a wind advisory, rain and a two-day
campus power outage. Jason took it down alone, in pieces: the oscillators in boxes, then the platform
(an upside-down whiteboard, 90 x 120 cm, aligned with the building) and its plywood base. The
Amazon unit's connectors were tight. Moving the Rb's fan at 21:15 PST warmed its case from 21 to 35 °C,
so the Rb is no steady reference after that. Every unit and antenna was labelled by channel and
photographed before it came apart. Then every antenna was unplugged at about 21:58 PST (05:58Z) for an
hour of antenna-off holdover, the units powered and recording, the Rb's fan put back but the brown-paper
cover left off (damp and torn), and the Vectron-cans probe (units 2 and 4) put back by hand.

**What the holdover gave** (88 minutes, 21:57 to 23:26 PST; [`analysis/README.md`](analysis/README.md), "The
antennas unplugged"): the ZYT-Samsung and the TM-4 within 50 ns; the BG7TBL green+silver, the TF and the Amazon unit
within 1 µs; the TM4313 1.9 µs; the LBE-1421s 58 and 200 µs; the taped PLL-GPSDO board 1.25 ms. Units 4 and 9 show no
sign of having lost GPS, so their antennas may have stayed connected. The recorder was stopped at 23:30 PST
(07:30Z Dec 21): 14,793 chunks in all, every one readable on bell.

**After the roof:** a calibration run, one source into all 13 channels for 24 h (plan 1a),
and a channel swap (plan phase 4). Together they bound the board's share of every pair.

## 6. Analysis plan

**Where it stands (2026-12-22).** Done: ADEV, MDEV and TDEV with error bars, HDEV, S_y(f), the time error, the holdover, the
frequency series, and lock times from one cold start. The hat is three-cornered, with the quietest references at
each tau, and its bars come from the equivalent degrees of freedom, not from a bootstrap over all 78 pairs. Not made
yet: W(T), the price plot that rests on it, the steering pages, and the reported lock state against the measured phase.

- **One unbroken record per run.**
  - The chunks join on the core's counter.
  - Across a restart (new bitstream, new counter), the 100 ns cycle is recovered from each
    unit's pps where it is coherent with its 10 MHz (2, 4, 7, 8, 11, 12 tonight). Otherwise
    the restart is a break.
  - Pairs are timed by the core's timestamps, with bin centroids (`night.py`'s `pair()` and
    `bins()`).
- **N-cornered hat over all 78 pairs**, with bootstrap by day.
- **Per unit:**
  - ADEV, MDEV, HDEV and TDEV with confidence intervals;
  - S_y(f);
  - W(T);
  - frequency against time at three resolutions;
  - the steering page;
  - the time-to-lock timeline, with each unit's own flags drawn over the measured phase.
- **Code to reuse in `DroneSDR/GPSDO-comparison`:**
  - `analyze-decim-run.py`: the deviations, PSDs, and the step and excursion detector;
  - `deep-loops.py`: servo against sawtooth, ACF;
  - `deep-plots.py`: flight-window residuals;
  - `compare-architectures.py`;
  - `analyze-nmea-sky.py`: C/N0.

## 7. Open items

- **Roof WiFi coverage**; and a UPS. (The WiFi held for the ten days, but for a drop about every 8 h; the recorder does
  not need it.)
- **The FE-5680A's lock pin** (DB9 pin 3 in one manual variant: ~4.2 V unlocked, 0 V locked).
  Wired to a modem-status line of its FTDI cable, the serial logger could log it.
- **The black box's 3.5 mm RS-232 jack (NMEA)**, if a cable exists.
- **The HP 10811B's channel still chatters,** so its short-tau curves are the channel's.
  Check its cable and SMB before the roof. (It did the same on the roof. The bench look is F0 in
  [`PAPER_PLAN.md`](PAPER_PLAN.md).)
- The sync on bell runs from cron every 15 min (installed 2026-12-10).
