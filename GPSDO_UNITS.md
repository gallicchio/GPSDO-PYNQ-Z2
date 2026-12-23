# The GPSDOs: what they are, when they were bought, what they cost

The thirteen oscillators on the rev B board in the December 2026 campaign
([`CAMPAIGN_202612.md`](CAMPAIGN_202612.md)), then the related units that are not in this test.
What each unit does wrong (PPS gaps, resets, jumps, chatter) is in [`GPSDO_QUIRKS.md`](GPSDO_QUIRKS.md).
Names are the ones in the bench notes (DroneSDR `GPSDO-comparison/GPSDO-PCB-Test-Setup.md`).

Sources:
- **Bought, from, price:** the order receipts and invoices.
- **Maker's claims:** the manufacturer's manual where there is one (the TM-4, the HP 10811). For the rest,
  the seller's listing as saved at the time of purchase. A listing's claims are the seller's, not
  measurements.
- **Measured:** our own bench notes and this campaign.

Prices are in US dollars as paid. "Item" is the listed price. "Paid" adds this item's tax, and its
discount or shipping where the receipt makes them separable. Order numbers, payment details and
addresses are left out.

The campaign's [results per unit](#results-per-unit-the-december-2026-campaign) are in a table below. They are
meant to answer two questions, separately:
1. Which GPSDOs are worth it, and what does extra money get you?
2. Which are the best for operating on a drone and on a mobile cart?

## Purchases: the thirteen on the board

| Ch | Unit (bench name) | Maker / model | Bought | From | Item | Paid |
|---|---|---|---|---|---|---|
| 1 | TM4313 | TZT "TM4313 GNSS Disciplined OCXO" (the box's own label) | 2021-05-11 | AliExpress, TZT Direct Official Store | $89.86 | $98.39 |
| 2 | PLL-GPSDO BG7TBL 20190504 tape | BG7TBL PLL-GPSDO-PCBA (bare board) | 2021-05-11 | AliExpress: one from HAM QRPCOM Store, one from Jorge's Electrical Store (a) | $82.54 / $91.96 | $90.38 / $100.66 |
| 4 | PLL-GPSDO BG7TBL 20190504 no tape | BG7TBL PLL-GPSDO-PCBA (bare board) | 2021-05-11 | the other of the pair (a) | | |
| 3 | LBE-1421 drone | Leo Bodnar LBE-1421 GPSDO locked clock source | 2025-05-12 | eBay, amrad.io (2 units in one order) | $239.75 | $270.94 |
| 5 | LBE-1421 cart | Leo Bodnar LBE-1421 | 2025-05-12 | the same order | $239.75 | $270.94 |
| 6 | Amazon knob screen | "GPSDO Disciplined Oscillator, NEO-6M, ±0.001Hz High Precision" | 2026-09-11 | Amazon, sold by GOOZEEZOO | $89.00 | ≈$97.68 (b) |
| 7 | BG7TBL GPSDO green+silver 2019 | BG7TBL "10MHz output sine wave GPS disciplined clock GPSDO", with antenna and power supply | 2019-07-24 | eBay, flyxy2015 | $132.89 | $126.24 + shipping share (c) |
| 8 | Spectrum Instruments TM-4 | Spectrum Instruments TM-4 Intelligent Reference, 10 MHz OCXO Option 1, IRIG-B option | ordered 2016-05-04, invoiced 2016-05-25 | Spectrum Instruments, San Dimas CA (hand delivered) | $1,295.00 (d) | $1,769.07 with accessories (d) |
| 9 | PLL-GPSDO BG7TBL black box | BG7TBL PLL-GPSDO, boxed ("made by Bg7tbl PLL-GPSDO GPS tame disciplined clock") | 2021-05-11 | AliExpress, HamRadioshop Store | $85.39 | $93.14 |
| 10 | HP 10811B | HP/Agilent 10811B 10 MHz oven crystal oscillator (no GPS: free-running) | 2026-08-24 | eBay, besttestus ("Tested!") | $103.20 | $113.26 |
| 11 | TF-GNSSDO-10 IRIG-B module | "GPSDO GPS Disciplined Oscillator NTP Server TF-GNSSDO-10 IRIG-B", with OCXO and antenna | 2022-12-14 | AliExpress, Shenzhen Boss Digital Electronic Co. | $261.15 | $299.39 (incl. GST and delivery) |
| 12 | ZYT-Samsung GPSDO 2019 BNC | ZYT GPSDO-3: a Samsung STP 2878 LF (UCCM) GPSDO board in a box with an LCD (e) | 2019-07-24 | eBay, zyt_gps | $240.00 | $240.00 |
| 13 | FE-5680A Rb | FEI FE-5680A rubidium frequency standard (no GPS: free-running) | 2019-07-15 | eBay, biotech-8866 | $110.00 | $118.00 |

Notes:
- (a) **The two small green boards** (channels 2 and 4) came from two orders on the same day. Which
  board came from which order is not known.
- (b) **Amazon:** the receipt gives tax only for the whole order (9.75 %).
- (c) **eBay, 2019-07-24:** one order of 13 items from flyxy2015 (BG7TBL's eBay store), including the
  OCXO distribution amplifier below. Each item was discounted 5 % ($6.65 off here), and the order's
  $11.87 shipping was not split per item.
- (d) **TM-4 invoice:**
  - The TM-4 with 10 MHz OCXO Option 1: $1,195.00. The IRIG-B serial time code output option:
    $100.00.
  - Accessories: GPS timing antenna kit with cable and flange mount $185.00, power/control
    "Y-style" cable $10.00, AC adapter $10.00, premium magnetic mobile GPS antenna $88.00, TM-4
    breakout board $35.00.
  - Subtotal $1,623.00, sales tax $146.07, total $1,769.07.
- (e) **ZYT-Samsung:** one box. The listing gives it one 10 MHz sine output, two 10 MHz LVTTL/CMOS outputs
  and a 1 PPS. The bench notes list its BNC output (square, on channel 12) and its SMA output (sine,
  not connected) as two rows because the RFSoC tests in DroneSDR `GPSDO-comparison` treated the two
  outputs as separate units. Physically they are one unit.

## Results per unit: the December 2026 campaign

GPS-locked on the roof, each unit alone by the three-cornered hat, over the 123 h of Dec 15-20 (stretch e). The two
LBE-1421s are from their day in FLL (stretches c and d), the mode the headline plot uses. At 1000 s these figures show
what differs from unit to unit; a part all GPSDOs share through GPS would not show. The last column is how far the time had run off
after 88 minutes with the antennas unplugged (Dec 20). All of it, with figures: [`analysis/README.md`](analysis/README.md).

| Ch | Unit | Paid | ADEV 1 s | 100 s | 1000 s | TDEV 1000 s | Without GPS, 88 min |
|---|---|---|---|---|---|---|---|
| 12 | ZYT-Samsung | $240 | 5.0e-12 | 6.9e-12 | 1.5e-12 | 0.5 ns | +18 ns |
| 8 | TM-4 (Static) | $1,769 | 4.7e-11 | 8.2e-12 | 1.8e-12 | 0.6 ns | +49 ns |
| 11 | TF-GNSSDO-10 | $299 | 4.9e-12 | 1.1e-11 | 9.7e-12 | 4.0 ns | +0.69 µs |
| 7 | BG7TBL green+silver | $126 + shipping | 8.0e-12 | 2.0e-11 | 2.9e-11 | 13 ns | -0.33 µs |
| 2 | PLL-GPSDO tape | $90-101 | 1.6e-11 | 3.3e-11 | 1.5e-11 | 6.2 ns | +1.25 ms |
| 4 | PLL-GPSDO no tape | $90-101 | 2.2e-11 | 4.6e-11 | 1.6e-11 | 6.7 ns | not known (may have kept GPS) |
| 3 | LBE-1421 drone (FLL) | $271 | 3.9e-11 | 8.9e-11 | 5.1e-11 | 19 ns | +58 µs (PLL) |
| 5 | LBE-1421 cart (FLL) | $271 | 4.0e-11 | 2.0e-10 | 8.9e-11 | 33 ns | -199 µs (PLL) |
| 1 | TM4313 | $98 | 2.0e-10 | 9.6e-10 | 1.4e-10 | 44 ns | +1.9 µs |
| 6 | Amazon | $98 | 3.8e-11 | not trusted | not trusted | | -0.84 µs |
| 9 | PLL-GPSDO black box | $93 | 1.7e-8 (5.8e-12 at night) | not trusted | not trusted | | not known (may have kept GPS) |
| 13 | FE-5680A Rb (free-running) | $118 | 1.3e-11 | < 1.1e-12 | 1.3e-12 | 0.7 ns | no GPS |
| 10 | HP 10811B (free-running) | $113 | 4.0e-11 | 6.6e-12 | 1.9e-11 | 10 ns | no GPS |

- The TM4313's numbers are set by its four loop jumps in those days, and unit 9's by its resets in the sun
  ([`GPSDO_QUIRKS.md`](GPSDO_QUIRKS.md)).
- **Price does not rank them.** The $240 ZYT-Samsung is as good as or better than the $1,769 TM-4 at every averaging
  time here. The two PLL-GPSDO boards, at about $95, are quieter than the $271 LBE-1421s, in either mode, at 1 s and
  from 100 s up. Without GPS, both LBE-1421s and the taped PLL-GPSDO board were tens of µs to 1 ms off after 88 minutes.
- Still to come: the wander over flight-length windows, and the plot of price against it ([`PAPER_PLAN.md`](PAPER_PLAN.md)).

## Specifications

Maker's claims are as written by the maker or seller, converted to fractional frequency where they
gave Hz at 10 MHz. "Measured" values are from our own bench notes, 2026-12-09 and 10.

| Ch | Unit | Oscillator | GNSS | Supply | 10 MHz out | PPS out | Interface | Maker's or seller's claims |
|---|---|---|---|---|---|---|---|---|
| 1 | TM4313 | Listing: "10MHz SC-cut high stability OCXO". Not confirmed: ours runs much cooler than the OCXO in a public teardown | ATGM332D module (CASIC); GPS + BeiDou | 5 V, 5 W | SMA, sine; measured 2 V p-p into 50 Ω | SMA | 9600 8N1: the GNSS module's NMEA only; micro-USB | ADEV < 5e-12 at 1 s (short term). Tracking GNSS (over 1 day): < 5e-11 at 1 s, < 2e-11 at 10 s, < 1e-11 at 100 s, < 5e-12 at 1000 s, < 2e-12 at 10 000 s |
| 2, 4 | PLL-GPSDO BG7TBL 20190504 (tape, no tape) | OCXO: Vectron C4600A1-0106B (read off the cans) | GPS (NMEA) | 11.7-12.9 V, ≤ 5 W | SMA, sine, 6 dBm ± 2 dB; measured 2.6 V p-p into 50 Ω | SMA, 3.3 V p-p, 100 ms; coherent with the 10 MHz (measured) | RS-232: GPS NMEA, 9600 | p-p 0.03 Hz at 10 MHz (3e-9), mean 0.0001 Hz (1e-11). ALM LED when off by > 0.1 Hz (1e-8) |
| 3, 5 | LBE-1421 drone, cart | not identified | u-blox (inferred); GPS (NMEA on its USB CDC port) | 5 V USB | SMA, square, 3.3 V CMOS (OUT2); OUT1 programmable or PPS | SMA (OUT1 in PPS mode), 3.3 V, 100 ms | USB HID (status, settings) + CDC (NMEA) | no manual or listing saved |
| 6 | Amazon knob screen | not identified | u-blox NEO-6M (per the listing title) | 12 V | BNC, sine | SMA | not checked | "±0.001 Hz" (1e-10 at 10 MHz) |
| 7 | BG7TBL GPSDO green+silver 2019 | OCXO (not identified) | u-blox 7; GPS (+ SBAS) | 11.7-12.9 V, ≤ 15 W | BNC, sine, 3.3 V p (listing); measured 2.6 V p-p into 50 Ω | BNC, 3.3 V p-p, 100 ms; coherent with the 10 MHz (measured) | RS-232 (DB9): GPS NMEA, 9600 | "accuracy two orders of magnitude better than the OCXO"; 107 × 55 × 122 mm |
| 8 | Spectrum Instruments TM-4 | OCXO, Option 1 (Spectrum's "standard premium oscillator") | twelve-channel GPS timing receiver | barrel; 3.2 W after warm-up | BNC, sine; measured 2 V p-p into 50 Ω | BNC, 5 V, 1 ms (FILPPS: from the OCXO) | DB9 control port, 9600 8N1, `#NN` messages | Manual, Option 1: phase noise < −124 / −139 / −149 / −151 / −155 dBc/Hz at 10 Hz / 100 Hz / 1 kHz / 10 kHz / 100 kHz. Short-term stability 1e-11. Long-term (tracking) 1e-12. Holdover 5e-10 per day (6e-9 over temperature). 1 PPS ± 5 ns tracking (sawtooth-corrected), ≤ 1.8 µs over 1 h of holdover after 3 days tracking. MTIE Stratum-1 compliant |
| 9 | PLL-GPSDO BG7TBL black box | OCXO? (not opened) | GPS (NMEA) | 11.7-12.9 V, ≤ 5 W | BNC, sine, 6 dBm ± 2 dB | BNC, 3.3 V p-p. Without a fix it is NOT coherent with the 10 MHz (measured) | RS-232 on a 3.5 mm jack: GPS NMEA, 9600 | as the boards: p-p 0.03 Hz (3e-9), mean 0.0001 Hz (1e-11), ALM > 0.1 Hz; 138 × 25 × 65 mm |
| 10 | HP 10811B | Quartz oven oscillator (single oven) | none | 11.0-13.5 V oscillator (30 mA) + 20-30 V oven (≈ 2 W steady) | SMB, sine, 0.55 V rms into 50 Ω (spec); measured 1.56 V p-p | none | none | Manual: aging < 5e-10 per day after 24 h warm-up, < 1e-7 per year. Temperature < 2.5e-9 over 0-71 °C. Within 5e-9 of final 10 min after turn-on. Harmonics < −25 dBc |
| 11 | TF-GNSSDO-10 IRIG-B module | OCXO (per the listing title) | BeiDou, GPS, GLONASS, Galileo, QZSS (listing); our firmware reports GPS + BeiDou + GLONASS | 12 V | SMA, sine; measured 2.2 V p-p into 50 Ω | SMA, 3.3 V, 100 ms; coherent with the 10 MHz (measured) | 115200 8N1 console; Ethernet (NTP); IRIG-B | no listing saved; firmware 1.0.4 (Nov 2022) |
| 12 | ZYT-Samsung GPSDO 2019 | OCXO, in a Samsung STP 2878 LF (UCCM-LPK) GPSDO board | GPS | 10-24 V, typically 12 V / 1 A | 10 MHz sine (SMA) and two LVTTL/CMOS (one on the BNC used here); measured 1.5 V p-p into 50 Ω | yes; coherent with the 10 MHz (measured) | 57600 8N1, Samsung UCCM SCPI console | Seller: "full tested by Agilent 53220A with ex-ref from Trimble"; 5 V antenna |
| 13 | FE-5680A Rb | rubidium | none | 15-18 V, 11 W steady (27 W peak) | BNC, sine, ≥ 0.5 V rms into 50 Ω; measured 720 mV p-p | 1 µs pulse, only at 2^23 Hz output | RS-232, 9600: set or read the frequency | From a published unit's data (the FEI datasheet is not saved): 1.4e-11/√τ (1-100 s); drift 2e-11 per day, 2e-9 per year; ± 3e-10 over −5 to 50 °C; phase noise −100 / −125 / −145 dBc/Hz at 10 Hz / 100 Hz / 1 kHz; lock in < 5 min at 25 °C |

## GNSS receivers, antennas and serial commands (roof, 2026-12-11)

The receivers were identified with read-only queries on the roof on 2026-12-11, or from the
manual. The antennas are Jason's list. Every antenna sits under a cardboard box on the same steel
sheet.

| Ch | Unit | GNSS receiver | How we know | Antenna on the roof | Serial commands that work |
|---|---|---|---|---|---|
| 1 | TM4313 | ATGM332D module (CASIC, AT6558 family), firmware URANUS5 V5.3.0.0; GPS + BeiDou | `$PCAS06,1*1A` → `HW=ATGM332D`; `$PCAS06,0*1B` → `SW=URANUS5,V5.3.0.0` | small generic magnetic | `$PCAS06,n` (identity). `$PCAS03` (message rates): give all 18 fields (GGA, GLL, GSA, GSV, RMC, VTG, ZDA, ANT, DHV, LPS, -, -, UTC, GST, -, -, -, TIM), because one with empty fields was ignored. GLL and VTG were off and GST on from 2026-12-11 07:16Z to 10:14Z, then put back as it came |
| 2, 4 | PLL-GPSDO BG7TBL boards | not identified (their serial is not logged) | | small generic magnetic | not tried |
| 3, 5 | LBE-1421 drone, cart | u-blox, inferred from its sentence formats (5-decimal minutes, `$GN` talker). GPS only (its GSV), with SBAS: GGA fix quality 2. Its GGA comes once a second, stamped at x.90 s | its NMEA | medium-sized u-blox multi-channel puck | HID status report 0x4B, read every 20 s; PLL/FLL switching for the settings tests (Dec 14-16), each put back to PLL |
| 6 | Amazon knob screen | u-blox NEO-6M, per the listing title | listing | small generic magnetic | not logged |
| 7 | BG7TBL GPSDO green+silver 2019 | **u-blox 7**: hardware 00070000, firmware 1.00 (59842), protocol 14.00. Can use GPS, SBAS, GLONASS and QZSS; set to GPS + SBAS + QZSS (GLONASS off), uses SBAS (GGA fix quality 2). Its setup (CFG polls, 2026-12-11): dynamic model portable (not stationary); one fix a second on GPS time; TIMEPULSE 1 Hz, 100 ms, aligned to GPS, **no pulse without a fix**, cable delay 50 ns. Its own crystal runs at +1.9 ppm (NAV-CLOCK), so the PPS carries a ±10 ns sawtooth (TIM-TP qErr), 4 s per cycle at the median | UBX MON-VER poll (`B5 62 0A 04 00 00 0E 34`) and CFG polls | small generic magnetic | The DB9 reaches the u-blox: `$PUBX,00` (position poll), `$PUBX,40` (message rates), UBX polls. **From 2026-12-11 07:34Z to the takedown: GST, and UBX TIM-TP and NAV-CLOCK every second, NAV-SVINFO, MON-HW and MON-TXBUF every 10 s** (RAM only, so the power-off undid it). Decode with `analysis/roof_20261210/ubx_log.py` |
| 8 | Spectrum Instruments TM-4 | twelve-channel GPS L1 C/A timing receiver (manual); firmware `T28F2A.OBJ`, `NEWEPPSD10A.HEX` (its `#66`) | manual; `#66` | the large white cone antenna bought with it | `#07` (timing mode), acknowledged `#50,1`. **From 2026-12-11 06:52Z: Auto Survey, then Static** (NVRAM; it survives a power-off). Back to Dynamic, as it came, at the takedown (2026-12-21 07:27Z) |
| 9 | PLL-GPSDO BG7TBL black box | not identified | | small generic magnetic | not logged |
| 11 | TF-GNSSDO-10 IRIG-B module | not named by its console; uses GPS + BeiDou | `product` → TF-GNSSDO-10; `fw` → 1.0.4, built Nov 12 2022 | small generic magnetic | queries only: `product`, `fw`, `clock`, `gnss`, `uptime` |
| 12 | ZYT-Samsung GPSDO 2019 | GPS, inside the Samsung UCCM-LPK (firmware 1.0.0.2-02). It holds its own surveyed position (`MODE fixed`) | `*IDN?` and `SYST:STAT?` in its own 4 s loop | the white UFO-shaped antenna | Holdover was sent once in each form (2026-12-16 02:00Z) and refused ("Undefined Header"); then `HELP` and 13 queries. Its loop prints PRN, elevation, azimuth and C/N0 for each satellite |
| (none) | LB Mini (not on a channel) | **u-blox M8, standard firmware** (ROM CORE 3.01, SPG 3.01, protocol 18), GPS + GLONASS + SBAS + QZSS. No timing mode: CFG-TMODE2 and TMODE3 are NAKed, TIM-SVIN unanswered. Dynamic model 1, which u-blox does not document (we never set it). Its position is held, not surveyed: over 8.5 min, latitude and longitude did not move by 1 cm, the height moved 4 cm, and hAcc/vAcc stayed 14/15 mm. Its TIMEPULSE is a 97.6 kHz square wave, kept with or without a fix: the Si5328's input | MON-VER and CFG polls through the Mini's UBX wrapper (2026-12-11) | the small antenna that came with it (Leo Bodnar logo) | HID feature report 0 read. **Since 2026-12-11 07:37Z its UBX stream is logged** (`lbmini_ubx_log.py`, DroneSDR): NAV-PVT every second, NAV-SAT and NAV-CLOCK every 2 s |
| 10, 13 | HP 10811B, FE-5680A Rb | none | | none | Rb: `S` (status word) |

Antennas differ, so C/N0 does not compare like with like across receivers. The ZYT-Samsung's C/N0 runs
about 4 dB above the others at every elevation, which probably owes more to its antenna than to
its receiver.

## First lock on the roof (2026-12-10)

Everything was switched on together at 22:35:50Z, cold, on the roof of Parsons, after a day in
the basement without GPS. "Locked" means its frequency against the TF-GNSSDO-10 (channel 11) stayed
within 0.2 ppb for 3 consecutive 60 s chunks. Recording began at 22:40Z, so the first entries are
upper limits. This is one cold start; the planned power-cycle tests were not done (the run ended early).

| Ch | Unit | Locked by (UTC) | Minutes from power-on |
|---|---|---|---|
| 1 | TM4313 | ≤ 22:47 | ≤ 11 |
| 12 | ZYT-Samsung GPSDO 2019 | ≤ 22:47 | ≤ 11 |
| 7 | BG7TBL GPSDO green+silver 2019 | 22:48 | 12 |
| 8 | Spectrum Instruments TM-4 | 22:59 (its own "phase lock achieved" at 23:07) | 23 (31) |
| 3 | LBE-1421 drone | 23:00 | 24 |
| 6 | Amazon knob screen | 23:07 | 31 |
| 9 | PLL-GPSDO BG7TBL black box | 23:13 | 37 |
| 2 | PLL-GPSDO BG7TBL 20190504 tape | 23:22 | 46 |
| 5 | LBE-1421 cart | 23:31 | 55 |
| 4 | PLL-GPSDO BG7TBL 20190504 no tape | 23:37 | 61 |

The Amazon unit did not stay locked. From 00:05Z it jumped by up to ±13 ppb, and by 03:43Z it was
11 µs behind the TF.

## Related units, not in this test

| Unit (bench name) | Maker / model | Bought | From | Item | Notes |
|---|---|---|---|---|---|
| LB "Mini Precision GPS Reference Clock" | Leo Bodnar Mini Precision GPS Reference Clock | 2021-06-30 | Leo Bodnar Electronics (UK) | £99.00 (≈ $143) | On channel 1 until 2026-12-10, then replaced by the TM4313; its USB stays connected for monitoring. Si5328-based synthesiser; USB HID. One order with the next item, a pulse generator and an IC-9700 reference injection board: £387.97 with £23.97 shipping, no VAT, $560.60 in all |
| LB "Precision GPS Reference Clock" (2021) | Leo Bodnar Precision GPS Reference Clock | 2021-06-30 | the same order | £150.00 (≈ $217) | BNC output, USB B; USB HID (1dd2:2210); not yet probed |
| BG7TBL OCXO distro 2018 | BG7TBL "10MHz distribution amplifier OCXO frequency standard, 8 port output" | 2019-07-24 | eBay, flyxy2015 (the same order as channel 7) | $104.17 ($98.96 after the 5 % discount) | A free-running OCXO standard, or a distribution amplifier for an external 10 MHz. 11.7-12.9 V, 12 W max; 8 BNC outputs, 1 V rms (13 dBm). In the office |
| ZED-F9T (x2) | SparkFun GNSS Timing Breakout, u-blox ZED-F9T | 2022-05-24 | SparkFun | $269.96 each | GNSS timing receivers, not disciplined oscillators: a PPS (adjustable) on SMA. Bought with two L1/L2 helical antennas ($90.95 each); order $790.39 |

One more receipt matches the search: a "Satellite Synchronous Clock Module IRIG-B ... GPS Taming
Clock NTP Module" (AliExpress, o-discovery Store, 2022-12-14, $178.00, $195.80 with GST). It was
bought the same day as the TF-GNSSDO-10. Jason has only one unit that can do NTP, the
TF-GNSSDO-10 on channel 11, so this one was probably never delivered, or someone else has it.
