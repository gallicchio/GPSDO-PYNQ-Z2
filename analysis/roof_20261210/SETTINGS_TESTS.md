# Settings tests on the roof

Jason allowed three settings changes on 2026-12-11, each to be put back when done:

- an LBE-1421 switched from PLL to FLL, then the other for just as long;
- the ZYT-Samsung put into holdover by command, then recovered;
- the TM-4's timing mode changed, then changed back.

He also asked that the analysis never mix data across a change, if the change makes a real
difference or a burp.

## The state before any change (2026-12-11 06:40Z)

- **The two LBE-1421s are set the same**, by everything their HID status report (0x4B) shows:
  - PLL mode (`fll_enabled False`);
  - OUT1 at 10 MHz, switched to PPS (`pps_enabled True`), and OUT2 at 10 MHz;
  - outputs on, both drives normal (`out1_power_low`/`out2_power_low False`).
  - Their NMEA shows the same receiver set-up: GPS only (`$GPGSV`), and an SBAS-corrected fix
    (GGA quality 2).
  - The report shows nothing about firmware versions or the loop's settings, so those can't be
    compared.
- **The TM-4 is already in Dynamic Timing Mode.** Every second it broadcasts `#57,0`, and in the
  manual (Message #57) 0 means Dynamic. It has run that way since before the roof run began.
  - The status line's `#64=4` is Message #64, the oscillator tuning mode: 4 is "fine adjust".
  - Why it was Dynamic: that is the factory default (the manual's set-up list), and on
    2026-08-28, during the RFSoC tests, Static was set briefly and reverted.
    `~/DroneSDR/GPSDO-comparison/RFSoC-MTS-GPSDO.md` §17.1 explains why. Plain Static freezes
    whatever position the unit holds, and the cart came indoors every night. Auto Survey avoids
    that: it measures the position first, where the antenna is.
  - **Jason, 2026-12-11: Auto Survey now, and Static for the roof week.** For storage: a student
    years from now will plug it in and let it settle, knowing nothing about surveys or serial
    ports. So it is stored in Auto Survey only if it re-surveys at every power-up; otherwise
    Dynamic (Static at the wrong position is the one bad choice). Whether a 24 h Dynamic test is
    worth running is for later.
  - **The manual offers no "survey at every power-up" mode.** Auto Survey ends by switching the
    unit to Static. The timing mode is kept in non-volatile memory, and the receiver's battery
    keeps the last position (about 30 days). Even a unit switched off mid-survey, if it comes back
    in Auto Survey, would survey once and then be Static at that user's position for the next.
  - **To find out whether the selection sticks:**
    1. When this survey ends (about 09:40Z): if `#57` turns 1, the stored selection itself
       became Static, so Auto Survey is one-shot.
    2. At the end-of-week cold start: power-cycle it without sending anything, then read `#57`.
    - **If it says 3:** it surveys at every power-up. Store it as it is.
    - **If it says 1:** send `#07,0` (Dynamic) before it is packed. A label on the unit could
      say how to survey it at a fixed site (`#07,3`, about 3 h).
- **The ZYT-Samsung:** Locked, TFOM 0-1, FFOM 0 ("PLL stabilized"), EFC about +50.5 %.

## The rule: no data mixed across a change

- **Each change splits the unit's record into segments.** The unit is analysed one segment at a
  time: untouched, then under test, then restored.
- **After each change, a settling window belongs to no segment.** It lasts at least 2 h, and
  longer if needed, until the unit's 15-minute frequency against the TF is back inside the spread
  of its untouched segment. The window is shown only as the transient itself (the burp).
- **The other units are not touched, but the references are.** The ZYT-Samsung (12) and the TM-4 (8) are
  two of the hat's references (11, 12, 8, 13). While either is under test, or settling, it leaves
  the reference list. The TF (11) is never changed.
  - **If the ZYT-Samsung is put into holdover (test 3; refused on 2026-12-16, see the Log), it is a free-running OCXO, not a GPS-locked reference, in that stretch.** `roof.py`
    still has it in REFS and OLD_REFS, and in GPSDO_REFS (8, 11, 12), the GPS-locked units whose
    median quadratic against the HP and the Rb removes those two's aging. Then a three-cornered hat
    that picks the ZYT-Samsung as a reference is a hat of three clocks, one of them free, which is
    still valid at short tau. But at long tau its drift enters, and the aging estimate rests on the
    median of the TM-4, the TF and a free oscillator. Read that stretch's long-tau hats and its HP and Rb
    curves with that in mind, or rerun it with the ZYT-Samsung out of the reference lists. Changing
    REFS changes `roof.py`'s cache key, so it means recomputing every chunk.
- **One test at a time.** No two units are under test at the same time, so there is always a
  control: during an LBE test, the other LBE is the same model on the same sky, untouched.
- `notes.txt` stamps every change, and `roof.py` will read the segments from this file's table.

## Schedule (UTC)

This gives the roof three untouched days first, as PAPER_PLAN.md's week 1 asks; the TM-4,
changed on the first morning, is the exception. Times may move
to fit Jason's roof visits, but the antenna-off holdover pairs should not include the unit under
test that day.

| Test | Starts | Restored | Length | Notes |
|---|---|---|---|---|
| Untouched | 2026-12-10 23:40 | | 72 h | every unit locked; the paper's main 13-unit record |
| LBE drone (3) in FLL | 2026-12-14 00:00 | 2026-12-15 00:00 | 24 h | the cart (5) stays in PLL as the control |
| LBE cart (5) in FLL | 2026-12-15 01:00 | 2026-12-16 01:00 | 24 h | the drone (3) back in PLL; the 1 h gap keeps the two transients apart |
| ZYT-Samsung (12) in holdover | 2026-12-16 02:00 | 2026-12-16 14:00 | 12 h | the night's cooling (18:00-06:00 local); then the recovery. **Not done:** both forms of the command got `"Undefined Header"` (Log, 2026-12-16 02:00Z); the unit stayed locked |
| TM-4 (8) to Static for the roof week | 2026-12-11 06:53 | end of the week: stored in Auto Survey only if it re-surveys at every power-up, else Dynamic | | Auto Survey (~2.8 h), then Static by itself. The TM-4's record splits here: Dynamic before, Static from 2 h after the switch. It leaves the hat's references until then. A 24 h Dynamic test may come later. |

24 h windows let each LBE see a whole day's temperature cycle. Windows of the same length, at the
same time of day, keep the two LBEs comparable.

**The LBE-1421 tests' outcome (2026-12-16; `analysis/README.md`, stretches c and d):** Dec 14 and Dec 15 were
equally warm, so each unit's FLL day is compared with its own PLL day. FLL is better below 25 s for both (the
drone by up to 3.2 times at 10-18 s, the cart by up to 1.7 times at 3-6 s). Beyond, PLL is never better by more
than 1.17 times, and FLL by no more than 1.35 times, less than one unit in one mode moves from day to day (up
to 1.44 times). The headline plot (`headline.py`, BEST) takes both in FLL. Both units are back in PLL, as they
came.

## Extra NMEA messages (2026-12-11 07:15Z)

Jason asked for any helpful NMEA messages the units can give, with a before-and-after check of
the 10 MHz. All are text, sent like the TM-4's command, and held in RAM only: a power cycle
undoes them.

- **TM4313 (1), a CASIC receiver:** GLL and VTG off (RMC and GGA carry the same), GST on.
  - The gain: its 9600-baud port averaged 82 % full and skipped whole seconds (3576-3597 GGA an
    hour). Now it has room.
  - Undo: `$PCAS03,1,1,1,1,1,1,1,1,0,0,,,0,0,,,,0*32`.
- **BG7TBL green+silver (7), a u-blox:** GST (the receiver's own position-error estimate) and
  GRS (each satellite's range residual) on, through `$PUBX,40`.
  - `$PUBX,40` is a text command, so no binary bytes enter the stream its own processor may read.
  - Undo: `$PUBX,40,GST,0,0,0,0,0,0*5B`, `$PUBX,40,GRS,0,0,0,0,0,0*5D`.
- **Not changed:**
  - The LBE-1421s: their NMEA passes through Leo Bodnar's own processor, and the PLL/FLL tests
    are coming.
  - The TM-4, the ZYT-Samsung and the TF: no NMEA on their ports.
  - UBX TIM-TP, the u-blox PPS's sawtooth correction, would be the most useful binary message
    for the paper. It puts binary bytes in the BG7TBL's stream, so it waits for Jason.
- **Result (2026-12-11 10:00Z, `nmea_check.py` → `nmea_check.txt`, `fig10_nmea_check.png`):**
  - BG7TBL g+s: no change: ADEV after/before 1.00 / 1.04 / 1.02 / 0.87 at 0.01 / 0.1 / 1 / 10 s, like the controls (0.78-1.13); GGA 7200 of 7200 both. Its messages stay on.
  - TM4313: its noise unchanged, but two on-the-hour events (09:00, 10:00Z), its only ones since lock. Undone at 10:14:35Z, then a third event at 10:43Z with the original messages: the messages were not the cause (log below).
- **The check:** units 1 and 7, 05:15-07:15Z against 07:17-09:17Z, each against the TF:
  - frequency and time error;
  - short-tau ADEV;
  - PPS;
  - GGA once a second.

  The untouched units are the control. If anything moved, the undo goes out and the stretch
  becomes its own segment.

## How each change is sent

Everything goes through `gateware/board/pynq_ssh.sh`. Each change also gets a
`gpsdo_note.sh` line, with the command and the reply.

- **LBE-1421, PLL/FLL:**

      sudo env LB_KEEP_DETACHED=1 python3 ~/gpsdo-dmtd/lb/lb_usb.py --serial <SN> --pll-mode fll|pll

  - The serials: 0C7BB80E50E2 is the drone and 0C7BB8100134 the cart.
  - `lb_read` opens the units every 20 s. If it holds one, the command fails "busy", so it is
    retried a few seconds later.
  - The result is checked in `lb_status.txt` (`fll_enabled`).
  - The opcode (0x0B) has no "temporary" form and may be kept in flash. Each unit is put back to
    PLL explicitly. The setting is read again after any power cycle.
  - A transient timer on the PYNQ sends PLL again an hour after each restore. That is harmless
    if the unit is already in PLL, and it covers a dropped tunnel.
- **ZYT-Samsung, holdover:**
  - `SYNChronization:HOLDover:INITiate`, then `SYNChronization:HOLDover:RECovery:INITiate`.
    These are the mnemonics from the unit's own `HELP` (`zyt-gpsdo-samsung-control.py`).
  - They are written to its port from a second, write-only handle. The serial logger keeps its
    own handle and records the reply (`"Command Complete"`) with everything else.
  - Typed commands interleave cleanly with the box's 4 s status loop (tested when the script was
    written).
  - The holdover and recovery show in the loop's own `SYNC:FFOM?`, `SYNC:TFOM?`, `LED:GPSL?` and
    EFC readings.
- **TM-4, timing mode:**
  - `#07,3` starts Auto Survey: 10,000 positions averaged, about 3 h, and then the unit
    switches itself to Static.
  - `#07,0` restores Dynamic. Each is acknowledged by `#50,1`; check `#57` afterwards.
  - Both are written to its port the same way as the ZYT-Samsung's, so the logger records the
    acknowledgement.
  - Everything the TM-4 is told goes to its NVRAM. Auto Survey overwrites the stored position
    with the roof's, and the position it held before is lost.
  - **Once it is moved, it holds the roof's position.** At any new antenna site, run Auto Survey
    again (`#07,3`) before trusting its time. Each metre of position error is up to about 3.3 ns
    of time error. Frequency suffers less, but still some, because the error changes as the
    satellites move. Without GPS (the basement), it makes no difference.

## Log

| UTC | Unit | Change | Reply / check |
|---|---|---|---|
| 2026-12-11 06:52:57 | TM-4 (8) | `#07,3`, Auto Survey | `#50,1` at 06:52:57.853; `#57` 0 → 3 at 06:52:59.4. Still Time Valid (`#61,1`), phase lock (`#80,9`), no alarms (`#65,0,0,0`). |
| 2026-12-11 07:15:07 | TM4313 (1), BG7TBL g+s (7) | read-only queries: `$PCAS06,0*1B`, `$PUBX,00*33` | `SW=URANUS5,V5.3.0.0` (CASIC); a `$PUBX,00` position (u-blox): both ports reach their receivers |
| 2026-12-11 07:15:38 | TM4313 (1) | `$PCAS03,1,0,1,1,1,0,1,1*02`: GLL and VTG off (its 9600 port was ~82 % full and dropped epochs) | GLL and VTG gone, GGA every second |
| 2026-12-11 07:15:39 | BG7TBL g+s (7) | `$PUBX,40,GST,0,1,0,0,0,0*5A`, `$PUBX,40,GRS,0,1,0,0,0,0*5C`: GST and GRS on | both appear, once a second |
| 2026-12-11 07:15:57 | TM4313 (1) | `$PCAS03,,,,,,,,,,,,,1*1F` | ignored |
| 2026-12-11 07:16:14 | TM4313 (1) | `$PCAS03,1,0,1,1,1,0,1,1,0,0,,,0,1,,,,0*33`: GST on (field 14) | `$GNGST` once a second, nothing else changed |
| 2026-12-11 07:21:24 | TM4313 (1), BG7TBL g+s (7), TF (11) | read-only identity queries: `$PCAS06,1*1A`; the UBX MON-VER poll `B5 62 0A 04 00 00 0E 34` (8 binary bytes, once); `product`, `fw` | `HW=ATGM332D`; u-blox 7, firmware 1.00 (59842), protocol 14.00; TF-GNSSDO-10, firmware 1.0.4. The BG7's NMEA went on without a gap. The before/after check covers this poll too |
| 2026-12-11 07:33:26 | BG7TBL g+s (7) | read-only UBX polls: CFG-PRT, RATE, NAV5, TP5, GNSS, SBAS, ANT, RXM, NAVX5, MON-TXBUF | all answered and ACKed (decoded in GPSDO_UNITS.md). TX buffer 8-9 %, no errors |
| 2026-12-11 07:34:01 | BG7TBL g+s (7) | `$PUBX,40,GRS,0,0,0,0,0,0*5D` (GRS off: NAV-SVINFO carries the same residuals); UBX CFG-MSG on UART1: TIM-TP and NAV-CLOCK every second, NAV-SVINFO, MON-HW and MON-TXBUF every 10 s (RAM only) | five ACK-ACKs; every frame type at its rate, no checksum failures. The port carries 663 of 960 bytes/s, as before; all NMEA still every second. Undo: the same CFG-MSG frames with rate 0, and `$PUBX,40,GRS,0,1,0,0,0,0*5C` |
| 2026-12-11 07:37:44 | LB Mini (no channel) | `lbmini_ubx_log.py` started on the PYNQ: it asks for the Mini's UBX stream as the vendor's program does (NAV-SAT and NAV-CLOCK every 20 solutions, NAV-PVT every 10) and logs it to `lbmini/`. `lb_read.py` now skips a unit it cannot open (the Mini) | stream logged; the LBE-1421s are still read every 20 s. The Mini's firmware rewrites its own CFG-TP5 when the stream starts (an ACK-ACK); it is not measured on any channel |
| 2026-12-11 07:43:36 | LB Mini | logger paused 07:43:32-07:43:45; read-only UBX polls MON-VER, CFG-TMODE2, CFG-TMODE3, TIM-SVIN, CFG-NAV5, CFG-TP5, CFG-GNSS | u-blox M8, SPG 3.01. TMODE2 and TMODE3 NAKed, TIM-SVIN unanswered: no timing mode. dynModel 1 (undocumented), timepulse 97.6 kHz |
| 2026-12-11 09:39:39 | TM-4 (8) | nothing sent: the Auto Survey ended by itself | `#57` 3 → 1 (Static) at 09:39:39.417, 10,001.6 s after `#07,3`: the manual's 10,000 positions. Still `#61,1`, `#80,9`, `#65,0,0,0`. Held position (`#76`): 3406.3947 N, 11742.7183 W, 368.7 m; 0.66 m from the ZYT-Samsung's survey horizontally, 5.5 m high (its Dynamic mean was 1.6 m off and 13 m high). `#76` now reports fix flag 0, 0 satellites, HDOP 0. The TM-4 rejoins REFS from 11:40Z, 2 h after Static |
| 2026-12-11 10:14:35 | TM4313 (1) | **undo**: `$PCAS03,1,1,1,1,1,1,1,1,0,0,,,0,0,,,,0*32` (GLL and VTG back, GST off: as it came) | GLL and VTG back, GST gone. Why: after 8.5 locked hours with no event, the TM4313 had two after the 07:16Z change, both on the hour. **09:00:00Z**: its receiver's NMEA stalled 1.8-2.6 s and lost two epochs (the BG7's, read by the same logger, stayed on time), and its 10 MHz was kicked: +0.20, -1.13, +0.68, +0.23 ppb in four chunks, net phase back within a few ns. **10:00Z**: its PPS stopped for about 95 s (chunks 673-674: 625 and 600 PPS rows, against 660-671) and its 10 MHz swung -52.5, +33.1, +4.6, +0.6, -1.5 ppb in five chunks (about 3 µs of phase out and back), settling within ±0.1 ppb by 10:05Z, while its GGA kept fix 1 with 15 satellites and arrived on time. 07:00Z and 08:00Z were clean. The 10 MHz check (`nmea_check.txt`) shows no change in its noise otherwise: ADEV 1 s 7.6-8.4e-12 and 10 s 2e-11 in every half-hour but 09:00-09:30. Whether GST (a per-second error statistic the receiver must compute) caused the stalls is not proven: the hours after the undo will tell. **TM4313 data 07:15:38-10:14:35Z is its own segment** |
| 2026-12-11 10:43 | TM4313 (1) | nothing sent | **A third event, with the original messages:** chunks 716-718 (to 10:45:38Z): beat edges +7, +21, -17 against the others, PPS rows 600 and 626; GGA fix 1, 15-16 satellites, position steady, after a 3.5 s output stall at 10:43:05-17. **So the extra messages were not the cause.** The receiver's 1.5-5 s output stalls are not new either: many an hour all night since 23:11Z (up to 20 an hour 00-03Z) with no oscillator event. What is new from 09:00Z is the oscillator's response (09:00, 10:00, 10:43). Cause not known; the TM4313 stays as it came, and its events are marked in the data |
| 2026-12-14 00:00:00.249 | LBE-1421 drone (3) | **test 1 starts**: PLL → FLL. `sudo env LB_KEEP_DETACHED=1 python3 ~/gpsdo-dmtd/lb/lb_usb.py --serial 0C7BB80E50E2 --pll-mode fll` (first try, reply by 00:00:08Z) | `FLL mode: True`; PLL locked, GPS locked, antenna OK; outputs as before (OUT1 PPS, OUT2 10 MHz, normal drive). `lb_status.txt` at 00:00:17Z: drone `fll_enabled True`, cart (5) `fll_enabled False`. The cart is the control and was not touched. **Stretch b ends and stretch c begins here.** The restore is armed on the PYNQ itself (`lb_restore_pll.sh`, transient timers `lb-drone-pll-restore` at 2026-12-15 00:00:00Z and `lb-drone-pll-backstop` at 00:30Z, logging to `lb_restore_log.txt`), so it does not depend on the tunnel |
| 2026-12-14 00:00:10-00:00:50 | LBE-1421 drone (3) | nothing sent: the switch's transient, found in the 10 s phase (`roof_c.json`, pairs 3-11 and 3-12 alike) | **PLL → FLL stepped the drone's phase by +2.31 µs:** +1932, +320, +47 and +7 ns in successive 10 s points, about +190 ppb for the first 10 s, then its normal few ns. The cart and every other pair show nothing. So the switch is a burp, and stretch c starts at 00:02Z, after it (`update_roof.py`). Stretch d starts at 01:02Z Dec 15, two minutes after the cart's switch, for the same reason. The restore to PLL will likely step too: the hour between c and d covers it |
| 2026-12-15 00:00:04.832 | LBE-1421 drone (3) | **test 1 ends**: FLL → PLL, sent by the PYNQ's own timer `lb-drone-pll-restore` (`lb_restore_pll.sh 0C7BB80E50E2`, which runs `lb_usb.py --serial 0C7BB80E50E2 --pll-mode pll`), first try | `FLL mode: False (False = PLL mode)`; PLL locked, GPS locked, antenna OK; OUT1 PPS, OUT2 10 MHz, normal drive (`lb_restore_log.txt`). `lb_status.txt` at 00:00:17Z: drone `fll_enabled False`, cart (5) `fll_enabled False`. The timer is gone from `systemctl list-timers`; the backstop `lb-drone-pll-backstop` stays armed for 00:30Z and will send PLL once more, inside the hour between stretches c and d. **Stretch c ends here (24.0 h of the drone in FLL)** |
| 2026-12-15 00:30:04.028 | LBE-1421 drone (3) | the backstop `lb-drone-pll-backstop` sent PLL once more (`lb_restore_pll.sh 0C7BB80E50E2`), first try | `FLL mode: False`, PLL locked. No `lb-` timers left. Inside the hour between stretches c and d |
| 2026-12-15 01:00:00.039 | LBE-1421 cart (5) | **test 2 starts**: PLL → FLL. `sudo env LB_KEEP_DETACHED=1 python3 ~/gpsdo-dmtd/lb/lb_usb.py --serial 0C7BB8100134 --pll-mode fll`, first try; the wait for 01:00:00Z ran on the PYNQ, so ssh's connect time did not delay it | Reply by 01:00:04.867Z: `FLL mode: True`; PLL locked, GPS locked, antenna OK; OUT1 PPS, OUT2 10 MHz, normal drive. `lb_status.txt` at 01:00:03Z: cart `fll_enabled True`, drone (3) `fll_enabled False`. The drone, back in PLL, is the control. The restore is armed on the PYNQ: transient timers `lb-cart-pll-restore` at 2026-12-16 01:00:00 UTC and `lb-cart-pll-backstop` at 01:30 UTC, both running `lb_restore_pll.sh 0C7BB8100134` (in `systemctl list-timers`). **Stretch d runs from 01:02Z** (`update_roof.py`), two minutes after the switch |
| 2026-12-15 00:00-01:12 | LBE-1421 drone (3), cart (5) | nothing sent: each change's transient, in the 10 s phase (`roof.py` on 23:30Z-01:08Z and 00:45Z-01:12Z, pairs 3-11, 3-12, 5-11, 5-12) | **The drone's FLL → PLL (00:00:04Z) barely moved it:** one +8.2 ns step in the 10 s point holding the command (the pair's rms step before: 0.9 ns), then about +10 ns of wander over a minute, partly back, net +6 to +7 ns after 2 min; 3-11 and 3-12 alike, so it is the drone's. That is 300 times smaller than its PLL → FLL burp (+2.31 µs). **The backstop's second PLL at 00:30:04Z: nothing** (steps within the pair's 1.6 ns rms). **The cart's PLL → FLL (01:00:00Z) stepped it like the drone's, but more and slower:** +535, +2345, +572, +87, +16 and +7 ns in successive 10 s points, +3.59 µs in all; 5-11 and 5-12 agree to 0.1 ns, and the drone (3-11) shows nothing. Its last +0.38 ppb (+3.8 ns per 10 s) ended by +120 s; from 01:02Z its steps (−0.5, −1.1, −3.8, +1.1, +1.2 ns per 10 s in 2 min windows) are the cart's usual ±0.5 ppb minute-to-minute wander, seen in PLL too. So stretch d keeps its 01:02Z start. Both LBEs step their phase by microseconds going into FLL and by nanoseconds coming out |
| 2026-12-16 01:00:07.106 | LBE-1421 cart (5) | **test 2 ends**: FLL → PLL, sent by the PYNQ's own timer `lb-cart-pll-restore` (started 01:00:01.906Z; `lb_restore_pll.sh 0C7BB8100134`, which runs `lb_usb.py --serial 0C7BB8100134 --pll-mode pll`), first try | `FLL mode: False (False = PLL mode)`; PLL locked, GPS locked, antenna OK; OUT1 PPS, OUT2 10 MHz, normal drive (`lb_restore_log.txt`). `lb_status.txt` at 01:00:17Z: cart `fll_enabled False`, drone (3) `fll_enabled False`. The timer is gone from `systemctl list-timers`; the backstop `lb-cart-pll-backstop` stays armed for 01:30Z, inside the hour between stretches d and e. **Stretch d ends here (24.0 h of the cart in FLL)**. Both LBE-1421s are back as they came |
| 2026-12-16 01:30:05.488 | LBE-1421 cart (5) | the backstop `lb-cart-pll-backstop` sent PLL once more (`lb_restore_pll.sh 0C7BB8100134`), first try | `FLL mode: False`, PLL locked, GPS locked. No `lb-` timers left. **No step**: the 10 s points from 01:30:00Z move +0.1 to +1.2 ns (5-11 and 5-12 alike), inside the cart's 3.6 ns rms of the 5 min before. Inside the hour between stretches d and e |
| 2026-12-16 00:59-01:15 | LBE-1421 cart (5), drone (3) | nothing sent: the restore's transient, in the 10 s phase (`roof.py` chunks 7258-7282, pairs 5-11, 5-12, 3-11; then the phase joined chunk to chunk over each whole test, chunks 4340-5860 and 5840-7290) | **The cart's FLL → PLL stepped it +4.24 µs, unlike the drone's +8 ns:** +425, +2822, +810, +122 and +19 ns in successive 10 s points from 01:00:05Z (the rms step before: 0.9 ns), settled by 01:00:50Z; 5-11 and 5-12 agree to 2 ns, and the drone (3-11) shows nothing. **Over each whole test**, against the TF, from just before its switch into FLL: the cart +3.60 µs going in, −0.72 µs of walk in its 24 h of FLL, +4.24 µs coming out, settled at +7.13 µs (71 cycles of 100 ns, and about +30 ns). The drone: +2.25 µs going in, +0.82 µs of walk, +17 ns coming out, settled at +3.09 µs (31 cycles, and −8 ns). So in PLL each LBE-1421 puts its 10 MHz back in phase with its PPS only modulo one cycle, as the TM4313 does at its loop jumps (GPSDO_QUIRKS.md): the drone came back to the nearest cycle, the cart slewed 42 cycles to reach one. Its PPS, read at 100 ns, stayed on the ZYT-Samsung's through both tests. Someone counting 10 MHz cycles for time sees a lasting 7.1 µs step on the cart and 3.1 µs on the drone; someone using the PPS sees none. The restore is inside the hour between stretches d and e |
| 2026-12-16 02:00:03.686 | ZYT-Samsung (12) | **test 3, refused**: `SYNChronization:HOLDover:INITiate\r\n` (35 bytes) written from a second, write-only handle to `/dev/serial/by-id/usb-FTDI_FT232R_USB_UART_A94TF93B-if00-port0` by `lb/zyt_send.py` (logged in `zyt_holdover_log.txt`); the wait for 02:00:00Z ran on the PYNQ, and sudo and Python's start took the other 3.7 s | Echo at 02:00:03.826Z, then `"Undefined Header"`, recorded by the serial logger (`zyt_samsung_bnc_20261216T02.log`). The unit did not enter holdover |
| 2026-12-16 02:00:35.963 | ZYT-Samsung (12) | the short form, once, as planned: `SYNC:HOLD:INIT\r\n` (16 bytes), the same way | Echo at 02:00:36.033Z, then `"Undefined Header"`. **Stopped there; no other command was tried.** At 02:01Z the loop still reads `LED:GPSL?` Locked, `SYNC:TFOM?` less than 1 nsec, `SYNC:FFOM?` PLL stabilized, `DIAG:ROSC:EFC:REL?` +5.063E+1 (+5.062E+1 at 00:45Z): unchanged. Its 10 s phase shows nothing either: steps of −0.3 to +0.2 ns in 12-11 and 8-12 across 01:59:30-02:02Z (rms 0.1-0.2 ns before), so stretch e (`update_roof.py`) runs on from 01:02Z, every unit as it came. The mnemonics come from `zyt-gpsdo-samsung-control.py`, which says its commands are copied from the unit's `HELP`, but its holdover options had never been sent to it, and no saved HELP listing shows them. The recovery timer was not armed (there is nothing to recover from). **Test 3 has not happened**: Jason to decide (the unit's own `HELP` listing, a read-only command, would show its real mnemonics) |
| 2026-12-16 04:02:04-04:03:46 | ZYT-Samsung (12) | read-only, Jason asked ("send HELP and try to figure that out"): `HELP`, then 13 queries, each ending in `?`, the same write-only way (`zyt_holdover_log.txt`) | **HELP lists `SYNChronization:HOLDover:INITiate` and `SYNChronization:HOLDover:RECovery:INITiate` word for word, yet the unit refuses them.** Not a syntax problem: `SYNChronization:TFOMerit?`, `SYNCHRONIZATION:TFOMERIT?` and `SYNC:TFOM?` all answer (less than 1 nsec). Another listed command, `OUTPut:ACTive:HOLDover:DURation:THReshold?`, is refused too. So firmware 1.0.0.2-02 lists commands it does not implement. Its state: `SYNChronization:REFerence:ENABLE?` GPS,EXT; `REFerence:TYPE?` GPS; `DIAGnostic:REFerence:SELect?` GPS; `DIAGnostic:MODE:ID?` EXT(WCDMA); `OUTPut:MODE?` EXT; `DIAGnostic:LOOP?` OCXO +2.138E-7, EXT Unavailable; `DIAGnostic:HOLDover:DELay?` 3600; `PULLINRANGE?` 30 ppb; `DIAGnostic:ROSCillator:EFControl:DATA?` +2.290E-8. Nothing changed. Ways to force a holdover that remain, untried: `SYNChronization:REFerence:DISABLE GPS` (restore: `...:ENABLE GPS`), a fixed EFC by `DIAGnostic:ROSCillator:EFControl:DATA <value>` (restore: `... GPS`; a free run, not the unit's holdover), or its antenna unplugged on a roof visit |
| 2026-12-21 07:27:41 | TM-4 (8) | the takedown: power-cycled 07:26:32-07:27:05Z with nothing sent, it came back `#57,1` (Static, stored). Then `#07,0` (Dynamic), Jason's OK | `#50,1` at 07:27:41.213; `#57` 1 → 0 at 07:27:43.7. Back as it came. |
