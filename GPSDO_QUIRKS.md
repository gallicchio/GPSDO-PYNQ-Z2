# Quirks of the units and of the measurement system

This file collects every odd behaviour seen in the December 2026 campaign
([`CAMPAIGN_202612.md`](CAMPAIGN_202612.md)), with the evidence for each. It covers the thirteen
GPSDOs and references ([`GPSDO_UNITS.md`](GPSDO_UNITS.md)), then the board, recorder, PYNQ and
network. Add new quirks the day they are found, and correct an entry when it turns out wrong.

**How to read an entry:**
- **What:** the behaviour.
- **When:** times in UTC, with Pacific (PST, UTC-8) in brackets.
- **Evidence:** the script, file or run note that shows it.
- **Confidence:**
  - *measured* means it is in the data;
  - *inferred* is a reading of the data;
  - *guess* is a cause not yet tested.
- **For the analysis:** what to drop, segment or mark.

**Where the evidence lives:**
- [`analysis/roof_20261210/unit_events.py`](analysis/roof_20261210/unit_events.py) scans every
  chunk of a run. For each unit it lists the episodes in `unit_events.txt`:
  - PPS pulses missing or off time;
  - a 10 MHz absent for more than 10 ms;
  - chatter (more short beat intervals than usual);
  - frequency steps of more than 10 ppb a minute.
- The roof run's notes are `roof_20261210/notes.txt` on the PYNQ, copied to bell as
  `gpsdo_units_20261209/notes_bell.txt`. They are written with `gateware/board/gpsdo_note.sh`.
- Every setting sent to a unit is logged in
  [`analysis/roof_20261210/SETTINGS_TESTS.md`](analysis/roof_20261210/SETTINGS_TESTS.md).

**Terms:**
- A *chunk* is one minute of recording.
- A *beat edge* is one cycle of the ~1245 Hz beat between a unit's 10 MHz and the board's helper.
  A clean minute has about 74,700 of them, so one edge a minute is about 1.7 ppb.
- *Chatter* is extra edges: a slow or noisy input crosses the squarer's threshold more than
  once per beat.

Status: the complete roof run, 2026-12-10 22:36Z to 2026-12-21 07:30Z (14,793 chunks), and the basement
baseline (2026-12-10, 816 chunks). Counts inside an entry are as of the date it gives.

## Summary

| Unit | Quirk | Confidence | For the analysis |
|---|---|---|---|
| 1 TM4313 | turns its PPS off for 1.5-2 min at each loop jump of 20-50 ppb, with its GPS fix kept; twelve jumps in the ten days, in clusters (three within 63 min, three within 12 h, two within 52 min), the eighth and the eleventh in daylight; after each its 10 MHz came back 9-12 cycles (0.9-1.2 µs) late, about 13.4 µs in all, while its PPS did not move (after the eighth and ninth it wandered ±0.3 µs for 10-15 min) | measured | mark each ~5 min window; its 10 MHz time error has steps |
| 2, 4 PLL-GPSDO boards | a 5 MHz component in every chunk; -25 and -52 ppb/°C free-running; without GPS unit 2 runs off by hundreds of ppb after ~10 min | measured | none (it shows at short tau only) |
| 3, 5 LBE-1421 | GGA stamped at x.90 s; +20-24 ppb/°C; the cart unit is 10x noisier minute to minute at 30 °C than at 17 °C, the drone unit not; the drone unit drops two PPS pulses now and then, twice with a step of its 10 MHz phase (-27 and +40 ns); without GPS both are 2-4 µs out after 5 min | measured | none: a 27 ns step is not a cycle slip (the join check allows 20 ns) |
| 6 Amazon | PPS pulses missing (0.4 %) or 100-300 ms off; frequency jumps of ±5-20 ppb a minute; never pulls its time error back; a hundred times steadier with its antenna unplugged | measured | not trustworthy beyond a few minutes; no PPS-based time error |
| 7 BG7TBL green+silver | -7e-11 to -9e-11 offset (the known pre-2020 bug); walks off 250-330 ns/h, never pulled back; u-blox 7 sawtooth and hanging bridges | measured | report as found; the bridges do not reach its 10 MHz |
| 8 TM-4 | at power-on its PPS is 284 ms off the second for ~5 min; Dynamic mode (as it came) is 2-9x noisier than Static from 1 s up; 3.1 ps extra jitter per transition on its channel; in Static, 2-8x noisier at 20 s by day (09:00-18:00 PST) than at night | measured | segment at its 06:52Z Dec 11 change to Auto Survey; storage rule |
| 9 PLL-GPSDO black box | resets itself in daylight on the roof (about 300 times in the run, every day, all between 09:13 and 16:20 PST; never at night); with no GPS, its frequency sweeps 1.6 ppm with a 27 min period | measured | drop each reset and the 30 min after; drop its basement data |
| 10 HP 10811B | ~2.4-2.8 edges per beat on its channel; settling for its first three days on the roof (+3 ppb/day at first), then following the day's temperature | measured | needs its own deglitch; remove its drift |
| 11 TF-GNSSDO-10 | none in the scan; its receiver navigates, and its 10 MHz follows its reported height at about -1/c | measured | the time-error reference; see "Height into time" |
| 12 ZYT-Samsung | 2.6 ps extra jitter per transition on its channel (fig. 14), gone by 1 s; two garbled serial answers (` O` and `NON` for `NONE`, 07:23Z Dec 18 and 05:09Z Dec 19), false hardware alarms | measured | the frequency reference |
| 13 FE-5680A Rb | 5-10 % extra edges, more when cold | measured | its own deglitch |
| 1, 3, 11 (and 5, 7) | height into time: units whose receivers navigate (position not held) move their 10 MHz by about -1/c (-3.3 ns/m) with their reported height, within an hour; the LBE cart's position is filtered 4x harder than the drone's | measured | the hat's GPS-correlated part includes this; hold position where the unit allows |
| LB Mini (no channel) | standard u-blox M8, no timing mode, 97.6 kHz timepulse; its USB read hung once | measured | |
| Recorder | FIFO overflows in 26 of the 14,793 roof chunks, the last at 23:45 PST Dec 19 (362, 1019, 1029, 2160, 5281, 6672, 7018, 7563, 8016, 8028, 8073, 8373, 9300, 10049, 10820, 11132, 11207, 11540, 11603, 11727, 11800, 12090, 12617, 12815, 12996, 13381), seven of them in 24 h; every one a stall of 1.8-17 s at a chunk boundary; the SD card's write stalls: caught at the boundary of 11800, 12090, 12617, 12815, 12996 and 13381 in the recorder's own end-of-chunk work, which takes 0.53-0.61 s of the FIFO's 1.7 s at every boundary; not swap, not bell's sync, not the roofwatch poll | measured | drop those chunks; a fix in the recorder waits for Jason |
| Temperatures | the I2C controller hangs; a watchdog restarts the loop within ~2 min, 25 times from Dec 12 to Dec 20 | measured | gaps of 2-15 min in temps.txt |
| Network | the roof WiFi drops every ~8 h 5 min for ~6 min | measured | none: recording is local |
| PYNQ clock | ran an hour slow at boot until NTP stepped it | measured | serial lines before 22:37:06Z Dec 10 are ~1 h late |
| Squarer | with no input it oscillates briefly (~150 kHz) | measured | an absent input adds edges as well as removing them |

## The units

### 1 TM4313

**PPS off at each loop jump.**
- **What:** at each of its large frequency jumps (twelve in the ten days on the roof) the TM4313 switches its
  PPS off for about 1.5-2 min. Its receiver keeps its fix the whole time: NMEA quality 1, 14-16 satellites,
  position steady, sentences on time.
  - Its 10 MHz keeps running. It moves 20-50 ppb, about 3 µs of phase out and back, and settles
    within ±0.1 ppb in ~5 min.
  - Each jump comes after a 1.5-5 s stall in its receiver's NMEA output.
  - The stalls themselves are common and mostly harmless: up to 20 an hour all night, with no
    oscillator event.
- **When** (the PPS stopping; a chunk's time stamp is its end, so each chunk covers the ~60.6 s
  before it, and a chunk's pulse count says when in it the PPS stopped or came back):
  - Dec 11: 09:59:27Z (01:59 PST), 10:43:25Z (02:43) and 11:02:41Z (03:02). Chunks 673-675,
    716-718, 735-737.
  - Dec 12: 09:21:30Z (01:21 PST). Chunks 2062-2064.
  - Dec 14: 01:59:30Z (17:59 PST Dec 13). Chunks 4478-4480: 20, 0 and 44 pulses, so off to
    ~02:01:27Z, about 2 min. Its 10 MHz against the ZYT-Samsung: -41.1, +12.9, +8.0, -0.2 ppb a
    chunk, then within ±0.1 ppb. The chunk means add up to about -1.24 µs, about 12 cycles
    again. Its PPS stayed -0.1 µs from the ZYT-Samsung's.
  - Dec 14: 03:25:45Z (19:25 PST Dec 13), 86 min later. Chunks 4563-4565: 47, 0 and 18 pulses,
    off to ~03:27:41Z. 10 MHz -13.5, -32.8, +26.7 ppb, then within ±0.4 ppb. About -1.21 µs,
    about 12 cycles. PPS still -0.1 µs from the ZYT-Samsung's.
  - Dec 14: 13:50:09Z (05:50 PST). Chunks 5182-5184: 29, 0 and 35 pulses, off to ~13:52:06Z.
    10 MHz -31.5, -2.5, +15.4, +1.0 ppb, then within ±0.5 ppb. About -1.14 µs, about 11
    cycles. PPS -0.1 to -0.2 µs from the ZYT-Samsung's.
  - Dec 15: 17:40:33Z (09:40 PST), in the sun. Chunks 6837-6839: 38, 0 and 27 pulses, off to
    ~17:42:30Z. Before it, three NMEA stalls of 1.6-1.7 s at 17:40:06-17:40:18Z; fix kept (quality
    1, 13-15 satellites). 10 MHz against the ZYT-Samsung -19.0, -21.7, +20.2, +3.1, +1.3 ppb, then
    -0.3 to -0.5 ppb for 10 min: within ±0.2 ppb only from ~17:57Z, slower than the night-time
    ones. About -1.01 µs (2 min means: -8 ns at 17:28-17:38Z, -1017 ns at 18:04-18:14Z), about
    10 cycles; -1.03 µs against the TF, the ZYT-Samsung's own wander against the TF making the
    difference. **Its PPS moved this time:** +0.1 to +0.2 µs from the ZYT-Samsung's when it came
    back, -0.3 µs at 17:46-17:49Z, -0.2 µs to 17:55Z, then its usual -0.1 µs from 17:56Z.
  - Dec 16: 08:37:59Z (00:37 PST). Chunks 7726-7728: 49, 0 and 16 pulses, off to ~08:39:57Z. Before
    it, four NMEA stalls of 1.7-1.9 s at 08:37:42-08:38:01Z; fix kept (quality 1, 13 satellites).
    roofwatch: +31.3 ppb against the TF by the 08:39Z chunk. About -0.92 µs, about 9 cycles, against
    both the ZYT-Samsung and the TF (30 s means: -19 ns at 08:28-08:34Z; -925 to -940 ns at
    09:00-09:10Z), settled by ~09:00Z. Its PPS again: +0.2 µs from the ZYT-Samsung's when it came back,
    -0.2 µs to 08:46Z, then -0.1 µs.
  - Dec 16: 09:29:07Z (01:29 PST), 51 min after the ninth. Chunks 7777-7779: 28, 0 and 37 pulses, off
    to ~09:31:17Z, after one 2.2 s NMEA stall at 09:28:53Z; fix kept (quality 1, 12-14 satellites).
    About -1.23 µs, about 12 cycles, against the ZYT-Samsung (30 s means: +2 ns at 09:15-09:26Z;
    -1218 to -1229 ns at 09:40-09:59Z; -1.22 µs against the TF), settled within ~9 min. Its PPS stayed
    at -0.1 µs this time.
  - Dec 17: 00:00:20Z (16:00 PST Dec 16), 14.5 h after the tenth, in daylight. Chunks 8640-8642: 28, 0
    and 37 pulses; roofwatch: +12.2 ppb against the TF by the 00:02Z chunk. Its 10 MHz slewed at about
    65 ppb to -3.4 µs behind where it was by 00:01:24Z, came back, and settled by ~00:20Z: -1.20 µs,
    12 cycles, against both the ZYT-Samsung and the TF (10 s means: -2160 ns at 23:58-00:00:14Z; -3362
    ns at 00:20-00:40Z). Cut out of fig. 5 for stretch e. Before it, three NMEA
    stalls of 2.1-3.6 s at 23:59:20-23:59:28Z and one of 1.5 s at 00:00:11Z; fix kept (quality 1, 13-15 satellites).
  - Dec 19: about 14:15Z (06:15 PST), 62 h after the eleventh, before sunrise. Chunks 12340-12342 lost
    3, 60 and 54 pulses between them, after two NMEA stalls of 2.0-2.1 s at 14:15:26 and 14:15:33Z; fix kept
    (quality 1, 13-16 satellites). -1.20 µs, 12 cycles, against the TF and
    -1.21 µs against the ZYT-Samsung (4-min means of the 1 s phase: +38 ns at 14:12Z; -1160 to -1174 ns
    at 14:30-15:15Z), while the ZYT-Samsung held within 10 ns of the TF. Its slew was still under way at
    the starts of chunks 12341 and 12342, so the join into 12341 misses the line by 33 ns (100 ms means;
    the one into 12342 42 ns in 1 s means), past JOIN_OK, and on Dec 20 stretch e showed the TM4313 to 1 s
    only. Not a step in its phase; a join check that cannot follow a 65 ppb slew. From Dec 21 `roof.py`
    lets these two joins through for the TM4313 alone (JOIN_CHECKED, checked by hand against the 12-cycle
    step above), and it is back in stretch e's long taus, in fig. 5 (the jump cut out) and in hat2. (tm4313_cycles.py with the times
    changed.)
  - The first four were in the small hours. Three came within 12 h on Dec 13-14, as Dec 11's three
    came within 63 min. The eighth came 28 h after the seventh, the first in daylight; the ninth
    15 h after that, in the small hours again, and the tenth 51 min after the ninth. The eleventh came
    14.5 h after the tenth, at 16:00 PST, the second in daylight. The twelfth came 62 h after that, at
    06:15 PST, before sunrise.
  - None began on the hour, though the eleventh began 20 s after one (00:00:20Z). Two began about 30 s before one (09:59:27Z and 01:59:30Z), which
    may be chance. (The times first written here were one chunk late, the chunk's end read as
    its start; corrected 2026-12-14 from the 10 s phase, whose step at 01:59:40Z agrees.)
  - Smaller kicks with no PPS lost: Dec 11 09:00Z (01:00 PST, -1.1 ppb) and 13:56Z
    (05:56 PST, -0.8 then +0.6 ppb).
- **Whole cycles lost:** after the Dec 12 jump its 10 MHz did not come all the way back.
  Against the TF it settled 1.21 µs behind where it was (01:15 PST: +39 ns; 01:30: -1188 ns;
  then -1188 to -1219 ns through 09:50 PST). That is 12 whole cycles of 100 ns, within the
  ±30 ns it wanders. Its PPS did not move: -0.1 µs from the ZYT-Samsung's before and after, at the
  scan's 100 ns resolution. So its loop puts the 10 MHz back in phase with its PPS only modulo
  one cycle. A user who counts 10 MHz cycles for time sees a lasting 1.2 µs step; one who uses
  its PPS does not.
- **The Dec 11 jumps did the same** (checked 2026-12-12, `tm4313_cycles.py`: its phase against
  the TF and the ZYT-Samsung, 1 s means joined chunk to chunk, 4-minute means; the ZYT-Samsung against the TF
  stays within 20 ns over the same hours). Against the ZYT-Samsung: -3 ns at 09:50Z, then
  -1114 ns after the 10:00Z jump (-1.11 µs, 11 cycles), -2274 ns after 10:43Z (-1.16 µs, about
  12) and -3142 ns after 11:02Z (-0.87 µs, about 9; that jump crosses a 35 ns chunk join, so
  its count is uncertain by one cycle), steady to 12:20Z. Its PPS stayed at -0.1 µs from the
  ZYT-Samsung's in every chunk (`unit_events.json`). With Dec 12's, its 10 MHz has slipped about 4.3 µs
  against its own PPS in four jumps, about 7.9 µs in the seven to Dec 14 13:50Z (the last three
  from chunk means, about 1.1-1.2 µs each), about 8.9 µs with Dec 15's, about 11.0 µs in the ten to Dec 16 09:29Z, and
  about 13.4 µs in all twelve.
- **At power-on:** no PPS for the first ~2 min (chunks 0-1), until its first fix.
- **Evidence:** `unit_events.txt`; `roof_b.json` (`long["1-11"]`, 10 s phase) and
  `fig5_time_error_b.png`; for Dec 15, chunks 6826-6869 (1 s means joined as in `tm4313_cycles.py`)
  and its serial log `tm4313_20261215T17.log`; the notes for 2026-12-11T11:03Z and 2026-12-12T09:40:00Z;
  `SETTINGS_TESTS.md` (10:14:35 and 10:43 Dec 11). The 07:16Z NMEA change was undone, and the
  10:43Z event came after the undo, so the extra messages were not the cause.
- **Confidence:** measured. The cause is unknown. One forum user tied TM4313 lock-ups to the
  microcontroller (`shapirus2024tm4313`).
- **For the analysis:**
  - Mark ~5 min around each jump. They are the unit's real behaviour, so keep them in the
    as-a-user-sees-it statistics, and also give the statistics without them.
  - [`PAPER_PLAN.md`](PAPER_PLAN.md) 7.2 item 5, logging its loop through the MCU jumpers on the last day, was
    not done: the run ended early. It can be done on the bench.

### 2 and 4 PLL-GPSDO boards (BG7TBL, tape and no tape)

**A 5 MHz component.**
- **What:** every beat-to-beat step is an odd number of helper cycles, in every chunk, in the
  basement and on the roof: odd share 1.000. Alternate 10 MHz cycles arrive early and late, so
  the output carries a 5 MHz-family component.
- **Evidence:** `analysis/floor_compare_revb/parity_units.py`; [`PAPER_PLAN.md`](PAPER_PLAN.md)
  section 3.
- **Confidence:** measured.

**Temperature.**
- **What:** free-running, unit 2 moves -25 ppb/°C and unit 4 -52 ppb/°C. When Jason was at the
  bench for 35 minutes, they fell 44 and 72 ppb.
- **Evidence:** [`analysis/baseline_20261210/FINDINGS.md`](analysis/baseline_20261210/FINDINGS.md)
  conclusion 2.
- **Confidence:** measured. It rests on a 1-2 °C range, so the coefficients are indicative.

**Warm-up on the roof.**
- **What:** after power-on, unit 2 stepped tens of ppb a minute for its first 11 min, and unit 4
  hundreds of ppb a minute for its first 22 min.
- **Evidence:** `unit_events.txt`, chunks 5-15 and 5-26.
- **Confidence:** measured.
- **For the analysis:** start the roof statistics after the first-lock times in
  [`GPSDO_UNITS.md`](GPSDO_UNITS.md).

**Phase walk.**
- **What:** the taped board walked +540 ns over the first night.
- **Evidence:** README, roof section.
- **Confidence:** measured.

**Without GPS, unit 2 lets go of its frequency; unit 4 did not notice (the takedown, Dec 20).**
- **What:** with the antennas unplugged at 21:57 PST Dec 20 (05:57Z Dec 21), unit 2 held to 1 µs for
  10 minutes, was 37 µs behind after 25, then ran 210-410 ppb fast to +1.25 ms after 88. In the basement, free-running, it
  was +737 ppb. Unit 4, the same model, kept the same minute-to-minute scatter (0.16 ppb, 0.18 before) and
  stayed within 0.24 µs, as if it still had GPS.
- **Evidence:** `analysis/roof_20261210/holdover.txt`, fig. 21.
- **Confidence:** unit 2 measured. Unit 4: that its antenna was still connected is a guess; the board has no
  serial log to tell.
- **For the analysis:** unit 4's row is not a holdover result.

### 3 and 5 LBE-1421 (drone and cart)

**GGA at x.90 s.**
- **What:** its GGA comes once a second, stamped at x.90 s, not on the second. It uses GPS only,
  with SBAS (fix quality 2).
- **Evidence:** [`GPSDO_UNITS.md`](GPSDO_UNITS.md), GNSS receivers.
- **Confidence:** measured.

**Temperature.**
- **What:** free-running, +20-24 ppb/°C.
- **Heat under cover:** under the brown-paper cover on the roof, both LBE-1421s rose 5.4 °C in
  15 min. The cover was opened at 23:12Z Dec 10.
- **Evidence:** `FINDINGS.md`; the 23:12:39Z note.
- **Confidence:** measured.

**The drone unit's PPS hiccups, and a phase step.**
- **What:** seven times in the run its PPS missed pulses or put one off the second:
  - Dec 11 at 11:28Z (03:28 PST, chunk 760): a spurious pulse 0.16 s after a good one, then the
    next two missing.
  - Dec 12 at 09:59:18Z and 09:59:19Z (01:59 PST, chunk 2098): the last two pulses of the chunk
    missing. The ZYT-Samsung's PPS has both in the same chunk, so this is the unit, not the chunk's edge
    (an earlier version of this file said otherwise).
  - Dec 12 at 11:20Z (03:20 PST, chunk 2179): two missing.
  - Dec 17 at about 11:50Z (03:50 PST, chunk 9343): two missing and one pulse 0.14 s off; and 11 min
    later, about 12:01Z (04:01 PST, chunk 9354), one pulse 0.26 s off. Both came with a quick rise of its
    10 MHz phase against the TF: about +30 ns over 11:49-11:51Z and +13 ns within 30 s at 12:01Z (10 s
    means). That is the size of its usual wander in PLL, if faster, and neither stayed, unlike Dec 12's
    step. Stretch e (all units as they came, the drone in PLL).
  - Dec 20 at about 03:58Z (19:58 PST Dec 19, chunk 13155): two missing and one pulse 0.14 s off; and
    about 10:12Z (02:12 PST, chunk 13526), one pulse 0.35 s off (`unit_events.txt`). The first came with a phase
    step: +40 ns against both the TF and the ZYT-Samsung in 30 s, at 03:57:30-03:58:00Z, and it stayed (a median of
    +36 to +40 ns over the next half hour). The second did not: +11 ns, within its usual wander.
- **The phase step:** a minute before the 09:59Z hiccup, from 09:58:20Z, its 10 MHz phase
  against the TF stepped by about -27 ns in 20-30 s and stayed there (10 s means: 42, 34, 16,
  14 ns). Its PPS, read at 100 ns resolution, shows nothing. Most likely the receiver lost
  and regained its timing solution and the loop slewed. The other two hiccups up to
  then show no step; Dec 20's first one does (+40 ns, above).
- **For the analysis:** the step crosses the join of chunks 2097 and 2098 (misfit 14.6 ns).
  The long-tau check took joins over 10 ns as possible 100 ns cycle slips and cut the unit off
  at 1 s. A 14.6 ns misfit cannot hide a whole cycle, so the check now allows 20 ns
  (`JOIN_OK` in `roof.py` and `plot_roof.py`). The step is in the unit's ADEV and TDEV.
- **Evidence:** `unit_events.txt`; the raw PPS times of chunks 2096-2100; `roof_b.json`
  (`long["3-11"]`, 10 s phase).
- **Confidence:** measured.
- **The cart unit:** no episodes.

**Without GPS they are µs out within minutes.**
- **What:** with the antennas unplugged (21:57 PST Dec 20), the drone unit was 2.2 µs behind after 5 minutes and 58 µs
  ahead after 88, the cart unit 4.1 µs ahead after 5 and 199 µs behind after 88: up to +39 and -74 ppb.
- **Evidence:** `holdover.txt`, fig. 21. One evening, the board at 12-15 °C.
- **Confidence:** measured.

**Time walk.**
- **What:** the cart unit fell to -800 ns at 00:40Z Dec 11 (16:40 PST Dec 10), then climbed back.

**The cart unit is noisy when warm.**
- **What:** its minute-to-minute frequency scatter follows its case temperature. Locked, against
  the TF, the sd of its 1-min frequency in each hour is:
  - 0.04-0.06 ppb at 16-18 °C (the Dec 11 night): the quietest of all 13 units;
  - 0.1-0.2 ppb at 20-24 °C;
  - 0.4-0.7 ppb at 27-33 °C (09:00-15:00 PST Dec 11, in the sun), with ±400 ns of time error
    (`fig5_time_error_b.png`).
  - Correlation over 43 hours: 0.89 with the temperature, 0.07 with its rate of change.
  - In the sun it goes past roofwatch's 1 ppb "left lock" line for tens of minutes, either way:
    - -1.57 ppb at 23:13Z Dec 12 (15:13 PST), back by 23:59Z;
    - -1.16 ppb at 19:52Z Dec 13 (11:52 PST, its case at 27.6 °C), back by 20:28Z;
    - +1.01 ppb at 22:59Z Dec 13 (14:59 PST, case 27.7 °C), back by 23:06Z.
    - The drone unit has not done this since the first evening.
- **The drone unit, side by side:** 0.09-0.20 ppb at every temperature. Same model, same
  settings by its status report, the same probe (3928, on the pair).
- **Not the GPS:** the two have the same satellites (7.7-10.7 an hour), the same HDOP, and the
  cart's signals are 1-3 dB stronger (`skyD` hourly means, 2026-12-12).
- **Cause:** unknown. Candidates: its oscillator (an activity dip, or a warmer spot on the
  board), or its loop. The FLL tests (Dec 14-16) run at the same time of day for both units.
- **For the analysis:** the cart's statistics depend on the time of day. Give day and night
  separately, or at least say which.
- **Against the RFSoC test (2026-09-01):** the same two units by serial (drone `0C7BB80E50E2`,
  cart `0C7BB8100134`, there called "Ground"). There, in a tent's shade, the drone unit was
  6.4 times noisier at 20 s (2.9e-10 against 4.6e-11; `DroneSDR/GPSDO-comparison`
  `sky-day-20260901-analysis.md` section 6). On the roof, ADEV against the TF in 3 h windows:
  - at 20 s: the drone 1.1-1.4e-10, day and night; the cart 5-6e-11 at night (still the
    quieter, by 2-2.5 times) and 1.8-1.9e-10 at 11:00-17:00 PST (in the sun);
  - at 100 s: the drone 0.7-1.3e-10; the cart 4-8e-11 at night and 4.0-4.4e-10 in the day.
  - So the September ranking holds at night. The cart's daytime noise is what makes it the
    worse unit over the whole stretch (fig. 5, 905 ns p-p against the drone's 302 ns).
- **Evidence:** `roof_b.json` (`y["5-11"]`, `y["3-11"]`, `long["3-11"]`, `long["5-11"]`, probe 3928);
  `fig1_freq_wander_b.png`.
- **Confidence:** measured.

**Switching between PLL and FLL (the settings tests, Dec 14-16).**
- **The switch steps the phase:**
  - the drone +2.31 µs going into FLL (16:00 PST Dec 13, 00:00Z Dec 14) and +8 ns coming back a day later;
  - the cart +3.59 µs over about 60 s going into FLL (17:00 PST Dec 14, 01:00Z Dec 15; 10 s means +535,
    +2345, +572, +87, +16 and +7 ns), and **+4.24 µs coming back** (17:00 PST Dec 15, 01:00:05-01:00:50Z;
    +425, +2822, +810, +122, +19 ns).
  - Each stretch starts 2 min after its switch, so no plot contains a step.
- **Back in PLL, the phase returns only modulo one 100 ns cycle.** Against the TF, from just before each
  switch into FLL (the phase joined chunk to chunk over the whole test):
  - the drone: +2.25 µs going in, +0.82 µs of walk in 24 h of FLL, +17 ns coming out; settled at
    +3.09 µs, 31 cycles and -8 ns. It came back to the nearest cycle.
  - the cart: +3.60 µs going in, -0.72 µs of walk, +4.24 µs coming out; settled at +7.13 µs, 71 cycles
    and about +30 ns. It slewed 42 cycles to reach one.
  - Their PPS, read at 100 ns, stayed on the ZYT-Samsung's through both tests. As with the TM4313's loop
    jumps, someone counting 10 MHz cycles for time sees a lasting step; someone using the PPS does not.
- **In FLL the two units are alike at short tau.** ADEV against the TF at 20 s, at night, in 3 h windows:
  - in FLL: the drone 2.5-3.3e-11, the cart 2.5-5.1e-11;
  - in PLL: the drone 1.2-1.4e-10, the cart 4.5-6.1e-11.
  - So the drone's PLL loop is what makes it the noisier unit at short tau, on the roof and in the
    RFSoC test.
- **From 100 s up, the two modes differ by less than the weather does.** The drone's FLL day is up to 1.5 times worse
  than stretch b's PLL from 130 to 1000 s, but against its own PLL day after, as warm, by at most 1.17 times
  (`SETTINGS_TESTS.md`). At night the cart is 2.8e-11 to 1.1e-10 at 100 s in FLL, against 1.7-8.0e-11 in PLL.
  - In FLL the drone's phase wandered 432-695 ns in 13 h windows against the ZYT-Samsung, against
    159-366 ns in PLL.
- **Within a second (PEACC's test, sd of 200 ms means less each second's mean, against the ZYT-Samsung):**
  - the drone 42.7 ps in FLL against 60 ps in PLL;
  - the cart 83 ps over its whole FLL day (43 ps in that night alone) against 72-108 ps in PLL (whole days). By
    day, when it is warm, most of the gain is lost.
- **Evidence:** `lbe_fll.txt`; `peacc_test.txt`, `peacc_test_c.txt`, `peacc_test_d.txt`;
  [`SETTINGS_TESTS.md`](analysis/roof_20261210/SETTINGS_TESTS.md) (the rows of 2026-12-14 to 16).
- **Confidence:** measured.

### 6 Amazon (knob and screen)

**PPS misses and displaced pulses.**
- **What:**
  - Over the whole run (to 20:00 PST Dec 20), about 3,900 of 883,120 pulses are missing (0.44 %; 1.3 % on the first
    evening, 0.1-0.7 % a day after).
  - In 1382 chunks (9 %) a pulse comes 100 ms off the second, sometimes 200-300 ms: intervals of 0.9
    and 1.1 s, or 1.9 s.
  - In 264 chunks the pulse steps by 1.0-2.6 µs.
- **Pattern:** the misses come in its erratic stretches. In the first two days the worst hours were 17:00-20:00 PST
  on both evenings and 00:00-03:00 PST on Dec 12. Dec 13 was its best day (0.08 % missing).
- **Guess:** the 100 ms steps suggest its microcontroller makes the PPS on a 100 ms grid, not
  passing the receiver's pulse straight through.

**Frequency jumps.**
- **What:** it jumps ±5-20 ppb from minute to minute. It was locked within ±0.5 ppb 23:07-00:00Z
  Dec 10, then was erratic from about the time of the 00:00-00:08Z visit to unit 9 to the end of the run: the sd of its
  one-minute frequency was 1.0-3.1 ppb every day.
- **Time error:** against the TF it reached -11 µs at 03:43Z Dec 11 and was never pulled back.

**Steadier without GPS.**
- **What:** with its antenna unplugged (21:57 PST Dec 20) its frequency scattered 0.004 ppb from minute to
  minute, against 0.39 ppb in the hour before, and its time ran off by only 0.84 µs in 88 minutes. So its jumps come
  from how it steers to GPS, not from its oscillator.
- **Evidence:** `holdover.txt`, fig. 21. One evening.
- **Confidence:** measured; the cause inferred.

**Evidence:**
- `unit_events.txt` (643 episodes);
- the notes for 04:00:03Z, 05:38:27Z and 05:44:25Z Dec 11;
- README: a 1.4 µs phase step at 05:52 PST Dec 11.

**Confidence:** measured.

**For the analysis:**
- Not trustworthy beyond a few minutes.
- Do not use its PPS for time error.
- Jason's decision (Dec 12): leave it alone on the roof.
- End of run: photograph its screen and check its antenna and knob. At the takedown (21:10 PST Dec 20) its
  connectors were tight (Jason), so a loose antenna or output cable does not explain its jumps.
  Its screen then read `PPb 0.5` and `PWM37427` (photo: `photos/20261220_takedown_amazon_screen_web.jpg`):
  its own estimate of its frequency error, and presumably the PWM word that tunes its oscillator.

### 7 BG7TBL GPSDO green+silver (2019)

**Frequency offset and phase walk.**
- **What:**
  - It sits -7e-11 off frequency against the TF on the first night, and -8.4e-11 to -9.4e-11 in the later
    stretches. This is the documented
    pre-2020 frequency-lock bug (`ackermann2022bg7tbl`, `miles2015gpscomp`).
  - Its loop holds frequency, not phase: it walks off steadily, about 250 ns an hour on the first night and
    330 ns an hour over Dec 15-20 (40.7 µs in 123 h), and is never pulled back.
- **Evidence:** README, roof; [`PAPER_PLAN.md`](PAPER_PLAN.md) 7.3.
- **Confidence:** measured.

**Its receiver.**
- **What:**
  - It is a u-blox 7. It gives no pulse without a fix.
  - Its pulse has the u-blox sawtooth: qErr spans 20.88 ns, one 48 MHz tick.
  - The receiver's crystal runs +1.9 ppm.
  - The sawtooth period is 4 s at the median. It hangs ("hanging bridges") for up to 20,833 s (5.8 h), at 17:25Z
    Dec 13, and is over 60 s in 497 of 14,186 minutes.
- **The 10 MHz:** the bridges do not show in it. Its phase residual is 6.4 ns rms, against the
  qErr minute means' 0.7 ns, with correlation -0.01.
- **Five UBX frames failed their checksum in the whole run. The first two were in the PYNQ's SD card stalls:**
  one in the hour from 06:00Z Dec 19 and one from 12:00Z. The logged frames stop for 10.95 s after
  06:16:38.2Z and for 11.3 s after 12:21:06.2Z, the card's two worst stalls (writes done at 06:16:50.8Z
  after 1,797 s of waiting in all, and at 12:21:19.0Z after 1,469 s; `~/sdlat.log`). The serial logger
  was held up writing to the card, and bytes it did not read in time were lost. Not the receiver
  (Recorder, "the SD card").
  Two more by 06:00 PST Dec 20 (four in all): one in the hour from 04:00Z Dec 20 (20:00 PST Dec 19) and
  one from 07:00Z, the hour of overflow 26's card stall (07:45:21Z). The first was not matched to a stall.
  The fifth and last was in the hour from 15:00Z Dec 20 (07:00 PST), not matched to a stall either. (The log of stalls,
  `sdlat.log`, is on the PYNQ's card.)
- **Evidence:** [`analysis/roof_20261210/bg7_ubx.txt`](analysis/roof_20261210/bg7_ubx.txt).
- **Confidence:** measured.

**Messages and the scan.**
- Its extra NMEA and UBX messages, from 07:16Z and 07:34Z Dec 11, made no difference to its
  10 MHz (`nmea_check.txt`).
- `unit_events.txt` finds no episodes.

### 8 Spectrum Instruments TM-4

**PPS off the second at power-on.**
- **What:** for its first ~5 min its PPS was 284 ms off the UTC second. It then stepped onto the
  second: intervals of 0.716, 0.1 and 0.9 s in chunk 5, at 22:46Z Dec 10. Its frequency settled
  over the first ~14 min.
- **Evidence:** `unit_events.txt`, chunks 0-13.
- **Confidence:** measured.

**Dynamic against Static.**
- **What:** as it came, it was in Dynamic mode (`#57,0`), fixing its position every second, and
  was 2-7 times noisier from 1 s up than in Static in stretch b, and 4-9 times noisier than over Dec 15-20 (at 1 s:
  2.0e-10, against 7.2e-11 and 4.7e-11). At 10 ms the two modes are alike.
- **The change:** Auto Survey was started with `#07,3` at 06:52:57Z Dec 11. It went to Static
  (`#57,1`) by itself at 09:39Z.
- **Evidence:** README, roof sections; the notes for 06:53:35Z and 09:39:39Z.
- **Confidence:** measured.
- **For the analysis:** segment at 06:52:57Z Dec 11.
- **Storage rule:** at the end-of-week cold start, if `#57` comes up 1, send `#07,0` before
  packing, so it goes back as it came.
- **Done at the takedown (Dec 20, 23:27 PST):** power-cycled with nothing sent, it came back `#57,1`
  (Static): the Auto Survey's result is stored and survives a power-off. `#07,0` sent at 07:27:41Z
  Dec 21, acknowledged (`#50,1`), and `#57,0` (Dynamic) from 07:27:43Z: back as it came. At a fixed
  site, `#07,3` surveys it again (about 3 h).

**Extra jitter on its channel.**
- **What:** in the offset sweep (fig. 14) its pair with unit 7 reads 3.1 ps more per transition
  and 1.7-1.9 ps more per 10 ms bin than the clean pairs (in quadrature), the same at every offset.
- **Not its oscillator, probably:** at 10 ms the RFSoC put it at 2.3e-11 (about 0.2 ps over 10 ms).
- **Cause:** unknown: the channel's input stage meeting its 2 V p-p sine, or something on its
  cable. Swapping its cable with a clean unit's for an hour would tell unit from channel.
- **For the analysis:** it matters only below ~1 s.
- **Confidence:** measured; cause unknown.

**Noisier by day than at night (in Static).**
- **What:** against the ZYT-Samsung, its ADEV at 20 s is 5.5e-12 to 1.1e-11 in every 3 h window from 18:00
  to 09:00 PST, and 1.3-5.6e-11 from 09:00 to 18:00 PST: 2-8 times as much by day, on each of
  Dec 11, 12 and 13. At 100 s the difference is smaller: 0.8-1.2e-11 at night, 1.2-1.8e-11 by day.
- **It is the TM-4, not the ZYT-Samsung:** the hat puts the ZYT-Samsung at 3.6e-12 at 10 s over stretch b, and the
  TM-4 at 4.1e-11. Over the night of stretch c alone the TM-4 is 8.1e-12 at 10 s.
- **Cause:** not known. It follows the day, like the LBE cart's noise ("noisy when warm"), but
  whether through its temperature or the sky is not separated.
- **Evidence:** `analysis/roof_20261210/lbe_fll.txt` (the TM-4 rows; `lbe_fll.py`, 3 h windows by
  time of day, stretches b and c); `roof_summary_b.txt`, `roof_summary_c.txt`.
- **For the analysis:** a whole-day ADEV of the TM-4 mixes the two; compare it night with night.
- **Confidence:** measured; cause unknown.

### 9 PLL-GPSDO BG7TBL black box

**It resets itself in daylight on the roof.**
- **What:** at each reset:
  - its 10 MHz is absent for 1.07-1.11 s, with a burst of ~3.8k extra edges in that chunk from
    the squarer (see the system section);
  - at the same moment its PPS, on a separate cable, loses ~5 pulses and comes back off time;
  - its 10 MHz then wanders up to ~1 ppm for 10-30 min while it re-locks.
- **How many:** 298 in the run, by the rule below (a 10 MHz absent for more than 0.5 s, gaps within 3 min taken as
  one reset, the recorder's own stalls left out): 4, 21, 12, 10, 39, 41, 41, 27, 49, 40 and 14 on Dec 10 to 20 (PST days).
  All between 09:13 and 16:20 PST. **None at night, in ten nights.** The first days in detail, as counted then:
  29 resets by eye from 23:15Z Dec 10 (15:15 PST) to 23:23Z Dec 11 (15:23 PST).
  - The episodes run Dec 10 15:15-16:30 PST and Dec 11 09:51-15:53 PST: all in daylight.
  - **Dec 12: about 10 more,** 09:40-14:59 PST (17:40-22:59Z), in three episodes: 09:40-10:38,
    12:08-12:33 and 13:47-15:22 PST. Counted as chunks whose 10 MHz is absent for more than
    0.5 s, gaps within 3 min taken as one reset (this rule gives 22 for Dec 10-11, where the
    count above, made by eye from roofwatch, gives 29). None from 15:00 PST to the evening.
  - **Dec 13: 9 more** by the same rule, 10:14-15:05 PST (18:14-23:05Z), in three episodes:
    10:14-10:57, 12:32-12:58 and 14:31-15:35 PST. None at night: in stretch c (16:02-05:58 PST)
    it is 5.5e-12 at 1 s and 9.0e-12 at 10 s, among the quietest.
  - **Dec 14-20, every day, in three to six episodes a day** (`unit_events.txt`): Dec 14 09:13-16:39 PST, Dec 15 09:47-16:27 PST, Dec 16 09:27-16:28 PST, Dec 17 10:51-16:32
    PST (three episodes, the longest 10:51-14:20), Dec 18 09:28-16:49 PST (six, the longest 10:47-15:33),
    Dec 19 09:21-16:48 PST (three, the longest 10:20-15:53), Dec 20 09:55-16:17 PST (three, the longest
    10:59-14:22, by roofwatch), the last day of the run.
    The longest runs 5.6 h (Dec 19 10:20-15:53 PST), on one of the two warmest days. None at night. On Dec 16-18 its
    frequency against the TF swung by up to about ±1 ppm between resets (fig. 1, stretch e).
- **Cause:** heat or sun on the box (guess).
- **At night, with no resets, it is among the quietest units** (stretch e, 17:02 PST Dec 15 to 05:28 PST
  Dec 16, `roof_summary_e.txt`, `peacc_test_e.txt`): 5.8e-12 at 1 s, 8.1e-12 at 10 s and 1.5e-11 at 100 s
  alone by the hat, and 8.6 ps in PEACC's test against the ZYT-Samsung, second only to the TF (6.8 ps).
  So the resets, not its oscillator or loop, are what make it unusable by day.
- **Corrected:** this was first taken for a loose cable. Tightening and taping both ends at
  00:07Z Dec 11 did not stop it.
- **Evidence:** `unit_events.txt`; the 2026-12-12T00:30:00Z note;
  `gateware/board/roofwatch/README.md`.
- **Confidence:** measured. The daylight link rests on all eleven days of the run.

**At power-on.**
- **What:** chatter of 1900 falling to 0 short intervals a chunk over its first 7 min, while its
  frequency came down from +86 ppb.

**With no GPS (the basement baseline).**
- **What:**
  - Its frequency sweeps between -0.27 and +1.35 ppm against the ZYT-Samsung, with a period of
    27.2 min (26.2-28.3 min over 27 cycles).
  - Its channel chatters in every chunk: 1.4k-71k short intervals, 17 % extra edges at the
    median.
  - There are no 1 s gaps, so no resets.
- **Settles an open question:** the basement swings are this sweep, not the roof's resets.
- **Guess:** its controller searching with no GPS.
- **Evidence:** [`analysis/baseline_20261210/unit_events.txt`](analysis/baseline_20261210/unit_events.txt)
  and its json (`beat.9.y_ppb`).
- **Confidence:** measured.

**No sign of losing GPS at the takedown.**
- **What:** after the antennas were unplugged (21:57 PST Dec 20) it stayed within about 50 ns for 88 minutes, and did
  not start the sweep it shows with no GPS. Its minute-to-minute scatter was 0.047 ppb, against 0.012 in the hour before.
- **Guess:** its antenna was missed in the dark and stayed connected.
- **Evidence:** `holdover.txt`, fig. 21.
- **Confidence:** measured; the reason is a guess.
- **For the analysis:** its row is not a holdover result.

**For the analysis:**
- Drop each reset chunk and the 30 min after it, or use only its night-time data.
- Do not use its basement data.
- Its chunk joins are ambiguous by half a cycle, so its long-tau output is not trusted.
- Jason's decision (Dec 12): leave it as is on the roof.

### 10 HP 10811B

**Double edges.**
- **What:** its channel gives about 2.4-2.8 edges per beat, against 1.00 for the others.
  - Its odd share holds 0.50.
  - Whether this is the HP's waveform or the channel's input stage is not separated. The
    one-source calibration after the roof will tell.
- **Evidence:** `PAPER_PLAN.md` section 3; `unit_events.json` (`beat.10.e`).
- **Confidence:** measured.
- **For the analysis:** it needs its own deglitch. Its frequency from mean intervals in
  `unit_events.py` is meaningless.

**Settling.**
- **What:** it settled for its first three days after being powered on for the roof: +3.0 ppb/day over the first night
  (stretch a), +0.49 ppb/day over Dec 11-13 (b), then within ±0.1 ppb/day (c, d and e). (3.5 ppb/day in the
  basement.) After that its frequency follows the day's temperature: over 5 h, its frequency steps correlate with the
  board's temperature steps at -0.90.
- **Evidence:** README.
- **Confidence:** measured.
- **For the analysis:** `hat2.py` removes its drift when it serves as a reference. Beyond about 1000 s it and the Rb, which
  also follows the temperature, are not independent (`hat2.py`, `analysis/README.md`).

**No PPS.**

### 11 TF-GNSSDO-10

Nothing found in the scan of the whole run. It is the time-error reference. Without GPS (the takedown) it was +0.69 µs off after
88 minutes. (Roofwatch's false "TF lost lock" at
16:00Z Dec 11 was roofwatch's fault: see the system section.)

### 12 ZYT-Samsung GPSDO 2019 (UCCM-LPK)

- **Nothing found in the scan of the whole run.** It is the scan's frequency and PPS reference.
- **The best without GPS:** +18 ns after 88 minutes with its antenna unplugged, within the Rb's own error as the clock
  (`holdover.txt`).
- **Extra jitter per transition:** in the offset sweep (fig. 14) its pair with unit 7 reads
  2.6 ps more per transition than the clean pairs (in quadrature), at every offset. It averages
  down to 0.7-0.9 ps per 10 ms bin and does not show from 1 s up. It drives the board from its
  LVTTL output (1.5 V p-p into 50 ohm). Cause unknown, like the TM-4's.
- **Position:** it holds its own surveyed position (`MODE fixed`).
- **It refuses its own holdover command.** From the literature, its hidden commands can wedge it (`PAPER_PLAN.md` 7.3), so
  only the approved holdover test was sent (Dec 16 02:00Z). Both forms came back `"Undefined Header"`, though its
  `HELP` lists the command (`SETTINGS_TESTS.md`). It stayed locked.
- **Two garbled answers, false alarms (07:23:44Z Dec 18, 23:23 PST Dec 17; 05:09:36Z Dec 19, 21:09 PST Dec 18):** the logger's
  `ALAR:HARD?` came back as ` O` instead of `NONE`, and the line after it was the unit's status dump
  with a `+1.450E-9` that belongs to another query: characters lost or crossed on the serial line.
  The lines before it bunch into 4 ms (07:23:43.831-.835), as if they arrived or were read late.
  Not at a recorder chunk boundary (10505 ended 07:23:12Z). The next `ALAR:HARD?` (07:23:46.7Z) and
  every one since read `NONE`; it stayed `Locked`, TFOM 1, `PLL stabilized`, ALAR:OPER `NONE`. The
  roof watch's "ZYT HARDWARE ALARM" fired on it and cleared at 07:24:47Z. The only answer other than
  `NONE` in all its serial logs since Dec 10, until the second: at 05:09:36Z Dec 19 `ALAR:HARD?` came
  back as `NON ` (236 ms late), and the next line was again the status dump with a `-3.139E-10` that
  belongs to `SYNC:TINT?`. About 40 s from a recorder chunk boundary. The next answer (05:09:38.6Z) read
  `NONE`; the alarm cleared at 05:10:25Z. Same signature both times: the answer cut short and the next
  queries' answers run into it. The roof watch could ask twice before it alarms. **The second came
  in an SD card stall**, the one that cost recorder chunk 11800 (Recorder above): the logger was held up
  writing to the card while the answers piled up. Likely the first too (its lines bunched as if read
  late). So not the ZYT: the PYNQ's card.

### 13 FE-5680A Rb

**Extra edges.**
- **What:** its channel gives 5-10 % extra edges. The share follows temperature: about 6 % warm
  and 10.4 % cold, and 8.4 % at 17:07Z Dec 12. A narrow odd-share range means a large jitter
  per edge.
  - It sits in the south-west corner of the set-up, with the least airflow.
  - Source or channel: not separated (as for the HP).
  - Around 10 % it crosses roofwatch's "chattering" line, on the coldest hours:
    - 14:42-15:30Z Dec 12 (06:42-07:30 PST; ambient 11.4 °C);
    - 05:23-05:25Z Dec 14, hovering at the line (21:23 PST Dec 13; ambient 9.4 °C, the Rb's case probe 14.7 °C, 82,128
      edges against the locked channels' 74,626: 10.1 %). The share had crept up from 9.1 % at
      04:19Z as the night cooled.
  - Nothing to do: it is this unit's known behaviour, and the deglitch handles it.
- **Evidence:** roofwatch (`gateware/board/roofwatch/README.md`); `PAPER_PLAN.md` section 3.
- **Confidence:** measured.
- **For the analysis:** its own deglitch.

**Its fan moved at the takedown (21:15 PST Dec 20, 05:15Z Dec 21).**
- **What:** Jason moved the fan that cooled its case. The case probe rose from 20.7 °C at 05:16Z to
  35 °C by 05:35Z and levelled off. During the rise its channel crossed the chattering line (83,900
  edges in the minute to 05:22Z, 12 %); warm, it fell to about 77,550 (4 %).
  The fan was back by 06:03Z, and the case at 21-22 °C from 06:10Z.
- **For the analysis:** from 05:15Z to 06:10Z Dec 21 the Rb is not a steady reference. The holdover (05:57-07:26Z) is timed
  against it all the same, with its rate from before the fan was moved. The HP as the clock instead agrees
  within about two sigma of its own, 20 times larger, error (`holdover.txt`).
- **Evidence:** the 05:15Z note; roofwatch's alerts at 05:18:47Z and 05:22:51Z; `temps.txt`.

### LB Mini (Leo Bodnar, not on a channel since Dec 10)

- **What:**
  - A standard u-blox M8 (protocol 18) with no timing mode: CFG-TMODE2 and TMODE3 are refused,
    and TIM-SVIN is unanswered.
  - Its timepulse is set to 97.6 kHz.
  - Its dynamic model is 1, which u-blox does not document.
- **Its USB read:** the HID read (`lb_read.py`) hung once, at 04:45:39Z Dec 11, in the same
  minute as FIFO overflow 362.
- **Evidence:** [`GPSDO_UNITS.md`](GPSDO_UNITS.md), GNSS receivers; the 04:45:39Z note.
- **Confidence:** measured.

### Several units: height into time

- **What:** a receiver that navigates (solves its position every second rather than holding a
  surveyed one) solves its clock and its height together, and with all satellites above the
  horizon an error in one shows up in the other: a height reported 1 m too high goes with a
  time about 1 m / c = 3.34 ns off. On the roof, the 10 MHz of the units whose receivers
  navigate follows their reported height at close to that rate. Each unit's phase against the
  ZYT-Samsung (which holds its surveyed position, so its own clock does not move with a height) against
  its own reported height, minute means, linear trends removed from both (the counterpart of
  SimpleClock's Fig. 10, arXiv:2611.16023, which plots receiver clock bias against height):

  | Unit | Stretch a (7.2 h): r, slope over the span; within an hour | Stretch b (first 12 h): r, slope; within an hour |
  |---|---|---|
  | 1 TM4313 | -0.47, -1.8 ns/m; -0.26, -3.3 ns/m | -0.77, -4.5 ns/m (5 min lag); -0.19, -3.3 ns/m |
  | 3 LBE drone | 0.14; -0.01 (nothing) | -0.60, -11 ns/m; -0.34, -3.5 ns/m |
  | 11 TF-GNSSDO-10 | -0.41, -2.7 ns/m; -0.36, -5.3 ns/m | -0.30, -3.5 ns/m; -0.08 |
  | 8 TM-4 (Dynamic) | -0.29, -0.4 ns/m | (Static: height held) |
  | 7 BG7TBL green+silver | 0.11; -0.27, -1.4 ns/m | 0.07; 0.00 |
  | 5 LBE cart | 0.51 over the span, but not a coupling (below) | 0.71 over the span, the same |

  "Within an hour" is both series less their 61-minute running means.
  - The TM4313 is the clearest: -3.3 ns/m within an hour in both stretches, and over 12 h a
    +6 m height excursion at 16:40Z Dec 11 with its phase 25 ns early at the same time.
  - The TM-4 in its factory Dynamic mode reported heights 7 m rms (one spike of 50 m at
    03:28Z Dec 11) and its 10 MHz did not follow at minutes: its loop is slower than that.
    Its Dynamic-mode excess noise is at 1-100 s (fig. 2), not here.
  - The LBE cart's whole-span r is the morning's warming moving its phase by hundreds of ns
    while its height moves by about 1 m; within an hour r is 0.14 and -0.12.
  - The BG7TBL's loop (thousands of seconds) does not pass its height to its 10 MHz.
- **The two LBE-1421s filter position differently:** the cart unit's 1 s fixes scatter 0.33 m
  rms horizontally and its height 0.34 m sd over 12 h, the drone unit's 1.25 m and 3.1 m
  (`sky_summary.txt`). The cart's is like the LB Mini's (0.28 m, dynamic model 1). Guess: the
  units are set to different u-blox dynamic models (the drone unit's for flight).
- **Evidence:** `analysis/roof_20261210/height_phase.py`, `height_phase.txt`,
  `fig19_height_phase.png` (stretch a) and `fig19_height_phase_b.png` (the first 12 h of b);
  heights from `sky.py`'s parser.
- **Confidence:** measured; the dynamic-model cause is a guess (the LBE-1421's model can be read
  with its configuration tool).
- **For the analysis:** this is part of the GPS error that the GPSDO pairs share or do not
  share. A drone receiver navigates by necessity, so in flight its height error goes into its
  time at about 3.3 ns/m (a ZED-F9P/F9T in the next run would show this with its own clock
  bias logged). On the ground, units that can hold a surveyed position should.

## The measurement system

**Recorder FIFO overflows.**
- **What:** twenty-six of the 14,793 roof chunks lost events (844,567 in all, by the core's own drop counter, read in
  every chunk), the last at 23:45 PST Dec 19. The poll loop stopped draining for 1.8-16.8 s,
  while the hardware FIFO holds about 1.7 s of events.
  - Each such chunk runs ~1.2 s long: 589 heartbeats, against 577.

  | Chunk | Time | Events lost | Of which lost by sequence | Drain gap |
  |---|---|---|---|---|
  | 362 | 04:46Z Dec 11 (20:46 PST Dec 10) | 110 | 46 | 2.5 s |
  | 1019 | 15:49Z Dec 11 (07:49 PST) | 576 | 0 | 1.8 s |
  | 1029 | 15:59Z Dec 11 (07:59 PST) | 10,019 | 35 | 2.3 s |
  | 2160 | 11:00Z Dec 12 (03:00 PST) | 2,472 | 40 | 1.9 s |
  | 5281 | 15:30Z Dec 14 (07:30 PST) | 3,197 | 61 | 2.0 s |
  | 6672 | 14:54Z Dec 15 (06:54 PST) | 14,809 | 25 | 2.6 s |
  | 7018 | 20:43Z Dec 15 (12:43 PST) | 2,187 | 11 | 2.0 s |
  | 7563 | 05:53Z Dec 16 (21:53 PST Dec 15) | 863 | 31 | 1.8 s |
  | 8016 | 13:31Z Dec 16 (05:31 PST) | 132,197 | 37 | 9.0 s |
  | 8028 | 13:43Z Dec 16 (05:43 PST), in a WiFi drop | 28,199 | 39 | 3.3 s |
  | 8073 | 14:28Z Dec 16 (06:28 PST) | 46,088 | 8 | 4.3 s |
  | 8373 | 19:31Z Dec 16 (11:31 PST) | 10,617 | 57 | 2.4 s |
  | 9300 | 11:07Z Dec 17 (03:07 PST) | 93,820 | 60 | 6.9 s |
  | 10049 | 23:42Z Dec 17 (15:42 PST) | 6,256 | 48 | 2.2 s |
  | 10820 | 12:40Z Dec 18 (04:40 PST) | 6,043 | 27 | 2.1 s |
  | 11132 | 17:55Z Dec 18 (09:55 PST) | 16,007 | 7 | 2.7 s |
  | 11207 | 19:10Z Dec 18 (11:10 PST) | 4,609 | 1 | 2.1 s |
  | 11540 | 00:46Z Dec 19 (16:46 PST Dec 18) | 3,280 | 16 | 2.0 s |
  | 11603 | 01:50Z Dec 19 (17:50 PST Dec 18) | 27,360 | 32 | 3.3 s |
  | 11727 | 03:55Z Dec 19 (19:55 PST Dec 18) | 273,257 | 41 | 16.8 s, the longest |
  | 11800 | 05:09Z Dec 19 (21:09 PST Dec 18) | 56,046 | 46 | 4.9 s |
  | 12090 | 10:02Z Dec 19 (02:02 PST) | 76,667 | 59 | 6.0 s |
  | 12617 | 18:54Z Dec 19 (10:54 PST) | 927 | 31 | 1.9 s |
  | 12815 | 22:14Z Dec 19 (14:14 PST) | 14,574 | 46 | 2.6 s |
  | 12996 | 01:16Z Dec 20 (17:16 PST Dec 19) | 11,492 | 36 | 2.5 s |
  | 13381 | 07:45Z Dec 20 (23:45 PST Dec 19) | 2,895 | 15 | 1.95 s |

- **The basement:** chunk 535 of the baseline (16:51Z Dec 10) shows the same signature in the
  scan.
- **Cause:** 362 came in the same minute as the LB Mini's hung USB read. The others are not
  explained, and the journal shows nothing. In 7018's minute (20:42:37-20:43:38Z) it shows only
  the routine: the WiFi watchdog's check, a roofwatch poll over the tunnel (2.9 s of CPU), the
  units' status reads over serial and USB, which run all day.
  - **Not bell's 15-min sync, as far as the timing shows.** This entry said so for an hour on Dec 16
    (6 of 10 "within 2 min of a quarter hour"), but that count took in overflows 1-2 min *before* the
    quarter hour, when the sync (`gpsdo_sync.sh`, cron `*/15`) has not started. In the 2.5 min after
    one, when it runs, there are 4 of 11 (362, 2160, 5281, 8016), against about 1.8 by chance (p about
    0.1; 5 of 12 with 8373, which began 27 s after the 19:30Z sync, p about 0.04 before allowing for
    the window having been picked after the fact); 8028 came in a WiFi drop, with no sync and no poll
    able to reach the PYNQ. The sync does slow
    the recorder's chunk writes (every 15th chunk takes 30-40 s, against a median of 13 s; 46 chunks
    over 30 s, none of them overflowed), and its PYNQ side runs `rsync` with no `nice` or `ionice`.
  - **Something runs on the PYNQ in every minute,** so timing alone cannot single out a cause: the
    roofwatch's ssh sessions over the tunnel (one in 8073's window, 14:28:23-29Z, took 3.0 s of CPU; one
    in 7018's too), the units' status reads over serial and USB (`lb_read.py`, `clock`, `gnss`), and
    `dhclient` retrying on the unplugged eth0 every few seconds. In 8373's minute: the sync's chunk
    move had just ended (19:30:14-23Z, 3.7 s of CPU); two roofwatch polls ran (19:30:26-32Z and
    19:31:24-29Z, 3.0 s of CPU each).
  - **A change, to compare before and after:** from 19:35Z Dec 16 the roofwatch's poll
    (`roofwatch/remote.sh`, once a minute, ~3 s of CPU) runs at the lowest CPU and disk priority
    (`renice 19`, `ionice -c 3`) and reads the last 50 lines of `log.txt`, not all 3 MB of it. The
    recorder is untouched. Before it: 12 overflows in 5.9 days, about 2 a day. After it: 9300, 23.5 h
    later, so the poll's priority was not the cause, or not the only one. 9300's minute (11:06:03-11:07:04Z)
    held no sync (the 11:00Z one ended about 11:00:25Z), one roofwatch poll at its new priority
    (11:06:21-33Z, 3.0 s of CPU), the WiFi watchdog's check (11:06:16Z) and `dhclient`.
  - **Where: at a chunk boundary, every time** (found 2026-12-17 after 10049, from each chunk's
    `stalls`, `wall0` and `mono0`; `stalls.py` below). Each of the twenty-six stalls begins at the start of
    its chunk, 61-62 s before the chunk's end (64-69 s for the three longest), measured from the last drain
    of the chunk before. So it is the poll loop's own work between two chunks: the chunk's statistics,
    the `alive` file written to the SD card, and the fork of the writer child (`week_record.py`,
    `fifo_loop`, after "the chunk's end"). **Every boundary stalls:** 0.53-0.61 s, in every chunk
    sampled from chunk 5 (Dec 10) to 10035 (Dec 17), no drift; mid-chunk there are no stalls of 100 ms
    or more. That is a third of the FIFO's ~1.7 s at about 19,000 events a second. The overflows are the
    boundaries that took 3-30 times as long (1.8-16.8 s): 26 of about 14,790 (0.18 %). Seven came on Dec 18 PST
    alone, while the ordinary boundary stayed at 0.53-0.60 s all day: the tail, not the body, grew or bunched. Which step grows
    is not measured. The recorder never waited for its four writers (no "writers busy" in `log.txt`),
    and the chunk written across each stall took a normal time (median 14 s) in 15 of the 19, so the
    SD card was not generally busy. Each overflow chunk itself took 20-46 s to write and verify, all
    above the 90th percentile (18.6 s; median 13.1 s): probably the lost events' doing, not the cause.
  - **The lead now: the SD card** (looked at after 11727, 04:00-04:15Z Dec 19). 11727's stall was 16.8 s,
    with no swap traffic and a normal write of the chunk before (14.9 s), and the ordinary boundary still
    0.56 s: the rare stalls grow longer and more frequent, the body does not. The card (SanDisk SC16G,
    16 GB, made 04/2025) has written 52 GB since boot on Dec 10, over three times its size, because
    bell's sync deletes each chunk and serial log once copied. It writes about 6 MB a minute now (the
    chunks are 0.33 MB of it; the rest is the hourly serial logs and their bzip2, the journal at its
    1.4 GB cap, `auth.log` with a sudo and ssh session every few seconds, `lb_status.txt`, `temps.txt`),
    as about 18 small writes a second, each waiting 137 ms on average. The writes come in bursts every
    15-30 s, 100-230 writes of 4-5 kB that queue for 12-31 s in all (`~/sdlat.log` on the PYNQ, from
    04:10Z Dec 19; `roofwatch/sdlat.sh`). TRIM is supported but runs once a week (`fstrim.timer`):
    last Dec 14 01:00Z, next Dec 21 01:16Z. A card told of no free blocks for days slows down as it
    fills. **How it would stall the recorder:** at each boundary it rewrites `alive` by truncating it,
    and ext4's `auto_da_alloc` starts that file's writeback on close; if the card's queue is full, the
    close waits. Not proven: the stall's own steps are not timed. To test it: `sdlat.sh` logs each second
    in which the card's writes waited 10 s or more in all, to set beside the next overflows' stall times.
    In its first 32 minutes (04:10-04:42Z Dec 19) sixteen bursts queued 40-263 s of writes each, none of
    them inside a boundary's half-second, and all 32 boundaries took the usual 0.53-0.61 s: a burst in
    mid-chunk does the recorder no harm. The test waits for a burst that overlaps a boundary.
    **Caught at 11800 (21:09 PST Dec 18):** its boundary stall ran 05:09:30.78-35.65Z (4.9 s). In the
    second ending 05:09:37.38Z the card finished 106 writes that had waited 801 s in all, 7.6 s each,
    so queued at about 05:09:30: the worst second the logger has seen (the next worst, 263 s, was in
    mid-chunk and harmless). The chunk took 32.6 s to write (usual 12-14 s). No swap traffic (`pswpout`
    181971 throughout), `majflt` 279. And the ZYT-Samsung's serial logger, which writes to the same card,
    got its garbled `NON ` answer at 05:09:36.09Z, just as the stall ended (unit 12 below). One overflow,
    one card stall at its boundary: not yet proof, but the first direct match. Check each one after.
    The other side of the test: the card's worst stall so far, 06:16:36-50Z Dec 19 (263 writes done at
    06:16:50.75Z after 1,797 s of waiting in all, 6.8 s each), fell 24 s after one boundary and 21 s
    before the next, and both boundaries took 0.57-0.58 s. A stall costs a chunk only if it covers
    the boundary's half-second. In 3.5 h the logger saw eight seconds with 200 s or more of waiting.
    **Every writer to the card stalls with it:** the BG7TBL's serial logger lost two UBX frames in the
    card's two worst stalls, 06:16:38-49Z and 12:21:06-19Z Dec 19 (unit 7), and the ZYT-Samsung's
    logger garbled an answer in 11800's (unit 12). The recorder's boundary is only the most costly.
    **Caught again at 12090 (02:02 PST Dec 19):** its boundary stall ran 10:02:16.49-22.46Z (6.0 s).
    The card had two writes stuck for about 15 s each (done 10:02:15.07 and 10:02:16.18Z), then
    finished 96 writes at 10:02:26.46Z after 582 s of waiting in all (6.1 s each): stalled from about
    10:02:00 to 10:02:26Z, across the boundary. No swap traffic; the chunk took 36.6 s to write.
    Two of two overflows since the logger started sit inside a card stall; the worst stall that missed
    a boundary cost nothing. The chunks' own writes are slowing: 16-18 s by 02:00 PST Dec 19 against
    12-14 s the evening before.
    **And at 12617 (10:54 PST Dec 19),** the smallest yet: its boundary stall ran 18:54:15.79-17.67Z
    (1.9 s, just past the FIFO's 1.7 s; 927 events). The card had two writes stuck from about 18:54:13Z
    (done 18:54:15.7, 18.5 and 20.5Z, 2-3 s each), then finished 96 at 18:54:22.75Z after 210 s of
    waiting in all.
    **And at 12815 (14:14 PST Dec 19):** boundary stall 22:14:04.70-07.34Z (2.6 s; 14,574 events). The
    card had two writes stuck from about 22:14:04Z, done at 05.8, 06.9 and 08.0Z, 295 s of waiting in
    all; the card was busy that afternoon, a second of >=10 s waiting every 20-30 s from 22:10Z.
    **And at 12996 (17:16 PST Dec 19):** boundary stall 01:16:47.30-49.75Z Dec 20 (2.5 s; 11,492 events).
    Two writes stuck at 01:16:40.8, 41.9, 45.9 and 47.2Z, and 50 finished at 52.9Z after 176 s of waiting
    in all. A minute before, mid-chunk, the worst second logged yet (01:15:20.7Z: 154 writes, 503 s of
    waiting) cost nothing.
    **And at 13381 (23:45 PST Dec 19):** boundary stall 07:45:21.82-23.77Z Dec 20 (1.95 s; 2,895 events).
    Two writes stuck at 07:45:21.4 and 23.8Z (192 s of waiting at 23.8), then 348 done at 29.5Z.
    Six overflows of six since the logger started sit inside a card stall; four of them on Dec 19 PST. The
    card is not getting worse: seconds of >=10 s waiting run 120-170 an hour all day Dec 19, and the
    recorder's time per chunk stays at a mean of 12.7 s; three overflows in a day is chance landing.
    **Remedies, each Jason's call:** `fstrim` now (one burst of I/O, best between chunks); in the
    recorder, write `alive` in the writer child, or touch it (`os.utime`) instead of rewriting it, and
    drain the FIFO right before and after the fork; fewer small writes (the minute's sudo and ssh lines,
    the eth0 DHCP retries in the journal).
  - **Not swap:** the PYNQ has 133 MB of its swap in use (40 MB of it the recorder's), but 375 MB of
    its 494 MB is available: these are old pages, left alone. From 11:17Z Dec 17 `roofwatch/remote.sh`
    logs the recorder's disk faults (`majflt`) and the system's swap traffic each minute to
    `~/roofwatch_mem.log` on the PYNQ: across 10049 neither moved (`majflt` 267, one more than 12 h
    earlier), nor across 10820 (`majflt` 274) or 11132 and 11207 (276) or 11540 (279).
    **11603 is the exception:** between 01:48:44 and 01:52:08Z Dec 19 about 5,500 pages (22 MB) went out
    to swap, available memory dipped to 344 MB at 01:49:55Z, and the two chunks before it took 24.8 and
    27.3 s to write (the SD card busy with the swap file); its stall was 3.3 s. The recorder itself read
    nothing back (`majflt` 279). What took the memory is not known; it was free again by 01:53Z
    (385 MB). An earlier dip, to 295 MB at 21:48Z Dec 18, brought no swap traffic and no overflow.
  - **Not the outside load as such:** the sync and the roofwatch run at their own times; the stall is
    at the boundary whatever else runs. They may lengthen it; that is not separated.
  - **What would fix it, in the recorder, at the next stop (Jason's call):** time each step of the
    boundary in the log line; drain the FIFO just before and just after the fork, so it only has to
    cover the fork itself; write `alive` in the child. A deeper FIFO in the PL would also do, if the
    BRAM allows: twice the depth (3.4 s) would have saved 10 of the 13 chunks that lost events.
  - **Seven of the twenty-six came between 05:31 and 07:59 PST** (1019, 1029, 5281, 6672, 8016, 8028, 8073),
    around sunrise (about 06:45 PST); 8016, 8028 and 8073 came before it. A guess, not a finding.
  - 7563 came 2.3 min after the temperature loop's supervisor restarted it (05:50:27Z), in the minute of
    its first read. But only 1 of the loop's 19 gaps over 90 s since Dec 10 coincides with an overflow.
  - 8016 was the largest until 11727 (16.8 s): the drain stopped for 9.0 s, and the chunk before it took 45.3 s to write.
  - 6672 and 7018 are in stretch d; 7563, 8016, 8028, 8073, 8373, 9300, 10049, 10820, 11132, 11207, 11540, 11603, 11727, 11800, 12090, 12617, 12815, 12996 and 13381 in stretch e.
- **Roofwatch misses most of them:** it reads the recorder's drop count every 5 min, from the latest
  chunk only, so it alerted on 7018 and 7563 and not on 5281 or 6672. The recorder's `log.txt` has them
  all (`grep "EVENTS LOST"`); since 06:20Z Dec 16 the watch reads that too.
- **Evidence:** the recorder's `log.txt` (`drops`, `sequence gaps`, `drain gaps`), which is the
  authority. The scan (`unit_events.py`) finds the larger ones (1019, 1029, 2160, 5281), not 362.
- **Confidence:** measured.
- **For the analysis:** drop these chunks, or at least the seconds around the gap.

**Temperature-loop I2C hangs.**
- **What:** the AXI IIC controller stuck mid-transfer, and `temps_loop.py` waited forever.
  - The first came after a DS2482 1-Wire busy timeout.
  - Hangs: 20:17Z and 20:47Z Dec 11; 00:36Z and 01:20Z Dec 12. Each cost a 5-15 min gap
    before the supervisor's 300 s staleness restart.
- **The fix:** since 01:59Z Dec 12, the loop soft-resets the controller before every read. A
  watchdog exits after 10 s in one transfer or 45 s in one read, and the supervisor restarts
  it. It fired 25 times from Dec 12 to Dec 20, about 3 a day (none on Dec 17, up to 5), at any
  hour: each a gap of at most 257 s in `temps.txt`, one log line in `temps_loop.out`. 30 gaps over 90 s in the whole
  run, with the four hangs before the fix and its install. Up to Dec 16, one of them (05:48Z Dec 16) was within
  5 min of a recorder FIFO overflow (chunk 7563): no link.
- **Cause:** guess: the low-level driver misses a short NACKed transfer when the process is
  preempted (commit 9d3a706).
- **Evidence:** the `temps_loop.out` and `events.txt` lines on the PYNQ; the notes for 20:32:26Z
  Dec 11 and 01:59:21Z Dec 12.
- **For the analysis:** gaps in `temps.txt`. The recording is not affected.

**1-Wire.**
- **What:** runs of DS2482 busy timeouts, minutes long. The loop now resets the controller after
  each.
- **For the analysis:** gaps in the 1-Wire probes only.

**Roof WiFi drops.**
- **What:** the gateway stops answering about every 8 h 5 min, for ~6 min each. The
  wifi-watchdog re-joins.
- **When** (the watchdog's re-joins, 3 min into each drop, from its `~/netdrop_auto_*` snapshots
  on the PYNQ):
  - Dec 11: 06:41:33Z, 14:46:27Z, 22:52:14Z;
  - Dec 12: 06:57:00Z, 15:01:55Z, 23:06:34Z;
  - Dec 13: 07:12:18Z, with the tunnel back at 07:13:35Z; 15:17:06Z, tunnel back at 15:18:21Z; 23:22:14Z, tunnel
    back at 23:23:17Z;
  - Dec 14: 07:26:30Z, tunnel back at 07:27:40Z;
  - 8 h 04 min 16 s to 8 h 05 min 47 s apart. It went on to the end of the run: the last were at about 14:43Z and 22:48Z
    Dec 20 (06:43 and 14:48 PST), and 06:54Z Dec 21 (22:54 PST Dec 20), during the holdover.
- **What each looks like:** the gateway stops answering ARP (`172.28.64.1 INCOMPLETE`) while the
  PYNQ stays associated (Claremont-ETC, -67 dBm). The recorder carries on: chunks 3359-3361 around
  the Dec 13 drop have 0 drops and 0 sequence gaps.
- **Evidence:** the 06:42:58Z Dec 11 note; roofwatch (07:11:51Z Dec 13 alert, clear at 07:13:53Z);
  the snapshots.
- **Confidence:** measured. The cause is on the network's side (guess: a lease or session
  timer).
- **For the analysis:** none. The recording is local, and the sync catches up.
- **The basement:** the network was down 6 h (13:30-19:23Z Dec 10) with 0 drops.

**PYNQ clock at boot.**
- **What:** the PYNQ's clock ran from its saved shutdown time (21:36Z) until NTP stepped it at
  22:37:06Z Dec 10. Serial-log lines stamped 21:36:31-21:37:06Z (`serial_20261210T213701Z`,
  `*T21.log.bz2`) are really ~1 h later.
- **Evidence:** the 22:38:00Z Dec 10 note.
- **Confidence:** measured.

**The squarer with no input.**
- **What:** when a 10 MHz input disappears, the channel's squarer oscillates briefly, at
  intervals of ~66 helper cycles (~150 kHz). A 1.1 s dropout on unit 9 adds ~3.8k edges to its
  chunk, as well as a 1.1 s gap.
- **For the analysis:** a dropout cannot be found from the edge count alone. Look for short
  intervals and a long gap, as `unit_events.py` does.
- **Evidence:** unit 9's resets (`u9scan`, `unit_events.txt`).
- **Confidence:** measured.

**PPS counts per chunk.**
- **What:** a chunk holds 59-62 PPS edges per unit, depending on where its edges fall. A count
  one or two below the reference with no odd interval is the boundary, not a missing pulse.

**Roofwatch's own false alarm.**
- **What:** a "TF lost lock" at 16:00Z Dec 11 came from reading only the newest hourly log
  (fixed in 30bc11c).
