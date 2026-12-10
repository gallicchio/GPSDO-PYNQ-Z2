# Rev B tests on the long run's bench (2026-11-25)

These tests need no hands. They use the two locked 33120As, which sit on units 4 and 9 (the
bottom one on unit 7 from 2026-11-28), and
read them against the splitter's units 1, 2, 10 and 11, which nothing moves. Each run borrows
the board from the long run through `night3/pause`, makes one recording while it changes the
generator at logged moments, and puts the generator back as found. That is
`gateware/board/hpcheck.py`, and each run is saved in `gateware/board/hpcheck_<kind>_<UTC>/`.

```
python3 ../../gateware/board/hpcheck.py amp 4          # AM-to-PM, unit 4's generator
python3 ../../gateware/board/hpcheck.py offset 9 5 60  # crosstalk, unit 9's generator at +5 Hz
python3 plot_amp.py                                    # -> am2pm.png
```

## AM-to-PM (item 18): `am2pm.png`

The amplitude was stepped with `VOLTage` alone, 6 s per level. Every level alternated with
the starting 1.47 Vpp (into 50 ohm), in two passes, forward and reversed. Each level's delay
is measured against the mean of the 0 dB dwells either side of it.

| | unit 4 (top 33120A, 50R) | unit 9 (bottom 33120A, 50R) | unit 7 (bottom 33120A again, 50R, 2026-11-29) |
|---|---|---|---|
| slope within -1 to +0.4 dB | **-134 ps/dB** | **-81 ps/dB** | **-87 ps/dB** |
| residual about the line, two passes | 0.8 ps | 0.9 ps | 0.8 ps |
| as rev A's K / A_peak | K = 0.86 ns·V | K = 0.52 ns·V (fits K/A to 0.7 ps) | K = 0.54 ns·V (fits K/A to 0.7 ps) |
| rms per transition, -3 to +0.4 dB | 35-37 ps, flat | 11-12 ps, flat | 11-12 ps, flat |

- **The slope follows the generator, not the channel (2026-12-01).** After the recabling the
  top 33120A is on unit 6, read against the splitter on 3, 5, 7, 9. `hpcheck.py amp 6`
  (`hpcheck_amp6_20261201T204730Z`) read **-131.9 ps/dB**, K = 0.82 ns·V, with a 0.8 ps
  residual and 34.6 ps per transition. On unit 4 the same generator read -132.5 and -134.
  - So each generator reads alike on two channels: the top one 132-134 ps/dB (units 4, 6),
    the bottom one 81-87 (units 9, 7).
  - The two generators, same model, differ by 1.6x. So at least ~50 ps/dB of the larger
    slope is set by the source, not by rev B's channels.
  - That share is either the 33120As' own output phase against amplitude, or the board
    responding to something about each source's waveform (its harmonics, say). These tests
    cannot tell those apart; round 43's scope correction can.
  - For the GPSDO run: the channels match each other to ~8 %, so a correction measured on
    one channel carries over. The source's own level stability matters as much as the
    board's.
- **The same generator on another channel reads the same.** The bottom 33120A's cable moved
  from unit 9 to unit 7 (REVC C6), and `hpcheck.py amp 7` (`hpcheck_amp7_20261129T204827Z`)
  read -87.3 ps/dB, against -81 on unit 9.
  - Two channels agree to 8 % with the same source. So the 1.6x between units 4 and 9
    follows the generator, unless channel 4 alone is different.
  - Swapping the two generators' cables (hands, a minute) would say which. If the slope
    follows the generator, most of the AM-to-PM is the 33120As' own, and the board's share
    is smaller than these numbers.

- **Day to day it holds.** Unit 4 was repeated 28.6 h later (2026-11-26 20:49Z,
  `hpcheck_amp4_20261126T204901Z`). It read -132.5 ps/dB (against -134), K = 0.82 ns·V
  (against 0.86), with a residual of 1.0 ps and the same 35-36 ps per transition.
  - So the board's AM-to-PM is a stable coefficient, and could be calibrated out per
    channel if a source's level were logged.
  - Unit 9 could not be repeated: its connection is down (REVC C6).
- **Rev A at the same level** (round 43, with the generator's own delay taken out by the
  scope) had K = 1.0-1.16 ns·V, which is ~170 ps/dB at 1.47 Vpp. Rev A's O4 put this same
  top 33120A on unit 4, terminated, at this level, and read 176 ps/dB.
- **So the replica bias (item 18) gained at most 1.3-2x, not the ~10x it aimed for.** That
  is "at most" because these numbers still include the 33120As' own output phase against
  amplitude, which nothing here can separate from the board's.
  - Rev A's O12 saw that share move by tens of ps between levels.
  - Both units still follow the threshold-offset law (delay ∝ 1/A, unit 9 to 0.7 ps). That
    law is the board's signature, not the generator's. Read as a threshold offset, it
    comes to 31 mV (unit 9) and 54 mV (unit 4) at the gate.
- **The test that settles it** takes 1 minute of hands: tee unit 9's generator into scope
  CH4 and repeat with the scope correction (round 43's method).
- **The 33120A has a second range boundary,** between 1.31 and 1.24 Vpp into 50 ohm (-1 and
  -1.5 dB here). The top unit's phase jumped -250 ps there, the same in both passes, with
  -103 ps/dB on the far side. The boundary at 1.56-1.65 Vpp was already known (lab-instrument-control
  `hp/hp.md`). Steps must stay between the two.
- **The jitter does not depend on amplitude.** Over -3 to +0.4 dB, a 1.5x change in slew,
  each unit's rms per transition stays flat. So the board's input noise is not what sets it
  at these levels. Unit 4's 36 ps is its generator's: the top 33120A is three times noisier
  than the bottom one.
- **What it means for the GPSDO run:** a source whose level drifts 0.1 dB moves its reading
  by 8-13 ps. A GPSDO's amplitude changes slowly, with its temperature, by hundredths of a
  dB, so that is a few ps at a day, ~1e-16. That is far below any GPSDO, but it is the
  largest board-side error found so far.

## Crosstalk (item 13)

Each generator was offset to 10 MHz + 0.5 Hz and then + 5 Hz for 60 s. A neighbour at a
different frequency would put a tone at that offset on any channel it couples into. The fit
looks for it in each splitter unit against the mean of the other three, while the offset is
on, and in the 20 s after it as a control.

| aggressor, offset | the largest tone in units 1, 2, 10, 11 | in the control window |
|---|---|---|
| unit 4, +0.5 Hz | 0.15 ps peak (unit 2) | up to 0.12 |
| unit 4, +5 Hz | 0.17 ps peak (unit 2) | up to 0.14 |
| unit 9, +0.5 Hz | 0.08 ps peak | up to 0.20 |
| unit 9, +5 Hz | 0.10 ps peak | up to 0.10 |

- **No crosstalk above ~0.2 ps peak.** The tones are no bigger than the control windows'.
  Rev A's T2 could only say < 0.4 ps, because its floor was the SDG.
- With GPSDOs that differ in frequency, a 0.2 ps beat between channels is invisible: it is
  1/50 of one transition's noise.
- `FREQuency` restarts a 33120A's synthesiser, so each generator's phase against the
  splitter came back at random after these runs. 4-1 and 9-1 jump there in the long run's
  record. They are not floor pairs.

## The parity lock: the source, and the helper as a variable

Why the splitter units step an odd number of helper cycles per beat (`REVC_NOTES.md` C3),
tested three ways. `parity_check.py` covers both nights' recordings; `helper_sweep.py` and
`helper_set.py` (in `gateware/board/`) cover the helper sweep; `ddmtd_sim.py` is a sample-level
model of the DDMTD.

1. **Not a coincidence of rates.**
   - Through each night, unit 1's beat period P moved through 19 integers (8103.4-8122.8
     helper cycles). frac(P) covered 0 to 1, with floor(P) both even and odd.
   - A clean, quiet source's odd share follows the vernier: about frac(P) or 1 - frac(P),
     so it would have swept from 0 to 1. Units 1, 2, 10 and 11 stayed at 0.9998-1.0000.
2. **Not the gateware or the helper.** Every unit has the same counter, logic and helper:
   - unit 9 (a 33120A, the same P) reads 0.41-0.60;
   - HO reads 0.28-0.29, at its own fixed P of 8102.10.
   A helper whose alternate cycles differed would lock the helper's parity instead: every
   unit would read 0.00.
3. **Not each channel: the signal.**
   - In every pair of splitter units, the two transitions differ by an even number of helper
     cycles 99.8-100 % of the time, in both nights, through resets and power cycles.
   - So all four channels lock to the same physical cycles of the source. A channel-local
     cause (a threshold, an oscillating squarer, crosstalk) would pick its parity
     independently, and half the pairs would read odd.
   - 4-1, 9-1 and 13-1 read 0.49-0.51.
4. **The helper sweep** (2026-11-25 17:26Z, 60 s each, then bringup.py's standard image):

| beat (Hz) | q (ps) | odd share, units 1 2 10 11 | unit 9 (33120A) | HO | pairs' 1 s means, sd (ps) |
|---|---|---|---|---|---|
| 630 | 6.3 | 1.000 (all four) | 0.51 | 0.43 | 0.18-0.26 |
| 1234.4 (standard) | 12.3 | 1.000 | 0.47 | 0.29 | 0.15-0.27 |
| 1890 | 18.9 | 0.990-0.992 | 0.69 | 0.16 | 0.17-0.34 |
| 2490 | 24.9 | 0.899-0.908 | 0.74 | 0.85 | 0.15-0.25 |
| 3690 | 36.9 | 0.886-0.889 | 0.85 | 0.91 | 0.21-0.36 |

   - **The lock gives way where the model says it should.** In `ddmtd_sim.py` a single
     jitter, about 2.5-3 ps per edge, reproduces HO's share at all five beats; HO has no
     alternation. The splitter's shares at 1890-3690 Hz fit **alternate edges 24-32 ps
     apart**, with 4-8 ps of jitter, and the same fit gives 1.000 at 630 and 1234 Hz.
   - In a signal, that is a component at 5 MHz (or 15, 25 MHz...) of at least about -61 dBc,
     coherent with the carrier. A spectrum analyser on a spare port of the BG7TBL box would
     show it directly.
   - **Every pair's mean phase is the same at all five beats to +-0.15 ps** (2-1 196.0-196.2,
     11-2 -269.9 to -270.2). The scale, and the means' freedom from bias on the 2-count grid,
     hold across a 6x range of step size.
   - **The 1 s floor hardly depends on the beat.** Rms per transition grows with the step,
     4-7 ps at 630 Hz against 9-26 ps at 3690 Hz, but the scatter of 1 s means stays at
     0.15-0.36 ps. The vernier averages the steps away faster than white noise would.
     Near 1 s something else sets the floor.
