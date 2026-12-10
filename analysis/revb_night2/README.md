# Rev B, night 2 (from 2026-11-24 13:40 PST)

`gateware/board/night2_revb.sh`, run as `gpsdo-night2.service` on the PYNQ. It was planned for
22 h; at +18.4 h (2026-11-25 16:06Z) it was stopped between recordings and the open-ended run
(`night3_revb.sh`, same schedule, heater off) took over: see `../revb_longrun/`.

- **every 5 minutes:** 20 s of every transition on eight units;
- **hourly:** 300 s on units 1, 2, 10 and 11 instead;
- **heater:** fully on (5.7 W) from +6 to +8 h and from +10 to +12 h.

The bench:
- **The 8-way splitter.** Units 1, 2, 10 and 11 are on ports 1, 2, 6 and 5, which share one
  polarity (10 and 11 swapped from night 1). Unit 6 is on port 8, in the inverted half.
- **The 33120As:** units 4 and 9, locked to splitter ports 3 and 4.
- **HO:** unit 13.

```
python3 night2.py        # -> night2.json and a printed summary (about 2 min, 16 processes)
python3 plot_night2.py   # -> noise_vs_offset, stability, night2_series, parity,
                         #    heater_steps, long_tau (.png)
```

The data is in `gateware/board/night2_20261124T2140Z/`, copied from the PYNQ (not in git).
First analysed at +8.9 h with one heater step done; this is the whole night, 219 recordings
over 18.4 h, both steps.

## Findings

1. **The splitter's 10 MHz has alternate cycles early and late, and that, not the board,
   sets every pair's per-edge noise.** (`noise_vs_offset.png`, `parity.png`)
   - Units on splitter ports 1, 2, 5 and 6 step an odd number of helper cycles from one
     beat to the next 99.5-100 % of the time. That holds in all 217 recordings of both
     nights, heater on or off.
   - The 33120As step odd 41-60 % of the time, and HO (the board's TCXO) 28 %.
   - So every transition locks to one parity of input cycle, and pairs read phase in steps
     of 2 counts (24.68 ps). `parity.png` shows it directly: 10 - 1's transitions fall on
     two values exactly 24.7 ps apart, in equal numbers, when its offset sits half a step
     off the grid, and on one value when it sits on a grid point.
   - Two inputs within a count of each other (10-1) follow sqrt(d(24.68-d)) exactly: 4.1 ps
     on a grid point, and 12.3 ps at half a step (with the heater on).
   - Pairs 2-22 counts apart add their own noise, and sit at 7.7-9.5 ps near a grid point.
   - Night 1's "unit 10 is the noisiest channel" was just where its pairs' offsets fell,
     and so was night 2's first-hour "fix". Rev A's best pair was co-phased (-1.4 ps), and
     it lies on the same curve.
2. **The floor, heater off** (`stability.png`, fifteen 300 s recordings):
   - **Six same-polarity pairs:** ADEV 2.6-4.7e-12 at 1 s, 2.6-4.7e-13 at 10 s and
     0.5-0.95e-13 at 50 s, all white PM (10 ms bins). The lowest is the co-phased 10-1.
   - **Rev A:** its co-phased pair gave 2.8e-12 at 1 s, and its others 1.1-3.5e-11.
   - **Against the oscillators:** the floor crosses the HP 10811B's ~1e-12 at 3-5 s, and
     stays below the FE-5680A everywhere.
   - **TDEV from 5-minute means** (6 h before the heater): 0.05-0.34 ps over
     300 s-1.5 h, below rev A's N3b night.
3. **Two heater steps: +8.4 and +8.6 K on the board for 2 h each, reversible to ~1 ps, and
   repeatable.** (`heater_steps.png`, `night2_series.png`)
   - Same-buffer pairs (2-1, 11-10): 0.0 to -0.85 ps/K. Across buffers: -0.7 to -2.1 ps/K.
   - Up and down agree, and step 2 repeats step 1 to ~0.3 ps/K, except 11-10 on the way up
     (-0.03 against -0.67): it dipped 5 ps in the first half hour and came back, a gradient
     while the board warmed.
   - Rev A had < 0.5 ps/K within a buffer group, and 3.4-4.5 ps/K between groups.
   - Each pair's rms per transition rises with the heater on (9 to 11-12 ps; 10-1 from 4 to
     12 ps). That is finding 1 again: the heat moves each pair's offset by 5-18 ps, along
     the 24.7 ps grid.
   - The 33120A pairs moved 40-80 ps over each step, in the same direction on and off: the
     generators' own wander, not the board.
4. **Unit 6 (splitter port 8) loses its source when the board is warm.** It flickered from
   19:06 PST, was dead from 19:57 through both steps, came back at 02:01 as the board cooled,
   and has flickered since. With the board's mean above 25 C it was dead in 96 % of 48
   recordings; below, full in about half. Something that heat opens, on the board or at the
   cable's end: see `REVC_NOTES.md` C7.
5. **The bench was steady.** The PYNQ drew 0.321 A. The heater drew 0.476 A at 12.0 V when
   on, and 0.8 mA when off. +3V3_A read 3.282 V either way.
6. **Long tau** (`long_tau.png`). TDEV of the six pairs from the 20 s means every 5 min:
   - before the heater (5.9 h): 0.05-0.34 ps over 300 s-1.5 h;
   - the quiet tail after it (4.8 h): 0.08-0.5 ps;
   - the whole 18.3 h less each pair's fitted ps/K: 0.10-0.21 ps at 300 s, rising to
     0.3-1.3 ps at 1.6-4.7 h. That rise is the pairs' slow wander of +-5 ps over the night
     (`night2_series.png`), which the board's mean temperature does not explain: the
     splitter and its cables, in the room, or gradients on the board.
   - The oscillators the board is for wander 2-4 decades more: a 10811B at a 1e-12 floor
     has TDEV 170 ps at 300 s, and an FE-5680A 140 ps.
