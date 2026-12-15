# The first night of real GPSDOs on the board (2026-12-09/10, basement)

All 13 channels carry a real 10 MHz, cabled as in `gateware/driver/cabling.py` and
`DroneSDR/GPSDO-comparison/GPSDO-PCB-Test-Setup.md`. There is no GPS in the basement, so
every unit is **free-running or in holdover**. These numbers are holdover numbers, not
locked ones. The drone question (phase wander from 1 min to 1 h with GPS lock) needs the
outdoor run, and these scripts are ready for it.

```
python3 night.py         # -> night.json, and a summary (night_summary.txt); ~2 min
python3 plot_night.py    # -> freq_wander.png, stability.png, psd.png
```

`night.py` reads `gateware/board/gpsdo_units_20261209/`. `gpsdo_sync.sh` moves the
recordings there every 20 min, so re-running both scripts brings the figures up to date.

- `freq_wander.png`: each unit's frequency against the Rb over the night. Each panel is
  about the unit's own mean, with the mean, span and drift in its title. The Rb gets a
  panel against the TM-4 and the TF, the HP oven test gets a full-scale panel, and the
  temperatures are at the bottom.
- `stability.png`: ADEV and TDEV of each unit alone, from the three-cornered hat, with
  the board's floor per channel.
- `psd.png`: S_y(f), the PSD of each unit's frequency wander, alone, with the power-law
  slopes.

## How it is measured

- **Every number starts as a pair.** It is unit u minus unit r, as input time, so the
  helper's wander cancels. Each unit is paired with four references: 13 (Rb), 8 (TM-4),
  11 (TF) and 12 (ZYT-Samsung).
- **The hat splits a pair's variance between its two units:**
  `var_u = (var_ub + var_uc - var_bc)/2`.
  - The references are the TM-4 and the TF up to hours.
  - For the 5-minute points they are the Rb and the ZYT-Samsung, because the TM-4 and the TF
    drift.
  - Where a unit is quieter than its references, the hat cannot see it, and the curve
    has a gap.
- **There are three data sets, kept apart because their bandwidths differ:**
  - The 20 s recordings of all 13 units (every 5 min). Their 10 ms bins give OADEV/TDEV
    to 5 s and the PSD from 0.05 to 50 Hz, averaged over the night.
  - The same recordings as one point every 5 min: the 20 s mean frequency and the phase
    at mid-recording. The phase is known only modulo 100 ns (one 10 MHz cycle), so it is
    followed point to point by the frequencies. The unwrap holds for units 6, 7, 8, 11
    and 12. It does not hold for 1-5, 9 and 10, whose frequency moves too much in 5 min
    (open dots). For 2-5, the extra error is at most ~1e-10 at 300 s, under their own
    1e-9.
  - The unbroken record of 8, 10, 11 and 13 (23:47-02:47Z), joined across its 60 s
    chunks.
  - Also: the hourly 300 s recordings of 2-5, taken alone. A hat among those four fills
    5-100 s for them.

### Two traps, fixed here, that the splitter runs could not show

All the splitter pairs were at one frequency, so neither of these mattered before.

1. **Pairs must be timed by the core's transition timestamps, not by the host's poll.**
   With 13 units a poll takes ~0.8 ms, and a pair 0.7 ppm apart moves 0.6 ns in that
   time.
2. **Inside a 10 ms bin, each mean must be kept with its own centroid.** A bin holds 12
   or 13 transitions, so its centroid wanders by up to 0.4 ms from the bin's centre.

Before either fix, the off-frequency pairs looked 4-30x noisier than they are. Both
fixes are in `night.py`'s `pair()` and `bins()`. `analysis/revb_longrun/continuous.py`
and `xcheck.pair_series` still time by host; for those single-frequency runs that is
harmless.

## First look (00:43-02:10Z, 1.4 h; 16:43-18:10 PST)

- **Free-running offsets against the Rb:**

  | Unit | Offset (ppb) |
  |---|---|
  | 2 BG7TBL tape | +717 |
  | 4 BG7TBL no tape | +540 |
  | 3 LBE drone | -492 |
  | 5 LBE cart | +265 |
  | 9 black box | +670 (swinging ±1000) |
  | 12 ZYT-Samsung | -194 |
  | 6 Amazon | +79 |
  | 10 HP | -1.0 |
  | 1, 7, 8, 11 | -9 to +4 |

- **Drone candidates, short term.** All four sit on the board's floor to 0.1 s. From
  0.2 to 1 s the BG7TBL PLL-GPSDO boards are the better pair (ADEV ~1.7e-11, against
  ~3.7e-11 for the LBE-1421s). With no GPS, the BG7TBL boards then wander most: 27 and
  103 ppb over 1.4 h, drifting +18 and +68 ppb/h, with TDEV ~10 ns at 50 s. The LBEs
  wander 16-17 ppb and drift about -10 ppb/h. The PLL-based units' excess is all below
  1 Hz; above it every pair is at the instrument floor.
- **The lab units drift smoothly**, at -0.6 (TM-4), +0.35 (TF), -0.14 (ZYT-Samsung), -0.27
  (TM4313) and +1.4 (green+silver) ppb/h. Their ADEV at 300 s and above is the drift.
- **The Rb.** Its hat ADEV has the FE-5680A's bump of ~6e-11 at 30-60 s. Over the
  1.4 h it is the steadiest unit: it moves against the TM-4 and the TF in opposite
  directions.
  - There was one event: +1.3 ppb for one minute, 00:13:47-00:14:47Z. It shows in both
    pairs, so it is the Rb. That is during the bench work (the top coming off, the probe
    going on).
- **The HP 10811B oven test** (24 V off 00:03Z, SMB reseated 00:23Z, on 00:41Z):
  - Before the test it was at -1.8 ppb against the Rb.
  - It fell to about -8 ppm by 00:41Z.
  - It was back to -1.56 ppb by 00:49Z, eight minutes after the re-plug.
  - Since then it has climbed (retrace): -0.57 ppb at 02:10Z, +0.76 ppb/h.
  - Its channel still chatters. The unbroken record repaired 1-10 % of the HP pairs'
    10 ms bins as spikes, so its short-tau curves are the channel, not the oscillator.
- **The black PLL-GPSDO box (9)** swings by ±1 ppm between 5-minute points with no GPS,
  and its channel chatters (1.8 rising edges per transition). Unusable in holdover.
- **A faint leak of unit 9 into 13.** It is a 2 ps line at 8.25 Hz, unit 9's offset
  from 13, in every pair with 13.
