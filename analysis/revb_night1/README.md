# Rev B's first night, against rev A's floor

The night of 2026-11-23 to 24. `revb_night.py` computes the numbers and writes
`revb_night.json`; `plot_revb.py` draws the two figures. Both use the estimators
in `../floor_compare/` unchanged, so rev A and rev B are measured the same way.

![TDEV, rev A and rev B](revb_vs_reva_tdev.png)

## What ran

- **The setup.** Board #1 sat on its PYNQ-Z2, with the heater off.
- **The recording.** Every 5 minutes, `gateware/board/night_revb.sh` recorded 20 s of
  every beat transition, plus the eight thermometers. That gave 111 recordings over
  9.1 h, with no errors and no PYNQ reset. The raw data is in
  `gateware/board/night_20261124T0711Z/`, which is not in git.
- **The inputs:**
  - units 1, 2, 10 and 11: the bench's 8-way 10 MHz splitter, ports 1, 2, 5 and 6,
    each with a 50R shunt;
  - units 4 and 9: two HP 33120As locked to the same splitter, 1.47 Vpp into 50 ohm;
  - unit 13: HO, the board's own 10 MHz, on a short cable.
- **Rev B's fan-out.** The LMK1C1108 U3004 feeds units 1-8, and U3005 feeds units 9-13.
  So 2-1 and 11-10 share a buffer, as on rev A, while 10-1, 11-1 and 10-2 cross between
  the two buffers.
- **Rev A's reference.** For short tau, the 300 s recording of 2026-10-09. For long tau,
  N3b, its 14 h quiet night (`overnight_20261009T1714Z`).

## The numbers

| | rev A, same buffer 2-1 | rev A, across 10-1 | **rev B, same buffer 2-1** | **rev B, across 10-1** | **rev B, across 11-1** |
|---|---|---|---|---|---|
| rms per transition | 5.4 ps | 23.3 ps | 9.4 ps | 11.6 ps | 7.8 ps |
| TDEV at 0.1 s | 0.50 ps | 9.2 ps | 0.80 ps | 0.94 ps | 0.70 ps |
| TDEV at 1 s | 0.18 ps | 7.1 ps | 0.25 ps | 0.29 ps | 0.23 ps |
| ADEV at 1 s (50 Hz bandwidth) | 2.8e-12 | 3.5e-11 | 4.4e-12 | 5.1e-12 | 3.9e-12 |
| TDEV at 1000 s | 0.19 ps | 0.62 ps | 0.08 ps | 0.11 ps | 0.09 ps |
| TDEV at 3600 s | 0.30 ps | 0.70 ps | 0.25 ps | 0.17 ps | 0.17 ps |

The other rev B pairs fall within these ranges:
- **11-10, same buffer:** 11.4 ps per transition, and TDEV 0.29 ps at 1 s. On rev A the
  same pair gave 11.5 ps and 1.39 ps.
- **10-2, across buffers:** 11.4 ps per transition, and TDEV 0.28 ps at 1 s.

## What it says

1. **Rev B removed rev A's buffer penalty.** On rev A, pairs across helper buffers were
   12 times worse in ADEV at 1 s, and 40 times worse in TDEV. On rev B every splitter
   pair lies within 1.5 times of every other: 7.8-11.6 ps per transition, and
   0.23-0.29 ps TDEV at 1 s. That was rev B item 22, and it worked.
2. **No rev B pair reaches rev A's best.**
   - Rev A's 2-1 sat at the quantization limit: 12.34 ps divided by the square root of
     6 is 5.0 ps.
   - Rev B's pairs are 7.8-11.6 ps per transition, which puts them 1.3-1.6 times above
     rev A's 2-1 in TDEV at short tau.
   - Every rev B pair is now about as good as rev A's ordinary same-buffer pair
     (11-10: 11.5 ps).
   - Pair arithmetic makes unit 10 the noisiest channel and unit 11 the quietest.
     Where the extra noise comes from is not yet known.

   **Correction (night 2, `analysis/revb_night2/`): item 2 is wrong.** This splitter's
   10 MHz has alternate cycles early and late, which locks every transition to one
   parity of input cycle, so pairs read in steps of 2 counts (24.68 ps), not 1. Each
   pair's rms per transition is then set by where its offset falls on that grid, not
   by the channels:
   - 10-1 at -56 ps and 11-10 at +32 ps sat mid-grid (11.4-11.6 ps);
   - 11-1 at -24 ps sat on a grid point (7.8 ps).

   Nothing is wrong with unit 10. Rev A's 2-1 was a co-phased pair (-1.4 ps) and lies
   on the same curve as rev B's co-phased 10-1 on night 2, so the "1.3-1.6 times"
   compares unlike pairs. Like for like, rev B equals or beats rev A.
3. **Long tau.** Over 300-3600 s, rev B's pairs hold 0.07-0.25 ps TDEV. That is at or
   below rev A's same-buffer pair on its quiet night, and 3-6 times below rev A's
   across-buffer pairs.
4. **The night had one temperature event.**
   - Around 05:10 PST the room cooled, and the board's mean fell 1.4 K, from 24.1 to
     22.7 C.
   - The pairs moved 1.5-3.5 ps with it, which is 1-2.5 ps/K. They were flat to about
     +/-1 ps over the six hours before.
   - This does not separate the board from the splitter and its cables, which cooled
     too. Rev A measured its coefficients with its own heater: under 0.5 ps/K within a
     buffer group, and 4-4.5 ps/K between groups. A heater step on rev B, which warms
     only the board, would give the comparable number.
5. **The 33120A pairs are the generators, not the board.** Against the splitter they
   wandered about 280 ps over the night, at -130 to -160 ps/K. They are good for
   controlling amplitude and phase, not as references for the floor.
6. **The TCXO moved 0.32 ppm over the night**, against the splitter. That is inside its
   +/-2.5 ppm specification. It is common to every channel, through the helper, so it
   doesn't affect any pair.

## Caveats

- **Rev B's short tau stops at 4 s**, because each recording is 20 s long. The 4-300 s
  stretch needs one long continuous recording, like rev A's 300 s one.
- **Long-tau ADEV doesn't compare.** Rev A's long-tau ADEV in `../floor_compare` had
  the white-PM term added back, so it follows 2.8e-12 divided by tau. Compare TDEV
  there instead.
- **One night each.** These are different nights in a room without temperature
  control.

![The night: four splitter pairs and the board's temperature](revb_night_series.png)
