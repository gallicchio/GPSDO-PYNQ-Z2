# Rev C: which FPGA and which computer?

Written 2026-12-12, during the roof run. The question is whether rev C should go on plugging into
the PYNQ-Z2, or carry its own ECP5 (as on [ECP5-2ADC-2DAC](https://github.com/gallicchio/ECP5-2ADC-2DAC)),
if other people (time nuts, other labs) are to buy or build it. The short answers come first, then
the numbers behind them. [`REVC_NOTES.md`](REVC_NOTES.md) has rev B's bring-up findings, which
rev C should fix whatever the platform.

## The short answers

1. **The measurement does not need a Zynq.**
   - The board does the mixing in discrete flip-flops. The FPGA only timestamps ~1234 Hz beats in
     helper cycles.
   - On the Zynq-7020 the core uses 5 % of the logic and a FIFO. It produces ~150 kB/s for 13 units.
   - Everything the Zynq's Linux does in this campaign could run on the computer that already
     keeps the data (bell).
2. **For a board other people use, put an ECP5 on it, and let a PC or a Raspberry Pi be the
   computer.**
   - The board would be a USB instrument: an FT2232H for loading the FPGA and streaming events, as
     on the ECP5 board, and optionally Ethernet.
   - The software would be a Python package that runs on the host.
   - Buyers then need one board and a cable, instead of a PYNQ-Z2, an SD image and a front end.
   - The tools are open, so anyone can rebuild the gateware without Vivado.
3. **Channels: 16 for a bench box, 32 for a 1U rack unit.**
   - The ECP5-25F's 197 pins would allow ~60-80 channels, each with its own PPS input.
   - Its logic would allow more than that.
   - The real limits are connectors, panel width, helper fan-out, power and crosstalk.
4. **Software gets a little harder in the FPGA and easier on the computer.**
   - **Harder:** the gateware must be ported, and the ILA is replaced by LiteScope.
   - **Easier:** recording becomes one Python process on an ordinary computer, with no SD card,
     no PYNQ image, no `boot.py` loading base.bit, and no MMIO stalls.
   - **Long runs like this one:** they would work the same way, with the recorder on bell.
5. **If it stays a Zynq, it should not stay on the PYNQ-Z2's Pi header.**
   - The header is full: all 28 of its I/O pins are in use.
   - The PYNQ-Z2 comes from a single vendor and is sold as an academic board.
   - A Zynq module (Kria K26, or a Zynq-7000 module) on your own carrier would be the way to stay
     with a Zynq.
6. **Not now.** Finish the campaign and the paper on rev B and the PYNQ.
   - The ECP5 port can be proven before any rev C layout, on hardware you already have.
   - Rev B was laid out to be electrically compatible with the Icepi Zero, an LFE5U-25F board
     shaped like a Pi Zero (`docs/DESIGN_LOG.md`, section 13). Its helper pin 18 is a primary
     clock input there.
   - So rev B plus an Icepi Zero is already an all-ECP5 system with a PC as the host, once the
     gateware is ported (last section).

## 1. What the FPGA actually does

- **The mixing happens on the board.**
  - Each 10 MHz input is squared (74LVC2GU04), then sampled by a 74LVC1G80 flip-flop clocked by
    the 10.0012344 MHz helper (Si5351C, fanned out by two LMK1C1108s).
  - The FPGA sees thirteen ~1234 Hz beats and twelve PPS inputs.
- **The FPGA counts helper cycles.** One count is 12.3425 ps of phase at 10 MHz.
  - The core (`gateware/rtl/dmtd_capture.v`, v1.2) has one 32-bit counter and an edge detector
    for each input.
  - It writes an event FIFO: each event is a time and a mask of the inputs that rose in that
    cycle, plus a heartbeat and a sequence number.
- **Size on the Zynq-7020:**
  - 2,810 LUTs (5 %);
  - 9,509 flip-flops (9 %, mostly the AXI interconnect and the registers);
  - 64 of 140 block RAMs, for a 1.7 s FIFO.
- **Data:** ~19,000 events/s at 8 bytes each, ~150 kB/s for 13 units. The recorder's
  bzip2-compressed chunks come to ~0.5 GB/day.
- **What is timing-critical:** the edges that matter are made on the board.
  - The FPGA only has to sample each beat in the same helper cycle in every build.
  - Today that takes placement locks (`capture_lock.tcl`, because the first flip-flops sit in
    fabric slices).

So any FPGA with ~30 inputs and one clock-capable pin can do the job. The ECP5-25F has about ten
times the logic needed, and even the 12F would do.

## 2. What the PYNQ gives this campaign, and what it costs

| Need | PYNQ-Z2 today | ECP5 on the board, PC or Pi as host |
|---|---|---|
| Registers from Python | pynq MMIO. `mmio.read` took 18 µs and lost transitions, so `week_record.py` indexes `mmio.array` directly | LiteX's UARTBone or Etherbone `RemoteClient` from host Python. The ECP5 board's `bringup.bit` already has a register bus over the FT2232H's serial port |
| Draining the events | a Python loop on the ARM. 2-10 ms stalls lost 2-5 % of timestamps until the v1.2 FIFO; the FIFO still overflowed in 26 of 14,793 roof chunks, most likely when the SD card stalled ([`GPSDO_QUIRKS.md`](GPSDO_QUIRKS.md)) | the FPGA streams the FIFO over USB or Ethernet with no CPU in the path. The host has large buffers, and the ECP5 board's 32 MB SDRAM would hold ~3.5 min at 13 units |
| Storage | SD card, then rsync to bell | written straight to bell's disk; no sync step |
| Loading a bitstream remotely | SSH, then load an overlay. `boot.py` loads base.bit at every boot, and loading during that hung the bus | `openFPGALoader` over the FT2232H's JTAG from the host; or SPI flash with a golden fallback image (ECP5 multiboot), written over the register bridge; or a Pi loading it over slave SPI at each boot |
| Slow control (Si5351C, heater DAC, thermometers) | Python drivers over the PS's I2C | the same drivers, through the bridge to an I2C master in the FPGA |
| Debugging inside the FPGA | Vivado ILA | LiteScope; simulation as now (the 69-check testbench carries over) |
| Tools | Vivado (free for the 7020, but a very large install), plus the PYNQ image | Yosys, nextpnr, Project Trellis: all open and small. The ECP5 board already builds with them |
| What a buyer needs | a PYNQ-Z2, an SD card with the right PYNQ version, then the front end | one board, a USB cable and `pip install` |

**What would really get less convenient:**
- **The host must be up to record.** bell already is. An on-board SDRAM buffer would cover
  reboots of a few minutes.
- **No shell next to the hardware.** Ad hoc I2C probing goes through the bridge from the host, not
  from a terminal on the board.
- **A port of the gateware.**
  - `dmtd_capture.v` is plain Verilog except for `xpm_fifo_async` (Xilinx) and AXI4-Lite. Those
    become an asynchronous FIFO in ECP5 block RAM and a Wishbone/CSR interface.
  - The driver's constants still come from `gen/design.py`.
- **Capture determinism needs a new answer.** Put the first synchroniser in the ECP5's I/O
  register (the PIO input flop), so the pad-to-flop delay is fixed by the silicon, not by
  placement.
  - This would be worth doing on a Zynq too (`IOB TRUE`), and would retire `capture_lock.tcl`.
- **Linux on the FPGA is possible but not worth it here.** The ECP5 board's VexRiscv boots
  Linux 6.12, but at 50 MHz with 32 MB. Use it only if a box with no host is a hard requirement.

## 3. How many channels an ECP5 board could measure

**Pins** (LFE5U-25F-6BG256C, as on the ECP5 board: 197 user I/O):

| Use | Pins |
|---|---|
| helper clock in (a primary clock pin) | 1 |
| FT2232H: JTAG (dedicated pins), plus serial (2) or synchronous FIFO (~14) | 2-14 |
| Ethernet RGMII and MDIO (optional) | ~14 |
| 16-bit SDRAM for a deep buffer (optional) | ~39 |
| I2C, 1-Wire, heater, LEDs, spare | ~10 |
| **left for channels, at 2 each (beat and PPS)** | **~120-160, so 60-80 channels** |

**Logic and memory** don't limit it. A channel is one synchroniser and an edge detector, and the
event mask just gets wider.

**Data rate:**
- 32 units give ~40-45 k events/s. With a 128-bit event (time, 32-bit beat mask, 32-bit PPS mask,
  sequence), that is ~0.7 MB/s.
- The FT2232H's synchronous FIFO or Ethernet carries that easily. A 12 Mbaud serial port stops
  at about 16 units.

**The real limits:**
- **Connectors.** Rev B carries 27 SMA jacks on 207 x 180 mm. A 1U 19-inch front panel takes
  ~30-35 SMA in a row. PPS on every channel doubles the count, so put the PPS inputs on a second
  row, on the back, or on a multi-pin connector.
- **Helper fan-out.** One LMK1C1108 serves 8 channels. On rev B, pairs across the two buffers were
  as good as pairs within one (TDEV 0.23-0.29 ps at 1 s).
- **Power.** Rev B draws ~0.3-0.4 A at 5 V for 13 channels, so 32 channels would need ~1 A, plus
  the heater (0.48 A at 12 V).
- **Crosstalk.** Rev B saw none above ~0.2 ps. Denser channels must be measured again.
- **What people need.** A three-cornered hat needs 3 clocks. Most time nuts compare 2-8; labs and
  campaigns like this one 10-30.

**A suggestion:** an 8-channel front-end slice (one LMK1C1108, eight inputs with their PPS) as the
unit of layout. 8, 16 and 32 channels would then be the same design, repeated.

## 4. If it stays a Zynq: is the PYNQ-Z2's Pi header still the way?

For your own lab, the campaign proves it works. For a board other people use, no:

- **The header is full.** Its 28 I/O pins are the helper clock, I2C, 13 beats and 12 PPS
  (`gen/design.py`); unit 13 has no PPS input.
  - Growing means the Arduino and Pmod headers, and cables between boards.
  - Only header pins 18 and 26 are clock inputs on both the PYNQ-Z2 and the Icepi Zero. Pin 31
    is clock-capable on the PYNQ-Z2 only.
- **The PYNQ-Z2 comes from one vendor and is sold for teaching.** Its availability over years is
  not something to build a product on.
- **Buyers would have to set it up.** They must buy, image and configure a second board (PYNQ
  version, `boot.py`, base.bit) before yours works.
- **Rebuilding needs Vivado.**

| | PYNQ-Z2 header (now) | Zynq-7000 module on your carrier | Kria K26 on your carrier | ECP5 on your board, PC or Pi as host |
|---|---|---|---|---|
| channels by pins | 13 (12 with PPS) | ~100 | 100+ | 60-80 |
| Linux next to the FPGA | yes (PYNQ) | yes, but porting PYNQ or PetaLinux is work | yes (Ubuntu; PYNQ is ported to Kria) | no: on the host |
| buyer's setup | buy and image a PYNQ-Z2 | none beyond the board | none beyond the board | a USB cable and a Python package |
| tools | Vivado | Vivado | Vivado | open |
| cost | PYNQ-Z2 plus the front end | module plus carrier | the most | the least |
| new design work | none | the carrier, to the module's connector | the carrier (high-density connectors) | the gateware port; the ECP5 board's design is already done |

**If Linux next to the FPGA is a must**, there is a middle way: an ECP5 on the board and a
Raspberry Pi as the computer. The Pi connects over USB, or over SPI through a 40-pin header on
your board.
- The Pi loads the FPGA at every boot, so remote reflashing is copying a file.
- The Pi is the most available Linux board there is, and time nuts already run them for NTP and
  PPS.

## 5. Ideas for rev C, beyond the platform

- **Rev B's own findings** ([`REVC_NOTES.md`](REVC_NOTES.md)):
  - C1: SMA or MMCX for the taps, not U.FL.
  - C2: terminal plugs on the BOM.
  - C6 and C7: input-connector joints; channels that fail as the room cools.
  - C8: an AM-to-PM fix, i.e. a threshold crossing that does not depend on the input swing (a
    comparator against the signal's own mean, or a limiting amplifier).
- **PPS on every channel** (rev B has 12 of 13).
- **Gateware fixes:** deglitch in the FPGA, report each channel's parity lock, and put the capture
  flops in the I/O registers.
- **Other nominal frequencies.** The Si5351C helper is programmable, so 5 MHz inputs need only a
  new helper setting. Anything far from 5-10 MHz needs a front end of its own.
- **Try dropping the 74LVC1G80.**
  - Sample the squared inputs directly in the ECP5's I/O flip-flops, clocked by the helper (the
    way White Rabbit's DDMTD does it).
  - Measure first on the ECP5 board's SMA clock input. Keep the discrete flip-flop unless the FPGA
    matches rev B's ~5 ps a transition and 2.8e-12 at 1 s.
- **A null channel and a reference split on the board**, as rev B's unit 13.
- **An optional GNSS timing receiver footprint** (ZED-F9T class).
  - Every clock could then be compared directly against GPS, using the receiver's own sawtooth
    correction (qErr).
  - This is the comparison time nuts most often want, and it would answer the paper's "which part
    is GPS and which the loop" without a second instrument.
- **Output that time nuts' software reads:**
  - phase files for Stable32 and TimeLab;
  - and, if TimeLab can be made to take it, a live serial stream like the TICC's.
- **Enclosure and thermal design:** keep the heater and the eight thermometers, and add thermal
  mass around the front end.
- **Power:** USB-C PD at 5 V/3 A for the logic, and 12 V for the heater (or drop the heater from
  the base model).
- **Ethernet with PoE**, for runs like the roof one: one cable to the box. The oscillators still
  need their own power.

## 6. What to try first, before any layout

1. **Port `dmtd_capture.v` to the ECP5-2ADC-2DAC.**
   - Replace `xpm_fifo_async` and the AXI interface.
   - Stream the events over the FT2232H's serial port, starting from `bringup.bit`'s register bus.
   - Run the 69-check testbench against it.
2. **Plug an Icepi Zero into rev B's header in place of the PYNQ-Z2.**
   - Rev B's pin map was chosen to allow this: all 28 signals are LVCMOS33 on both boards.
   - The helper's pin 18 is the Icepi's `PCLKT6_1`, and the ECP5's PLL makes 200 MHz from it.
   - **Check first** (`docs/DESIGN_LOG.md`, section 13, "not yet known"):
     - whether the Icepi's 40-pin header is fitted (it is DNP in its v1.1 schematic);
     - whether its header pins 2 and 4 can supply rev B's ~0.3-0.4 A at 5 V;
     - the Icepi has no series resistors on its header pins.
   - Mechanically, the 65 x 30 mm Icepi hangs off the 207 x 180 mm board, which is fine on a bench.
   - **The fallback:** wire rev B's header to the ECP5-2ADC-2DAC's Pmods. Rev A's Pmods are
     mirrored against the standard, so map the pins by hand.
   - **The test:** record a night on the same oscillators as a PYNQ-recorded night, and compare
     the floors.
3. **Write the host recorder on bell,** in `week_record.py`'s chunk format. The whole analysis
   (`chunkio.load()`, `roof.py`, `night.py`) then runs unchanged.
4. **Decide.** If 1-3 match the PYNQ's floor and its loss-free record, rev C carries its own ECP5.
