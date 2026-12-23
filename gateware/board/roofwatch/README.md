# Watching a roof run from bell

The PYNQ records by itself (`gpsdo-week`, `serial-log`), and bell's cron pulls the chunks every
15 min (`gpsdo_sync.sh`). These tools are only for watching. None of them writes to the PYNQ:
they read its files through the tunnel.

| tool | what it does | output |
|---|---|---|
| `roofmon.py DIR_OF_remote.sh` | every minute, runs `remote.sh` on the PYNQ over the tunnel | `ALERT` / `CLEAR` / `EVENT` / `STATUS` lines |
| `remote.sh` | read-only, on the PYNQ: recorder, chunk log, temperatures, die temperature, WiFi, disk, USB, each unit's GPS and lock state | one `KEY value` line each |
| `roof_freq.py` | each synced chunk on bell: every unit's frequency against the TF (unit 11), in ppb | `EVENT freq ... LOCKED` / `LEFT LOCK` (lock: within 0.2 ppb for 3 chunks; lost: beyond 1 ppb for 3), and a `STATUS freq` line |
| `../weather_log.py RUN_DIR` | every 10 min: NWS stations CMOC1, KPOC, KONT and Open-Meteo (cloud, sun, wind), plus the sun's position | `RUN_DIR/weather/` |
| `ch9_impact.py` | one-off: did unit 9's chatter disturb the other channels? (No: 2026-12-10) | stdout |

**What `roofmon.py` alerts on:**
- the recorder: not running; no chunk for 3 min; drops or gaps; a chunk not verified;
- the channels: one losing edges (cable or source off), or chattering (more than 5% extra edges;
  channel 10, the HP, always chatters; channel 9 only past 25%, since it chatters ~4k a minute
  even with its cable tightened, 00:07Z on 2026-12-11; channel 13, the Rb, only past 10%: it runs
  a few % extra all the time, +4% in the basement and +1.5 to +5% on the roof);
- temperatures:
  - over the limits: air 40, ZYT top 50, cans 55, LBE-1421s 50, Rb 55, board 50, Zynq die 80 °C;
  - rising more than 5 °C in 15 min;
- a 1-Wire bus failing 6 reads in 10 (one or two is normal on this bus);
- a serial log falling silent; USB disconnects; WiFi below −80 dBm; disk under 1 GB; memory under
  60 MB; no contact for 5 min;
- an antenna or lock alarm, from any unit that reports one (TM-4 `#65`/`#80`, ZYT, TF, the Leo
  Bodnars, the TM4313);
- a unit that had locked losing lock.

`POWER_ON` in `roofmon.py` is the roof power-on (2026-12-10 22:35:50Z), for the minutes-to-lock
line.

## Starting the tools after bell reboots

The sync is in cron already. The rest run from the shell, or from these crontab lines
(`crontab -e`):

    @reboot cd /home/jason/pcbs/GPSDO-PYNQ-Z2/gateware/board/roofwatch && python3 -u roofmon.py $PWD >> ../gpsdo_units_20261209/roof_20261210/watch/roofmon.log 2>&1
    @reboot sleep 60; cd /home/jason/pcbs/GPSDO-PYNQ-Z2/gateware/board/roofwatch && python3 -u roof_freq.py >> ../gpsdo_units_20261209/roof_20261210/watch/roofmon.log 2>&1
    */10 * * * * cd /home/jason/pcbs/GPSDO-PYNQ-Z2/gateware/board && python3 weather_log.py gpsdo_units_20261209/roof_20261210 --once >> gpsdo_units_20261209/roof_20261210/weather/cron.log 2>&1

To watch, follow the log and pick out the lines that matter:

    tail -F ../gpsdo_units_20261209/roof_20261210/watch/roofmon.log | grep -E '^(ALERT|CLEAR|EVENT|STATUS)'

`roof_freq.py` re-reads every chunk when it starts (about 12 s a chunk). It reports only locks
and losses newer than 10 minutes before it started, so a restart does not repeat old events.

## The roof run's first day (2026-12-10)

- **Power-on and recording:**
  - Everything was switched on together at 22:35:50Z.
  - The PYNQ has no clock battery: until NTP stepped it at 22:37:06Z, its clock was the
    shutdown time. The serial lines stamped 21:36-21:37Z are really an hour later.
  - The recorder started at 22:40:03Z (`cont_20261210T224001Z`).
- **Time to lock** (3 chunks within 0.2 ppb of the TF):

  | unit | locked by (Z) |
  |---|---|
  | TM4313, ZYT | ≤22:47 |
  | BG7TBL green+silver | 22:48 |
  | TM-4 | 22:59 (`#80`=9 at 23:07) |
  | LBE-1421 drone | 23:00 |
  | Amazon | 23:07 |
  | unit 9 | 23:13 |
  | PLL-GPSDO tape | 23:22 |
  | LBE-1421 cart | 23:31 |
  | PLL-GPSDO no tape | 23:37 |

- **Cover:**
  - Brown paper trapped heat: the LBE-1421s rose 5.4 °C in 15 min. Opening the north and east
    sides (~23:20Z) fixed it.
  - The Rb sits in the south-west corner, with the least airflow.
  - Cardboard boxes went over the antennas at ~23:30Z, weighed down.
- **Unit 9** (black-box PLL-GPSDO: a BNC on the unit, one BNC-to-SMA cable to channel 9):
  - Its connection is intermittent, even untouched: chatter 23:15-23:28Z, 23:30Z and 23:49Z.
    Channel 9 also gave trouble in the office bring-up.
  - Jason is re-tightening and taping it. The chatter does not disturb the other channels
    (`ch9_impact.py`).
  - In the analysis, drop channel 9's chattering minutes. The chunk log's edge count against
    channel 11 flags them.
  - **Corrected 2026-12-12: it is the unit resetting, not the cable.** Every event drops its
    10 MHz ~1.1 s (the channel's squarer oscillates meanwhile: the ~4k extra edges) and, at the
    same moment, its PPS on the separate P9 cable (~5 pulses lost, then ~0.5 s off for a few
    seconds). Afterwards its 10 MHz wanders up to ~1 ppm for 10-30 min with clean edges. 29
    events by 2026-12-11 23:24Z (about 300 by the end of the run), all in daylight (2026-12-10 23:16-00:10Z, 2026-12-11
    17:52-23:24Z); none overnight. Heat or sun is the likely cause. Jason leaves it as is: it is
    one channel, and touching it could disturb the others.
- **PurpleAir:**
  - Bolted to the parapet about 10 m S-SE, QR id `a4:e5:7c:28:d3:9a`.
  - Still to come: its sensor index (from map.purpleair.com, `select=`) and perhaps a read key.

## What came of the to-do list

The run ended on 2026-12-21 at 07:30Z. The list as written on the first day, with the outcome of each:

- **Roof plots: done**, in `analysis/roof_20261210/`. The plan was to start with ADEV, TDEV, frequency against the
  TF, the time error and temperatures. They are in [`analysis/README.md`](../../../analysis/README.md),
  "On the roof", beside the basement ones; the headline ones in the top-level README.
  - `analysis/baseline_20261210/baseline.py RUN_DIR [MAIN_SESSION]` reads any run, but writes
    `baseline.json` beside itself.
  - `plot_baseline.py` has the basement titles, and plots against the Rb (free-running here; use
    the TF or ZYT on the roof).
  - Copy both into `analysis/roof_20261210/` and adapt them there.
- **Planned tests**, each logged with `gpsdo_note.sh`:
  - around day 5, antennas off for 10 min, later for 60 min: holdover. **Done once,** at the takedown, for 88 min;
  - at the end, power-cycle groups of 3 or fewer units, with the PYNQ on its own outlet, for
    lock times to the second. **Not done;**
  - before that, check the Amazon unit (6): its antenna, antenna box and front knob, and photograph
    its screen. It has been erratic since the 00:00-00:08Z visit (time error −11 µs against the TF
    by 03:43Z). Jason left it alone: unless that visit disturbed it, it is worthless as a GPSDO.
    **Screen photographed** at the takedown (`photos/`); it stayed erratic to the end;
  - before the board comes down: a photo from overhead with a tape measure, a compass bearing,
    and the antenna-cable lengths, for the antenna-position and PPS-delay plot. **The photos are taken,** with metre
    rules; the bearing and the cable lengths are still to come.
