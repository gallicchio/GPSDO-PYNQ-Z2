# The month to the paper: measurements for an instrument and GPSDO comparison

Written 2026-12-11, one day into the roof run. It plans the measurements, from now to mid-January
2027, that the paper needs beyond what is already recorded.

It builds on two documents:
- [`GPSDO_COMPARISON_PLAN.md`](GPSDO_COMPARISON_PLAN.md), the November plan: lessons L1-L14 and
  phases 0-6.
- [`CAMPAIGN_202612.md`](CAMPAIGN_202612.md), the December campaign: what the paper must answer
  (its section 1).

Where this plan differs from those, this one is newer.

**Status, 2026-12-22.** The roof run is over (Dec 10-20) and its analysis is final: [`analysis/README.md`](analysis/README.md).
The units are off the roof, so the bench work of section 5 (F0-F6) can start; none of it is recorded yet. Sections 3 to
7 are as written on 2026-12-11, with later outcomes noted in place.

## 1. What the paper has to show

**Two results:**
- **The instrument:** rev B's own floor, measured with a source that does not limit it, set
  against the RFSoC 4x2 and a classic counter.
- **The thirteen oscillators**, measured by it, answering the community's two questions:
  - Which GPSDOs are worth it, and what does extra money get you?
  - Which are the best for a drone, and for a mobile cart?

**For each result, a figure shows where the board limits and where the oscillator does**
([`analysis/floor_compare_revb/`](analysis/floor_compare_revb/README.md)).

**Text to carry over from the design notes** (DroneSDR `GPSDO-comparison/README.md`, corrected
in place on 2026-12-11; its status box lists the same). Rewrite each as built, with the measured
numbers:
- **The requirement:** 1-100 ms coherence against a 30-60 min flight. This is section 0 and the
  sky-day analysis, which passes the first by 20-100x and fails the second by about four orders of
  magnitude with LBE-1421s.
- **Why DDMTD, and its resolution:** sections 2, 2G and 10.0. Heterodyne gain buys resolution,
  not immunity to drift.
- **The front end and its systematics:** amplitude to phase, slew and temperature (sections 3, 6
  and 10.1).
- **The floor method:** the same-source null, with one channel = pair/√2 (section 6).
- **The analysis:** the estimators, the bin size and the hat. Steering correlates the GPSDOs,
  and two undisciplined anchors break that correlation (sections 7 and 10.6).
- **The RFSoC 4x2 as the comparison instrument,** in brief (2E, 10.5, 11).

## 2. What is in hand, and what each lacks

| data | where | what it lacks for the paper |
|---|---|---|
| Bench floor, Nov 24 - Dec 7: 4 h unbroken plus 76 h of 5-minute points, four channels | `analysis/revb_longrun/` | Its source, the BG7TBL box, carries a 5 MHz component (C3). That inflates three of the four channels' noise per edge (section 3), so the floor is an upper bound. Only 4 of 13 channels were measured, at one slew. |
| Basement baseline, Dec 10: all 13 free-running, 13.7 h | `analysis/baseline_20261210/` | Nothing: this is the unlocked control. |
| Roof run, from Dec 10: all 13, each with its own antenna | `analysis/roof_20261210/` (done: Dec 10-20, final analysis Dec 22) | One 88-minute antenna-off holdover was measured at the takedown (fig. 21), once, and units 4 and 9 may have kept GPS in it. No repeat cold starts. No common-antenna control. |
| RFSoC 4x2 sky day, 2026-09-01: two LBE-1421s and the TM-4 | `DroneSDR/GPSDO-comparison` | Not the same units or day as the DDMTD data. |
| Rev A floor, Oct 2026 | `REVA_RESULTS.md` | Historical only. |

## 3. New: which outputs carry the 5 MHz component (2026-12-11)

This is C3's test, run on every channel of the basement and roof data. For each chunk it counts
the share of beat-to-beat steps that are an odd number of helper cycles.
- **1.00** means every transition locks to one parity of input cycle. Alternate cycles of the
  10 MHz arrive early and late, by at least ~6 ps: a 5 MHz-family component.
- **A clean source** wanders between about 0.3 and 0.7 from chunk to chunk. In November, C3 saw
  41-60 % on the 33120As and 28 % on the board's own TCXO.

The script is `analysis/floor_compare_revb/parity_units.py`. It reads 102 basement and 98 roof
chunks in about 1 s each.

| unit | odd share, basement: median (range) | roof | edges per transition | verdict |
|---|---|---|---|---|
| 1 TM4313 | 0.50 (0.37-0.65) | 0.49 | 1.00 | clean |
| **2 PLL-GPSDO (tape)** | **1.000 (1.000-1.000)** | **1.000** | 1.00 | **5 MHz component** |
| 3 LBE-1421 (drone) | 0.50 (0.38-0.64) | 0.49 | 1.00 | clean |
| **4 PLL-GPSDO (no tape)** | **1.000 (1.000-1.000)** | **1.000** | 1.00 | **5 MHz component** |
| 5 LBE-1421 (cart) | 0.51 (0.36-0.66) | 0.49 | 1.00 | clean |
| 6 Amazon | 0.50 (0.37-0.63) | 0.49 | 1.00 | clean |
| 7 BG7TBL green+silver | 0.47 (0.32-0.66) | 0.55 | 1.00 | clean |
| 8 TM-4 | 0.50 (0.37-0.62) | 0.50 | 1.00 | clean |
| 9 PLL-GPSDO (black box) | 0.50 (0.49-0.52) | 0.50 | 1.04 in the basement, 1.00 on the roof | clean; the basement's narrow range is its loose cable's chatter |
| **10 HP 10811B** | 0.50 (0.50-0.51) | 0.50 | **1.95-2.05** | **double edges:** about 2.7 edges per beat on the roof, against 1.00 for the others |
| 11 TF-GNSSDO-10 | 0.51 (0.37-0.64) | 0.49 | 1.00 | clean |
| 12 ZYT-Samsung | 0.50 (0.39-0.59) | 0.50 | 1.00 | clean |
| **13 FE-5680A Rb** | 0.51 (0.50-0.52) | 0.51 | 1.00 | **about 5 % extra edges** (roofmon); a narrow range means a large jitter per edge |

**What it means:**
- **Only the two green PLL-GPSDO boards carry the 5 MHz component.** It holds in every chunk,
  free-running and locked alike.
  - The November bench box is also a BG7TBL design and carries it too. It was running on its own
    OCXO then (`gateware/board/BENCH_WIRING.md` C7), so the component came from that box, not
    from a GPSDO feeding it.
  - The black-box PLL-GPSDO does not carry it.
- **For the paper:** the two boards' short-tau numbers rest on the 2-count grid, so their noise
  per edge depends on the phase offset to the other unit. Free-running in the basement, the
  offsets swept and averaged it out. Locked on the roof, an offset can sit still for hours, so
  their pairs' short-tau noise should be read with the offset in hand.
- **The HP 10811B's channel crosses twice at every transition.** Its sine at the squarer is not
  a single clean crossing. Its 15x the floor at 10 ms is therefore its waveform reaching the
  board (noise, a spur, distortion, a ground loop), not the oscillator's phase noise. This
  matches what you saw on the scope.
- **The Rb's few extra edges** fit its low level (0.72 Vpp, the lowest of the thirteen) and an
  output known to carry spurs. Its 3-4x at 10 ms is partly that.

## 4. The floor, done right

**For a split-source floor, the source's own stability does not matter:** it is common to every
channel and cancels. What matters:
1. no 5 MHz component (odd share 0.3-0.7);
2. one clean crossing per transition (1.00 edges per transition);
3. enough level to split: at least 0.6 Vpp at each channel's squarer (HANDBOOK);
4. a known slew, since the floor depends on it (L6).

**The sources, ranked for this job:**

| source | why | how to split | caution |
|---|---|---|---|
| **HP 8662A, rear 10 MHz output** | Its internal reference is a 10811A (the manual's parts list). The output is > 0.5 V rms into 50 Ω (65 Ω source), a lab instrument's clean sine. It also tests your eBay 10811B against a known-good 10811A. | A 2-way transformer splitter (~1 Vpp each); for 4 ways, its front RF output set to 10 MHz, up to about +13 dBm, into a 4-way splitter (about +6 dBm, ~1.3 Vpp, each) | Look at it on the scope and the DSA875 first. It weighs 30 kg (its manual). The E4438C also has a rear 10 MHz output (its data sheet). |
| **HP 5370B, rear FREQ STD OUTPUT** (on Jason's office desk: the GPiBridge fun-numbers counter) | Its standard timebase is a 10811A (parts list: 10811-60111). It is already in the office and on GPIB through a GPiBridge (counted the 3325B to -0.03 ppm, 2026-11-21), so it is the easiest source to use. So it also tests the eBay 10811B against a known-good 10811A, and it is F6's counter anyway. 14.6 kg, half the 8662A. | The manual gives the output as 1 Vpp (spec table) and as 1 V rms (rear panel), both into 50 Ω: measure it. At 1 V rms, a resistive 2-way gives 1.4 Vpp each. | Keep its FREQ STD switch at INT: at EXT the jack buffers the external input, which also accepts 5 MHz. |
| **A bench function generator's main output** (33220A, 33120A, SDG1032X; the 3325B in the stock room) | Up to 10 Vpp into 50 Ω at 10 MHz, from a 50 Ω source. The 33120A read clean in C3 (41-60 %). The 33220A is a DDS at 50 MSa/s, so 10 MHz is exactly fs/5, with no subharmonic. Only these reach the level for many ways without an amplifier. | Resistive splitters: a 4-way at 10 Vpp gives 2.5 Vpp each. Two resistive 4-ways in a row give about 0.6 Vpp each, the board's minimum. For 13 channels use transformer splitters, or the BG7TBL box if F2 passes. | Above 3.3 Vpp at a channel, turn the generator down (the board's ceiling is 4.1 Vpp). The amplitude also sets the slew, so the same source serves F4. |
| **ZYT-Samsung** | Clean, the quietest at 1 s. **It has three outputs from one oscillator**: one sine (SMA) and two LVTTL/CMOS (`GPSDO_UNITS.md`). | Its two CMOS outputs into two channels need **no splitter at all**. Its sine output on a third channel gives the slew comparison (L6) in the same run. | Off the roof since Dec 20. |
| **TF-GNSSDO-10** | Clean, the lowest at 10 ms (0.8x the present floor). Sine, 2.2 Vpp into 50 Ω. | A 2-way splitter or a tee: two channels at about 1.1-1.5 Vpp | The same; two channels only. |
| Any other clean unit (TM4313, LBEs, TM-4, BG7TBL green+silver) | Clean by section 3 | — | Lower level, or square edges, which test a different slew |
| **Not:** the BG7TBL box, the green PLL boards, the HP 10811B, the FE-5680A | 5 MHz component, double edges, or extra edges | — | — |

**Not useful as sources** (manuals; checked 2026-12-11):
- **Too low:** the 5316B's oscillator output (50 mVpp), the 8720ES's 1D5 reference, the 3325B's
  Opt 001 oven output, the 8591E and the SSA3021X (all about 0 dBm).
- **Not 10 MHz:** the 3325A/B's standard Ref Out is 1 MHz.
- **Check first:** the 8656B's rear reference is 10, 5 or 1 MHz depending on a jumper.
- **Only a 2-way:** the DSA875's rear 10 MHz (+8 dBm typical, TCXO).
- **Location unknown:** the 54855A's 10 MHz out, about 2.5 V into 50 Ω and probably square.
- **10811A inside:** only the 5370B and the 8662A.

**Is there a source for a day of floor data now?** Yes, with two options:
- **An instrument:** the 8662A's rear 10 MHz into two channels on one helper buffer and two
  across (U3004 feeds 1-8, U3005 9-13).
- **A GPSDO:** the ZYT-Samsung's two CMOS outputs, now that the roof run is over.

(Written while all 13 channels were busy on the roof.) Board #2 on a second PYNQ-Z2, if both are
free, could run the 8662A test now without touching the roof. It would also give the paper a
board-to-board comparison.

**The tests** (each logs the parity share in its first minute as its pass check):

| test | what | length | answers |
|---|---|---|---|
| **F0** | Scope (50 Ω, short cable) and DSA875 on every unit's 10 MHz: level, harmonics, the 5 MHz line, spurs (L4). For the HP 10811B: its supplies (oscillator and oven), whether its EFC is tied rather than floating, its ground, its cable. Try a 10 MHz low-pass filter on it, and compare it side by side with the 8662A's 10811A. | 2 h, hands | Why the 10811B crosses twice; the dBc of the green boards' 5 MHz line |
| **F1** | The clean-source floor: the 8662A (or the ZYT-Samsung's two CMOS outputs) into 4 channels, across both buffers; half the run co-phased, half with 1-2 m more cable in one leg (section 7.2, item 6) | 24 h | **Rev B's true floor**: C3 predicts about 5 ps per edge, against the present 8.4-9.5 ps |
| **F2** | The BG7TBL box as an amplifier, fed by the F1 source, its ports on 4 channels | 2 h | Does its 5 MHz come from its OCXO or its amplifier? If its ports run clean, it can feed F3. |
| **F3** | All 13 channels from one clean source (the box, if F2 passes; else passive splitters from +13 dBm), with one heater step | 24 h | Every channel's floor and ps/K (phase 1a). Only channels 1, 2, 10 and 11 have a long same-source floor now. |
| **F4** | One source in two slews: the ZYT-Samsung's CMOS against its sine, or one source with and without a low-pass filter, with a heater step and +3V3_A logged | 12 h | L6: does a slow sine make the board more sensitive to its own temperature and supply? |
| **F5** | A long floor: the F1 set-up left alone | 5-7 days | The floor at days, with the building's own temperature (the holiday's HVAC) |
| **F6** | Instrument cross-checks: the RFSoC 4x2 and the HP 5370B (20 ps single-shot) on the same split source, and on two GPSDOs' pps | 1-2 days | The paper's instrument comparison, on the same signals at the same time |

## 5. The month, week by week

"Hands" means you at the bench or on the roof; everything else runs remotely.

**Week 1, Dec 11-17: the roof, untouched for three days, then the settings tests.**
- Record. Morning roof plots go into [`analysis/README.md`](analysis/README.md) (the headline ones into the
  top-level README), with the roof version of the floor figure.
- From Dec 14: LBE drone in FLL for 24 h, then the cart for 24 h; the ZYT-Samsung in holdover for 12 h;
  the TM-4 went to Static (by Auto Survey) on Dec 11. One at a time (`analysis/roof_20261210/SETTINGS_TESTS.md`).
- About day 5: antenna-off holdover, 10 min then 60 min, two units at a time (phase 4). Hands,
  about 30 min. (Done instead at the takedown, Dec 20: all units at once, 88 min.)
- The last day, in order. (The run ended early, on the evening of Dec 20. Of these: the Amazon unit's screen and the
  overhead photo with metre rules were done, and the TM-4 came back Static, so it was sent `#07,0`. No cold starts were
  timed. The bearing and the cable lengths are still to come.)
  - the Amazon unit's antenna, box, knob and screen, before any power cycling;
  - cold starts in groups of three or fewer, with lock times to seconds (phase 2; L10). The
    TM-4's, with nothing sent first: if `#57` comes back 3, it re-surveys at every power-up and is
    stored that way; if 1, send `#07,0` (Dynamic) before packing
    (`analysis/roof_20261210/SETTINGS_TESTS.md`);
  - the overhead photo with a tape measure, a compass bearing and the antenna-cable lengths.
  Hands, half a day.
- **In parallel, if board #2 and a second PYNQ-Z2 are free:** F0's HP 10811B look and F1 with the
  8662A, on the bench.

**Week 2, Dec 18-24: the bench.** F0, F1, F2, F3 and F4, about an hour of hands a day.
- The units come off the roof.
- The bench gets the units' own cables and adapters, so their delays and temperature
  coefficients are the campaign's.

**Week 3, Dec 25-31: hands-free.** Two options:
- **F5,** the long floor, recorded unattended through the holiday's temperature swings.
- **Or a common-antenna run,** if an 11-13 port active GPS splitter is at hand: all units on one
  antenna on the roof (the November plan's phase 3).
  - Against week 1's separate antennas, this separates each unit's loop from its antenna and
    sky.
  - It needs roof access over the break.

**Week 4, Jan 1-7: drone and cart conditions** (phases 4-6, on the drone candidates and the
best two lab units):
- **The warm box:** ±5 K in 10 min (ps/K and ps per K/min), supply steps of ±10 % with ripple,
  a warm restart.
- **Mobile mode,** where a receiver allows it (phase 5a). This changes settings: your decision.
- **A cart run:** the board, the PYNQ and the candidates on battery, outdoors, moving for an
  hour at a time, with the ZYT-Samsung or TF on the cart as the reference. This answers "best for a
  cart" directly.
- **Vibration** on a speaker at 50-400 Hz (phase 6), for the drone.

**Week 5, Jan 8-15: the instruments side by side, then the analysis.**
- F6: the RFSoC 4x2 and the 5370B on the same signals as the board.
- The scorecard, the steering pages, the lock timelines and the W(T) tables.
- The paper's figures.

## 6. Decisions for you

**Answers so far (Jason, 2026-12-11):**
- **The 10811B's EFC** has an SMB cap on it, probably HP's shorting plug (1250-0911), so it is
  probably grounded. Confirm with an ohmmeter, EFC pin to case.
- **Board #2:** its header can be soldered on, and a second PYNQ-Z2 is free.
- **The 8662A** can move to the office. The 5370B, already on Jason's office desk (the counter in
  the GPiBridge fun-numbers tests), would do the same job
  and F6's job too.
- **Splitters:** there is no active GPS splitter wider than 4 ways, and buying one is not worth
  it. So week 3 is F5, or a 4-way common-antenna run: the two LBE-1421s, the TM-4 and the ZYT-Samsung.
- **RF splitters:** resistive splitters down to DC and one or two low-pass filters. A low-pass
  is not needed for the floor, because harmonics are common to every channel and the 5 MHz line
  lies below 10 MHz anyway.
- **Settings may change** where it teaches something. Proposed:
  1. LBE-1421 PLL against FLL, one unit at a time, then swapped;
  2. the TM-4 in its dynamic (mobile) timing mode for a few hours;
  3. the ZYT-Samsung put into holdover by command (SYNC:HOLD:INIT) and recovered.
  Each still needs a yes before anything is sent to the TM-4 or the ZYT-Samsung.
- **Settings (Jason, 2026-12-11): yes,** each put back when done, and no data mixed across a
  change that makes a difference or a burp. LBE: one unit, then the other for just as long.
  - The two LBE-1421s are set the same now (PLL, OUT1 PPS, OUT2 10 MHz, same drive, GPS only).
  - The TM-4 turned out to be in Dynamic mode (`#57,0`, the factory default). Jason: Auto Survey
    and Static for the roof week (started 2026-12-11 06:53Z). It is not to be stored in Static at a
    fixed position: a student years from now will just plug it in. If it re-surveys at every
    power-up, store it that way, otherwise in Dynamic.
    A 24 h Dynamic test may come later.
  - The cart is the beam-mapping project's RTK base and receiver station, so it does not move
    while it works. It can be wheeled about outside as a stand-in for a drone. The TM-4 and the
    ZYT-Samsung are too heavy to fly unless nothing else works.
  - Schedule, commands and the segment rule: `analysis/roof_20261210/SETTINGS_TESTS.md`.

1. **Board #2 and a second PYNQ-Z2:** are both free, so that F0 and F1 can run during the roof
   week?
2. **The F1 source:** the 8662A (move it to the bench) or the ZYT-Samsung (after the roof)?
3. **Week 3:** the long floor, or a common-antenna roof run (needs an active splitter and roof
   access)?
4. **Mobile mode:** may receiver settings be changed for week 4?
5. **Splitters at hand:** 2-way and 4-way transformer splitters at 10 MHz, and a 10 MHz
   low-pass filter, for F1-F4.

## 7. Improvements from the literature survey, ranked for triage (2026-12-11)

The survey is `DroneSDR/GPSDO-comparison/literature/gpsdo_survey.pdf`; the names in `code` are
its BibTeX keys. Each item gives why, what it should gain, and what it costs: **hands** is your
time, **Claude** is analysis or code that needs nobody. Three items could be settled from data
already recorded, and were (7.1). The rest are ranked by gain per hour of your time (7.2).

### 7.1 Settled today from recorded data (no hands)

**1. The three-cornered hat, redone for GPS-steered units, with error bars** (`roof.py`'s
hat2, `hat2.py`; old against new in `analysis/roof_20261210/fig12_hat_adev*.png` and
`fig13_hat_tdev*.png`, for both roof stretches).
- **Why.** The hat assumes the three oscillators are independent (`gray1974method`,
  `premoli1993revisited`, `riley2008handbook`); its error bars need the equivalent degrees of
  freedom (`ekstrom2001three`, `ekstrom2006error`, `greenhall2003uncertainty`). Every GPSDO
  follows the same satellites. The hat's estimate is the covariance of the unit's two pairs,
  and if either reference is a GPSDO, the GPS part they share cancels from it. So a GPSDO is
  measured against true time only with **both** references free-running: the HP 10811B and the
  Rb. (One free-running reference, which I suggested first, is not enough.) With GPSDO
  references the hat measures what differs from unit to unit, which is what ranks them.
- **What changed in the code.** The HP 10811B became a reference. Every pair goes onto one
  100 ms grid. The HP's and the Rb's linear drift is removed, estimated against the TF, the ZYT-Samsung
  and the TM-4. Each point gets a 1-sigma bar from Greenhall's edf, or an upper bound where the
  hat cannot separate the unit. And cov(u - Rb, b - HP) over pairs of GPSDOs measures the shared
  GPS part directly.
- **What it found** (stretch b, 03:40-07:13 PST Dec 11, 3.5 h; stretch a, 15:40-22:52 PST
  Dec 10, 7.2 h, agrees, with looser bounds because the HP drifted faster then):
  - **Most units do not change:** every drone candidate, the TM4313, the BG7TBLs and the Amazon
    unit come out the same both ways, within their bars, at every tau. Their own noise is far
    above anything they share.
  - **The quiet lab units change at 1000 s and beyond.** Against true time they are only upper
    bounds there: the ZYT-Samsung below 1.0e-12 at 1000 s (the old hat said 6.5e-13; stretch a: below
    1.9e-12, against 1.1e-12), the TF below 3.9e-12, the TM-4 in Static below 3.0e-12. That is the limit of the two free-running references (the
    Rb about 8e-13 at 1000 s; the HP 4-6e-12 once its drift is removed), not of the units.
  - **The shared GPS part is not resolved, so it is bounded:** below 1.6e-12 at 10 s, 4.4e-12 at
    100 s and 2.8e-12 at 1000-3000 s.
  - **The HP 10811B is still settling after being powered on for the roof:** +3.0e-9 per day
    in stretch a, +1.3e-9 in stretch b (the Rb: about +3e-11). With a linear drift removed, the
    HP's own 3000 s point in stretch b falls from 3.5e-11 to 4.1e-12. Stretch a's bounds are
    2-3x looser for it (the shared GPS part: below 3.7e-12, 7.5e-12 and 8.7e-12 at 10, 100 and
    1000 s).
  - **TDEV beyond about 1000 s becomes bounds for everyone:** with 3.5 h of data those taus rest
    on a handful of samples (edf 2-5).
- **Gain for the paper:** removes the hat's main objection for GPSDOs (an assumption that is
  false for them), and every long-tau number now carries a bar or is stated as a bound.
- **Done since** (final analysis, 2026-12-22): the same on the 60 h (b) and 123 h (e) stretches. The numbers above are
  the first day's; the final ones are in [`analysis/README.md`](analysis/README.md), "The three-cornered hat, redone".
  - **A caveat for the paper:** beyond about 1000 s the HP and the Rb are not independent, since both follow the day's
    temperature. Where the estimate is above the unit's plain pair with the Rb, that pair is now given as the bound. The
    shared GPS part is below 7.7e-13 at 10 s, 1.7e-12 at 100 s, 2.0e-12 at 1000 s and 3.3e-12 at 3000 s in stretch e.

**2. Does the board's noise depend on the phase offset between two inputs?** (`offset_sweep.py`,
`fig14_offset_sweep.png`)
- **Why.** The board times every channel against one helper, as JPL's analyzer times every
  channel against one offset oscillator. There, the offset oscillator's noise cancels between two
  channels only when their beats are in phase, and the floor rose to 2e-14 at 1 s when they
  were not (`greenhall2000common`, `greenhall2007frequency`). On the board two inputs with an
  offset d cross the helper d x 8100 apart, up to 0.4 ms. The bench floor (C3) used offsets
  below 0.3 ns, and co-phased pairs there read 4.1 ps per transition against 7.7-9.5 ps for
  pairs 2-22 counts apart. Every roof pair sits at its own offset, up to 50 ns.
- **How.** The BG7TBL green+silver runs 7e-11 low, so its offset to each locked unit sweeps all
  of 0-100 ns every 24 minutes: a delay sweep for free. Over 1089 chunks (15:40 PST Dec 10 to
  10:00 PST Dec 11) each of its pairs with seven clean, locked units crossed every offset about
  45 times. The noise was taken per transition (0.1 s windows) and per 10 ms bin (1 s windows),
  each from first differences, so slow wander drops out.
- **What it found:**
  - **Per 10 ms bin there is a real, modest effect.** The pair's noise is 3.5-3.6 ps for offsets
    below about 0.1 ns, rises to 3.9-4.0 ps by 2-5 ns, and stays flat to 50 ns. That holds for
    every clean partner (TF, ZYT-Samsung, both LBEs, Amazon): an offset-dependent part of about 1.7 ps
    in quadrature.
    - It appears once the two beat edges are more than about 1 us apart, so it is the helper's
      fast noise (the Si5351C's PLL band) no longer cancelling. Nothing more is added from 40 us to
      400 us, so the TCXO's slower noise still cancels.
  - **Per transition it is hidden** under unit 7's own ~12 ps.
  - **The bench floor's pairs (25-270 ps) sat on the rising part.** If the same 1.7 ps applies
    with a clean source, a roof pair's floor at 10 ms is up to about 20 % above the bench median.
  - **This matters only below about 1 s,** where the units sit at 0.8-2x the floor. The 1 min to
    1 h band, where every unit is at least 45x the floor, does not move.
- **Gain:** the floor figure can say which offsets it holds for, and F1 gets one cheap change
  (7.2, item 6).

**3. Would the RFSoC gain from reading several harmonics at once?** (DroneSDR
`GPSDO-comparison/analysis/harmonic_combine.py`; `RFSoC-MTS-GPSDO.md` 12.7)
- **Why.** SimpleClock (`lau2026simpleclock`, a preprint), the only other RFSoC 4x2 oscillator
  comparison, reads several harmonics. **My earlier suggestion to move to a higher harmonic was
  wrong:** for a square wave the n-th harmonic's amplitude falls as 1/n while its phase per
  picosecond rises as n, so no single harmonic beats another (README 11.3). What can gain is
  reading several at once, since the ADC's noise at different frequencies is independent.
- **Found,** on the 2026-08-27 raw 4 GSPS records (1 us blocks):
  - On the null (one GPSDO split into two ADCs), every harmonic from the 5th to the 19th gives
    1.8-2.1 ps.
  - Combining 6, 10 and 20 odd harmonics gives 2.1x, 2.5x and 3.5x less: the full sqrt(K),
    measured.
  - Between two different GPSDOs it gives 1.1x. That 3.3 ps is the oscillators' real relative
    jitter, which every harmonic sees alike.
- **Gain:** 2-3.5x on the RFSoC's white floor below about 1 s, where it already beats the board.
  Nothing in the 1 min-1 h band moves. It needs new fabric (one NCO and filter per harmonic per
  channel). Not worth building for this paper (7.3).

**Also checked today:**
- **The recorder's lost-events chunks are harmless.** I said earlier that the analysis drops
  them. It does not need to: chunk 362 (20:46 PST Dec 10, 110 events lost) shows no cycle slips,
  no empty bins and the same noise as its neighbours.
- **The receivers' firmware is already on record:** `GPSDO_UNITS.md`, from read-only queries
  on the roof.

### 7.2 Still to do, ranked by gain per hour of your time

| # | what | why (survey keys) | expected gain | hands | Claude | when |
|---|---|---|---|---|---|---|
| 1 | **hat2 on the 60 h untouched stretch** (Dec 11 11:40Z to Dec 14 00:00Z), and on each settings segment after | `ekstrom2001three`, `greenhall2003uncertainty` | A pair's ADEV at 3000 s goes from about ±34 % (3.5 h) to about ±6 % (72 h). Many of the quiet units' triangles should become dots, and the shared GPS part may resolve. | 0 | 2 h | **Done** (7.1, item 1): the quiet units stay bounds at 1000 s, and so does the shared GPS part |
| 2 | **State the bandwidth and estimator with every ADEV** (10 ms bins below 1 s, 100 ms means above; overlapping ADEV; TDEV), and show bars | `rubiola2005measurement`, `dawkins2007considerations`, `riley2008handbook` | Nothing new to measure. A white-PM ADEV scales as the square root of the bandwidth, so a floor without one cannot be compared, and referees ask. | 0 | 1 h | bars and bounds are on the figures; the rest at writing |
| 3 | **F6 with the 5370B in time-interval mode** (start on one signal, stop on the other), not frequency mode | `rubiola2005measurement`, `dawkins2007considerations`, `johansson2005new` | A counter's frequency mode averages inside each gate (a Pi or Lambda estimator). A Lambda counter's variance of white PM falls as tau^-3, like MDEV, not tau^-2, so its "ADEV" is a different statistic from ours. Time intervals are phase, which our tools take as they are. | 0 extra | 1 h | week 5 |
| 4 | **F6: put the RFSoC's floor pair on one ADC tile** (ADC_D with ADC_C, or ADC_B with ADC_A), and also across tiles | `sherman2016oscillator`, `pomponio2024direct` | Shows how much of the RFSoC's floor is the tile-to-tile clock. Costs only the choice of cable. | 0 extra | 0 | week 5 |
| 5 | **TM4313: its jumpers to the MCU UART on the last roof day,** logging its loop at 115200 baud (Ph, D, AF, LOS) | `shapirus2024tm4313`, `verbeure2023tm4313` | Its four jumps (01:00-03:03 PST Dec 11) would come with its own loop's numbers. It answers the TM4313's line in community question 1. One EEVblog user tied lock-ups to the MCU position, so watch for that too. It means opening the case, so it is a new data segment. | 15-20 min | 1 h (logger) | not done on the roof; on the bench, with an antenna |
| 6 | **F1 at two offsets:** half the run co-phased (equal cables), half with 1-2 m more in one leg (an offset above 5 ns) | `greenhall2000common`, `greenhall2007frequency` | A co-phased F1 alone would understate, by up to about 20 % at 10 ms, the floor that applies to independent oscillators (7.1, item 2). Two offsets give both numbers. | 10 min | 1 h | week 2, with F1 |
| 7 | **Common-antenna run on the 4-way splitter** (week 3's option: the two LBE-1421s, the TM-4, the ZYT-Samsung) | `lombardi2005characterizing`, `dorsic2024lowcost`, `clark2006lowcost` | On one antenna the antenna and sky become shared too, so the pairs show receiver and loop alone. Against week 1 that splits each unit's noise into antenna and sky against receiver and loop. It is the standard zero-baseline test. | 1 h on the roof | 2 h | week 3 |
| 8 | External helper (R3004 in, R3005 out) at 10.0012344 MHz from the 8662A | `greenhall2000common` | The offset-dependent part looks like the helper's fast PLL noise, which a quieter helper would remove: at most about 20 % off the floor below 1 s, nothing in the 1 min-1 h band. Probably skip. | 1 h soldering, a day's run | 1 h | only if the paper wants the lowest 10 ms floor |
| 9 | RFSoC inputs near full scale (squared, or less attenuation) | `RFSoC-MTS-GPSDO.md` 12.3 | The worst channel was at 38 % of full scale: up to 2.6x on the white floor below 1 s | 1 h | 0 | only if F6 needs a lower RFSoC floor |
### 7.3 Not worth doing

- **Firmware updates.** None of the thirteen has a published update that would change its
  10 MHz. The BG7TBL green+silver's -7e-11 is the documented pre-2020 frequency-lock bug,
  fixed only in boxes dated 2020-01-10 on, which are a different board with a different
  receiver (`ackermann2022bg7tbl`, `miles2015gpscomp`). Its firmware (an ATmega and a CPLD)
  is undocumented; so is the TM4313's. The ZYT-Samsung's hidden commands can wedge it (one user's
  stuck in EFC EXCEED until power-cycled; another command erases a firmware bank). For the
  paper the BG7's offset is a known flaw to cite, measured.
- **A lower beat frequency.** The floor at 1 s is about ten times the 12.34 ps quantization
  limit, so finer counts would not show.
- **Reading several RFSoC harmonics at once** (7.1, item 3): 2-3.5x on the white floor,
  measured, but it needs new fabric (one NCO and filter per harmonic per channel), and it
  lowers only the floor below about 1 s, where the RFSoC already beats the board. Nothing in
  the campaign's 1 min to 1 h band moves.
- **An active GPS splitter wider than 4 ways.** Already decided (section 6).
