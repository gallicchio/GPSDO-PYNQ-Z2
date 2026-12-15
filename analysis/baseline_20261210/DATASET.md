# The undisciplined baseline, 2026-12-10: the unlocked control data

**What it is.** 13 GPS-disciplined and free-running 10 MHz references, measured against each
other at the same time by the rev B GPSDO-PYNQ-Z2 DDMTD board. Every rising beat edge of
every unit is timestamped, along with every PPS edge.

The recording ran in a basement lab with no GPS signal, so no GPSDO could lock. Each was in
holdover or free-running, depending on its firmware. This is the control data set: the
same units, board, cables and recorder as the roof week (GPS-locked, `roof_<date>`), with
the discipline absent.

**Where the data are.** Raw data are kept out of git (too big, and `.gitignore`d):

| Copy | Path | Disk |
|---|---|---|
| primary (cron moves them here from the PYNQ) | `bell:~/pcbs/GPSDO-PYNQ-Z2/gateware/board/gpsdo_units_20261209/baseline_20261210/` | md0 (`~/mnt/local4TB`) |
| second copy | `bell:~/gpsdo_data_mirror/gpsdo_units_20261209/baseline_20261210/` | nvme (root) |

Nothing is left on the PYNQ: the last chunks were moved off at 21:35Z, before it was shut down
for the move to the roof.

`MANIFEST_baseline_20261210.sha256` (this directory, in git) holds the SHA-256 of every
file in the run, as of its date. To check a copy, run it from `gpsdo_units_20261209/`:

    sha256sum -c MANIFEST_baseline_20261210.sha256

To refresh the second copy:

    rsync -a --exclude '*.part' ~/pcbs/GPSDO-PYNQ-Z2/gateware/board/gpsdo_units_20261209/ ~/gpsdo_data_mirror/gpsdo_units_20261209/

Before the paper, deposit the run with this file and the manifest in a public archive
(Zenodo, for example).

## The units

The channel number is the unit number. A unit's 10 MHz and its PPS are on the same number.
The authority for what is plugged in where is `cabling_*.py` in the run directory: the
recorder copies `gateware/driver/cabling.py` there at every start, and every copy in this
run is identical. Below that sits `~/DroneSDR/GPSDO-comparison/GPSDO-PCB-Test-Setup.md`,
with serial numbers, probes and dated notes.

| Unit | Source | PPS on the board | Lock information logged |
|---|---|---|---|
| 1 | TM4313 | yes | serial (9600) |
| 2 | PLL-GPSDO BG7TBL, "tape" (Vectron C4600A1 OCXO) | yes, coherent with its 10 MHz | none |
| 3 | LBE-1421 "drone" | yes | lock bit over USB HID, every 20 s; NMEA |
| 4 | PLL-GPSDO BG7TBL, "no tape" (Vectron C4600A1) | yes, coherent | none |
| 5 | LBE-1421 "cart" | yes | lock bit over USB HID, every 20 s; NMEA |
| 6 | Amazon GPSDO with knob and screen | yes | none |
| 7 | BG7TBL GPSDO green+silver 2019 | yes | serial (9600) |
| 8 | Spectrum Instruments TM-4 | yes (FILPPS: free-running before Time Valid) | serial broadcasts (9600); never send to it |
| 9 | PLL-GPSDO BG7TBL black box | yes, not coherent with its 10 MHz | none |
| 10 | HP 10811B OCXO (no GPS) | none | none |
| 11 | TF-GNSSDO-10 | yes | `clock` every 10 s, `gnss` every 30 s (115200 console) |
| 12 | ZYT-Samsung GPSDO 2019 (UCCM) | yes | its own box's polling, logged passively (57600); never send to it |
| 13 | FE-5680A rubidium (no PPS input; free-running) | none | `S` every 10 min (9600) |

All channels are terminated in 50 Ω. Each unit has its own GPS antenna; none is shared.
In the basement they see no satellites.

## Conditions and things a reader must know

- **Warm-up.** All units were powered from 2026-12-09 about 22:00Z (the LBE-1421 cart unit at
  22:05Z), so they had been on for 5.7 h or more when the baseline began at 03:41Z.
- **The HP 10811B (unit 10) is not at equilibrium.** Its oven supply was off from 00:03Z to
  00:41Z (a test; see the setup document), so its crystal had cooled and is re-settling
  (retrace) through the night. Its channel also chatters: about 2.5 rising edges per
  beat transition, from its SMB connection. The analysis handles that, but its 10 ms
  points carry the chatter.
- **The FE-5680A Rb (unit 13)** runs hot (case about 49-50 °C, inside a black enclosure with
  its top off). It lost lock on 2026-12-09 from 23:31 to 23:35Z, before this run.
- **The black PLL-GPSDO box (unit 9)** chatters lightly: about 1.3 edges per transition.
- **The board.** The rev B DDMTD with its helper at about 10.00126 MHz (each session's
  `meta.json` has `helper0`), so the beat is about 1.26 kHz. One helper cycle is 12.3 ps
  referred to the input. The board's own floor (one channel, 10 ms bins) is the grey
  curve in fig2 and fig3. The board heater stayed off all night (`heater.txt`).
- **A visit, 19:10-19:45Z.** Jason was at the bench, with a laptop on the PYNQ's serial console. The
  room probe warmed 0.4 °C and the Vectron cans 1.2 °C, and the drone candidates (2-5) moved
  by 10-70 ppb. The lab units did not move. See `FINDINGS.md`.
- **The network outage, 13:30-19:23Z.** It touched no data. During it the WiFi watchdog was
  replaced, and at 19:41Z the supervisor was restarted (the recorder kept running, the same
  process).
- **Temperatures.** `temps.txt` holds the board's eight sensors and five probes (ambient on
  the table, the ZYT-Samsung's top, the Vectron cans of units 2 and 4, the LBE-1421s, the Rb's
  case), every 60 s.

## The sessions

Each `cont_<UTC start>/` is one unbroken run of `week_record.py`: 60 s chunks
(`chunk_NNNNN.npz.bz2`, read with `gateware/board/chunkio.load`). Within a session, chunks
join with a gap of about 0.05 s (v1.1 polling) or 0.5 s (v1.2 FIFO), which the analysis
bridges. Between sessions there are gaps of 1-15 minutes. The early sessions were cut
short by work on the recorder and the gateware that night. All times below are UTC.

| Session | UTC | Chunks | Gateware, reader | Notes |
|---|---|---|---|---|
| `cont_20261210T034151Z` | 03:41-03:47 | 6 | 1.1, register polling | ended by a PYNQ reboot (recorder work) |
| `cont_20261210T035049Z` | 03:50-04:36 | 45 | 1.1, register polling |  |
| `cont_20261210T043702Z` | 04:37-04:43 | 6 | 1.1, register polling | recorder restarts (stall fixes) |
| `cont_20261210T044432Z` | 04:44-04:58 | 14 | 1.1, register polling | ended by a reboot test |
| `cont_20261210T051128Z` | 05:11-05:18 | 7 | 1.1, register polling | stalled; reboot |
| `cont_20261210T052528Z` | 05:25-05:39 | 14 | 1.1, register polling | chunks at 05:34 and 05:39 upset (all pairs jump): left out of fig1 |
| `cont_20261210T054314Z` | 05:43-05:51 | 8 | 1.1, register polling |  |
| `cont_20261210T055255Z` | 05:52-06:47 | 55 | 1.1, register polling | last v1.1 session |
| `cont_20261210T065100Z` | 06:51-06:54 | 3 | 1.2, event FIFO | first v1.2 (FIFO) session, bursty draining; chunk at 06:53 upset |
| `cont_20261210T065619Z` | 06:56-07:09 | 13 | 1.2, event FIFO | early FIFO reader: ~12k events lost per chunk 06:57-07:09 (logged); chunk at 07:07 upset. Not for stability |
| `cont_20261210T071154Z` | 07:11-07:16 | 5 | 1.2, event FIFO | v1.2, reader fixed |
| `cont_20261210T071859Z` | 07:18-07:23 | 4 | 1.2, event FIFO |  |
| `cont_20261210T072446Z` | 07:24-07:48 | 24 | 1.2, event FIFO | A/B test: busy and bursty draining in alternate chunks (drain_busy) |
| `cont_20261210T075014Z` | 07:50-21:34 | 816 | 1.2, event FIFO | **main session**: busy draining, drops 0, sequence gaps 0. The board's network was down 13:30-19:23Z; the recorder ran on, and the chunks came across afterwards (chunks 0-815 continuous, `verify_run.py` 0 failures). Ended by `touch RUN/stop` at 21:33Z for the move to the roof |

**Use for stability analysis:** `cont_20261210T075014Z`, the main session. It runs on gateware
1.2, with no event lost (FIFO drops 0 and sequence gaps 0 in every chunk's log line). The
earlier sessions are good for frequency against time (fig1) and for short-tau statistics
chunk by chunk. Two kinds of chunk are exceptions:

- **Lost events:** `cont_20261210T065619Z`, about 06:57-07:09Z. An early version of the FIFO
  reader lost about 12,000 events per chunk, and the log flags it. Leave these chunks out
  of stability statistics.
- **v1.1 polling sessions** (to 06:50Z): the register polling lost 2-5 % of beat edges at
  random, and these show as empty 10 ms bins.

The gateware's own before/after check is in `gateware/README.md` and `CAMPAIGN_202612.md`.
The 10 ms floor showed no step at the v1.1 to v1.2 switch.

## Files in the run directory

| File | What |
|---|---|
| `cont_*/chunk_*.npz.bz2` | the edges: per unit `unitN` (helper-cycle timestamp, count, host time), PPS rows `pN`, live counter `live`, FIFO stats; delta2-encoded, lossless (`test_week_encoding.py`) |
| `cont_*/meta.json` | units, helper frequency, gateware version, recorder mode |
| `cont_*/log.txt` | one line per chunk: events, drops, sequence gaps, edges per unit, drain gaps, "verified" |
| `cont_*/witness_*.npz.bz2` | uncompressed-path copies, for checking the encoding |
| `events.txt` | the supervisor's log: recorder (re)starts, reboots, bitstream loads |
| `status.txt` | uptime, memory, NTP, the last chunk line, every few minutes |
| `temps.txt` | board sensors and the five probes, every 60 s |
| `lb_status.txt` | the two LBE-1421s' status over USB, every 20 s |
| `serial_*/` | the units' serial output, hourly files, bzip2 |
| `cabling_*.py` | the cabling at each recorder start |
| `bringup_*.txt`, `core_ok.txt`, `heater.txt` | board bring-up and health |

## How the figures are made

    python3 baseline.py > baseline_summary.txt   # every chunk -> baseline.json (pairs, hats, series); ~20 min on bell
    python3 plot_baseline.py   # -> fig1_freq_wander.png ... fig5_time_error.png

What the data show so far is in `FINDINGS.md`. The method is in the docstrings: pairs timed by the core's timestamps, 10 ms bins with
centroids, and the three-cornered hat with, at each tau, the quietest pair of the four
references (13, 8, 11, 12).
