# What the undisciplined baseline shows (2026-12-10, 13.7 h unbroken)

The data: the main session `cont_20261210T075014Z`, 07:50-21:34Z (23:50-13:34 PST), 816
one-minute chunks, continuous, every one verified. It ended when the set-up went to the roof. No GPSDO could lock (a basement, no
signal). Every number is a unit **alone**, from the three-cornered hat with the quietest
pair of references at each tau (`baseline.json`, figures 1-5, `baseline_summary.txt`).
Frequencies are against the FE-5680A Rb, whose own absolute offset is unknown.

## The numbers

| Unit | ADEV 1 s | 10 s | 100 s | TDEV 10 s | 100 s | 1000 s | drift vs Rb /day |
|---|---|---|---|---|---|---|---|
| 8 TM-4 | 2.1e-12 | **5.9e-13** | 1.3e-12 | **2.7 ps** | 72 ps | 6.2 ns | -1.4e-9 |
| 12 ZYT-Samsung (UCCM) | 1.3e-12 | 8.7e-13 | **5.2e-13** | 4.3 ps | -- | 4.0 ns | -0.4e-9 |
| 13 FE-5680A Rb | 5.8e-12 | 1.6e-12 | 1.0e-12 | 6.6 ps | **53 ps** | **3.8 ns** | (reference) |
| 11 TF-GNSSDO-10 | 1.8e-12 | 2.5e-12 | 4.4e-12 | 13 ps | 213 ps | 7.2 ns | +1.0e-9 |
| 1 TM4313 | 3.3e-12 | 3.3e-12 | 3.9e-12 | 16 ps | 189 ps | 4.8 ns | -0.8e-9 |
| 10 HP 10811B (retracing) | 1.1e-11 | 3.6e-12 | 6.2e-12 | 17 ps | 317 ps | 19 ns | +3.5e-9 |
| 7 BG7TBL green+silver | 4.3e-12 | 4.7e-12 | 7.8e-12 | 23 ps | 426 ps | 37 ns | +7.2e-9 |
| 6 Amazon knob | 1.0e-11 | 1.8e-11 | 7.7e-12 | 82 ps | 339 ps | 5.7 ns | +0.6e-9 |
| 2 PLL-GPSDO tape | 1.3e-11 | 8.9e-11 | 5.9e-10 | 0.49 ns | 33 ns | 1.8 us | |
| 3 LBE-1421 drone | 3.7e-11 | 8.3e-11 | 5.8e-10 | 0.47 ns | 31 ns | 0.9 us | |
| 4 PLL-GPSDO no tape | 2.3e-11 | 1.8e-10 | 1.2e-09 | 1.0 ns | 65 ns | 3.1 us | |
| 5 LBE-1421 cart | 3.8e-11 | 8.5e-11 | 5.6e-10 | 0.47 ns | 31 ns | 1.0 us | |

Unit 9 is left out: its chunk joins are ambiguous, and its frequency swings 1.6 ppm
periodically: that is what it does without GPS ([`GPSDO_QUIRKS.md`](../../GPSDO_QUIRKS.md), unit 9). The ZYT-Samsung's hat has no estimate at 100 s; its pairs there are
quieter than the hat can separate.

## Conclusions

1. **Without GPS, the four drone candidates are 100 to 1000 times worse than the lab units
   beyond a few seconds.**
   - Their TDEV is ~0.5 ns at 10 s and ~30-60 ns at 100 s. At 1.5 GHz, 1 ns is 540° of phase.
   - Free-running, none of them holds phase for more than a few seconds. On the drone they
     are only as good as their GPS discipline, which the roof run measured ([`analysis/README.md`](../README.md)).
   - They sit 0.26-0.74 ppm off frequency, so in holdover they are not good oscillators
     either.
2. **The drone candidates follow temperature at tens of ppb per °C.**
   - Fitting each one's frequency against time and the nearest probe gives:
     - LBE-1421s: about +20-24 ppb/°C;
     - PLL-GPSDO boards: about -25 and -52 ppb/°C (unit 4 the worse).
   - The temperature term halves their residual wander, or better.
   - The clearest case: Jason was at the bench, with a laptop on the PYNQ's serial console,
     from about 19:10 to 19:45Z.
     - The room probe warmed 0.4 °C and the Vectron cans 1.2 °C.
     - Units 2 and 4 fell 44 and 72 ppb, and the LBE-1421s rose ~10-15 ppb.
     - No lab unit moved by more than 0.2 ppb/°C. (That is the fit's limit over a 1-2 °C
       swing.)
     - The cans stayed about 1 °C warmer after the visit, and units 2 and 4 stayed 30-60 ppb
       low until the run ended two hours later (figure 1).
   - A drone's temperature changes far more than that in flight. The discipline loop has to
     absorb it, and its time constant decides how much phase the drone loses. The roof run shows it
     GPS-locked ([`analysis/README.md`](../README.md)); a temperature chamber is still to do.
3. **The best free-running references here are the TM-4 and the ZYT-Samsung for 1-30 s, and the Rb from
   30 s to about 300 s.**
   - TM-4 and ZYT-Samsung: ADEV 6-9e-13 at 10 s, TDEV ~3-4 ps.
   - The Rb's flicker floor is ~9e-13 at 100 s.
   - Beyond ~300 s every lab unit rises as tau¹: drift, not noise.
     - The drifts are 0.4-1.4 ppb/day for the TM-4, ZYT-Samsung, TM4313 and TF.
     - The HP is 3.5 ppb/day, still retracing after its oven was off.
     - Unit 7 is 7.2 ppb/day.
   - (The overlapping ADEV here removes no drift. A Hadamard deviation would show the noise
     under the drift at 1000 s and beyond. The roof analysis computes it; this one does not.)
4. **Holdover sets how long a GPS outage a unit can ride through.**
   - Over 13.7 h, with the offset and a linear drift removed, even the best lab units' time error
     wanders by ±130 ns (ZYT-Samsung, rms 48 ns) to ±600 ns (TF, rms 220 ns) (figure 5). Most of it is the
     curve of their settling (figure 1), which a quadratic would take out; in holdover it is
     real error all the same.
   - The drone candidates wander by ±50-250 µs (rms 19-81 µs).
   - Holdover on the roof, with the antennas pulled for 88 minutes, gave real numbers: +18 ns for the ZYT-Samsung, +49 ns for
     the TM-4, +0.69 µs for the TF, and tens of µs to 1 ms for both LBE-1421s and the taped PLL-GPSDO board
     ([`analysis/README.md`](../README.md)).
5. **Below about 1 s the board limits the lab units. From 1 s up the units limit themselves.**
   - Their 10 ms ADEV (2.5-4.5e-10) sits on the board's one-channel floor (~3e-10, grey).
   - The drone candidates rise above the floor from ~50 ms.
   - The grey line was measured with 10 ms bins. Right of the dotted line, the curves come from
     100 ms means, which pass less white phase noise, so there the grey line overstates the
     floor. That is why the TM-4 and the ZYT-Samsung can sit under it at 1 s.
   - The calibration after the roof (one source into all 13 channels) will measure the floor
     the same way as the units.
6. **The system ran unattended.**
   - The board's network was down for 6 h (13:30-19:23Z), and the recorder did not notice:
     0 drops, 0 sequence gaps.
   - The chunks came across after the fix, and `verify_run.py` finds chunks 0-815
     continuous with 0 failures.

## Caveats

- **All references are free-running.** "Against the Rb" means against an Rb whose own drift is
  in every number. The hat separates noise, not drift.
- **Thermal correlations come from a 1-2 °C range** and ignore thermal lag. The coefficients are
  indicative.
- **The basement is a gentle environment:** ±0.5 °C overnight, apart from the visit. The roof
  was not: the board's own mean ran from 8 to 34 °C.
