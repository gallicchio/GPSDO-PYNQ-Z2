# What the undisciplined baseline shows (2026-12-10, 12 h unbroken)

The data: the main session `cont_20261210T075014Z`, 07:50-19:50Z (23:50-11:50 PST), 714
one-minute chunks, continuous, every one verified. No GPSDO could lock (a basement, no
signal). Every number is a unit **alone**, from the three-cornered hat with the quietest
pair of references at each tau (`baseline.json`, figures 1-5, `baseline_summary.txt`).
Frequencies are against the FE-5680A Rb, whose own absolute offset is unknown.

## The numbers

| Unit | ADEV 1 s | 10 s | 100 s | TDEV 10 s | 100 s | 1000 s | drift vs Rb /day |
|---|---|---|---|---|---|---|---|
| 8 TM-4 | 2.2e-12 | **5.9e-13** | 1.3e-12 | **2.7 ps** | 74 ps | 6.4 ns | -1.5e-9 |
| 12 ZYT (Samsung UCCM) | 1.2e-12 | 8.7e-13 | **5.0e-13** | 4.3 ps | -- | 4.3 ns | -0.4e-9 |
| 13 FE-5680A Rb | 5.8e-12 | 1.6e-12 | 9.2e-13 | 6.6 ps | **48 ps** | **4.0 ns** | (reference) |
| 11 TF-GNSSDO-10 | 1.9e-12 | 2.5e-12 | 4.5e-12 | 13 ps | 217 ps | 7.7 ns | +1.2e-9 |
| 1 TM4313 | 3.3e-12 | 3.2e-12 | 3.9e-12 | 16 ps | 190 ps | 4.7 ns | -0.8e-9 |
| 10 HP 10811B (retracing) | 1.1e-11 | 3.6e-12 | 6.2e-12 | 17 ps | 321 ps | 20 ns | +3.7e-9 |
| 7 BG7TBL green+silver | 4.3e-12 | 4.7e-12 | 8.0e-12 | 23 ps | 441 ps | 39 ns | +7.6e-9 |
| 6 Amazon knob | 9.8e-12 | 1.7e-11 | 7.4e-12 | 77 ps | 327 ps | 5.9 ns | +0.7e-9 |
| 2 PLL-GPSDO tape | 1.3e-11 | 9.0e-11 | 5.8e-10 | 0.49 ns | 33 ns | 1.4 us | |
| 3 LBE-1421 drone | 3.7e-11 | 8.6e-11 | 6.0e-10 | 0.48 ns | 33 ns | 0.8 us | |
| 4 PLL-GPSDO no tape | 2.3e-11 | 1.8e-10 | 1.1e-09 | 0.99 ns | 63 ns | 3.0 us | |
| 5 LBE-1421 cart | 3.8e-11 | 8.4e-11 | 5.5e-10 | 0.46 ns | 29 ns | 0.9 us | |

Unit 9 is left out: its chunk joins are ambiguous, and its frequency swings 1.6 ppm
periodically (not understood). The ZYT's hat has no estimate at 100 s; its pairs there are
quieter than the hat can separate.

## Conclusions

1. **Without GPS, the four drone candidates are 100 to 1000 times worse than the lab units
   beyond a few seconds.**
   - Their TDEV is ~0.5 ns at 10 s and ~30-60 ns at 100 s. At 1.5 GHz, 1 ns is 540° of phase.
   - Free-running, none of them holds phase for more than a few seconds. On the drone they
     are only as good as their GPS discipline, which the roof run measures.
   - They sit 0.26-0.74 ppm off frequency, so in holdover they are not good oscillators
     either.
2. **The drone candidates follow temperature at tens of ppb per °C.**
   - Fitting each one's frequency against time and the nearest probe gives:
     - LBE-1421s: about +20-24 ppb/°C;
     - PLL-GPSDO boards: about -22 and -47 ppb/°C (unit 4 the worse).
   - The temperature term halves their residual wander.
   - The clearest case: Jason was at the bench, with a laptop on the PYNQ's serial console,
     from about 19:10 to 19:45Z.
     - The room probe warmed 0.4 °C and the Vectron cans 1.2 °C.
     - Units 2 and 4 fell 44 and 72 ppb, and the LBE-1421s rose ~10-15 ppb.
     - No lab unit moved by more than 0.1 ppb/°C. (That is the fit's limit over a 1-2 °C
       swing.)
   - A drone's temperature changes far more than that in flight. The discipline loop has to
     absorb it, and its time constant decides how much phase the drone loses. Measure that on
     the roof, and in a temperature chamber.
3. **The best free-running references here are the TM-4 and the ZYT for 1-30 s, and the Rb from
   30 s to about 300 s.**
   - TM-4 and ZYT: ADEV 6-9e-13 at 10 s, TDEV ~3-4 ps.
   - The Rb's flicker floor is ~9e-13 at 100 s.
   - Beyond ~300 s every lab unit rises as tau¹: drift, not noise.
     - The drifts are 0.4-1.5 ppb/day for the TM-4, ZYT, TM4313 and TF.
     - The HP is 3.7 ppb/day, still retracing after its oven was off.
     - Unit 7 is 7.6 ppb/day.
   - (The overlapping ADEV here removes no drift. A Hadamard deviation would show the noise
     under the drift at 1000 s and beyond: a next step.)
4. **Holdover sets how long a GPS outage a unit can ride through.**
   - Over 12 h, even the best lab units' time error wanders by ±30-80 ns (ZYT) to ±400 ns (TF)
     around a straight line (figure 5).
   - The drone candidates wander by tens of microseconds.
   - Holdover on the roof, with the antennas pulled, will give the real numbers.
5. **Below about 1 s the board limits the lab units. From 1 s up the units limit themselves.**
   - Their 10 ms ADEV (2.5-4.5e-10) sits on the board's one-channel floor (~3e-10, grey).
   - The drone candidates rise above the floor from ~50 ms.
   - The grey line was measured with 10 ms bins. Right of the dotted line, the curves come from
     100 ms means, which pass less white phase noise, so there the grey line overstates the
     floor. That is why the TM-4 and the ZYT can sit under it at 1 s.
   - The calibration after the roof (one source into all 13 channels) will measure the floor
     the same way as the units.
6. **The system ran unattended.**
   - The board's network was down for 6 h (13:30-19:23Z), and the recorder did not notice:
     0 drops, 0 sequence gaps.
   - The chunks came across after the fix, and `verify_run.py` finds chunks 0-713
     continuous with 0 failures.

## Caveats

- **All references are free-running.** "Against the Rb" means against an Rb whose own drift is
  in every number. The hat separates noise, not drift.
- **Thermal correlations come from a 1-2 °C range** and ignore thermal lag. The coefficients are
  indicative.
- **The basement is a gentle environment:** ±0.5 °C overnight, apart from the visit. The roof
  will not be.
