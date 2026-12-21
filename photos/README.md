# Photos

Jason Gallicchio's phone photos, 2026. The READMEs show the `*_web.jpg` copies, which are reduced and
carry none of the phone's metadata; no photo here carries a GPS position. Click one in a README to open
it at the size kept here.

## Rev B (2026-12-14)

| file | what |
|---|---|
| `20261214_160435_revB_on_table.jpg` | rev B on a table, from above, cropped and straightened from `20261214_160435`: the top README's photo. Kept at full size (2.9 MB); `_web` is its 1800 px copy |
| `20261214_160435_web.jpg` | the same board as taken, from an angle |
| `20261214_160502_web.jpg` | the same board, from straight above |

The originals of the last two (`20261214_160435.jpg`, `20261214_160502.jpg`) stay on the bench PC, out
of git (`.gitignore`), as the December set-up's do.

## The December 2026 set-up: the basement and the roof

The originals (`*.jpg` without `_web`, 22 MB) are not in git.

| photo | when (local, PST) | what |
|---|---|---|
| `20261209_144026crop_web.jpg` | 2026-12-09 14:40 | the basement, overhead, no cover |
| `20261210_150336_web.jpg` | 2026-12-10 15:03 (23:03Z) | the roof of Parsons: the brown-paper cover, in low sun |
| `20261210_150415_web.jpg` | 2026-12-10 15:04 | the roof, a 360° panorama from beside the set-up |
| `20261210_152203_web.jpg` | 2026-12-10 15:22 (23:22Z) | the cover opened for airflow, cardboard boxes around the antennas |

### What they show

**One board carries everything.** Everything is on one sheet of steel, about 1.2 × 0.9 m:
the units, the GPS antennas, the power supplies and the recorder. In the basement it sat on a table;
on the roof it sits on black rubber mats on the roof membrane. Because it moves as one piece, the
cabling (`gateware/driver/cabling.py`) did not change between the basement and the roof.

**Basement overhead (2026-12-09), no cover:**
- **Recorder, in the middle:**
  - the green rev B board, with the PYNQ-Z2 (red) beside it;
  - a grey multi-port USB hub to its left, for the serial cables to the units;
  - the PYNQ's WiFi antenna on a small stand at the top edge.
- **Cables:** thin tan coax (SMA, RG316-like) runs from every unit into the rev B board's inputs.
  Most units plug into the board in the middle; the longest cables loop across the sheet.
- **Units, around the edge:** black and silver boxes, and two small bare green boards (the
  PLL-GPSDO-PCBAs, with their LEDs) at the lower left. The large black box at the upper right and
  the silver box with a handwritten label at the right are among the larger units.
- **Power:** labelled AC adapters ("12V 2.5A", "GPSDO ... AC ADAPTOR") are clustered at the top
  left, beside a power strip.
- **GPS antennas, about 13, round the perimeter of the same sheet:**
  - black pucks, some numbered;
  - black pucks with mounting ears;
  - two white domes: a small one at the left, a large one at the lower right.
  - They are 10-60 cm apart, so they all see nearly the same sky and the same multipath. Each
    antenna is close to its own unit.
- **Lab clutter** shows past the edges: a drone frame, a fan base.

**Roof (2026-12-10):**
- **Site:** the sheet is in the open on the flat roof of Parsons, away from the edges.
  - A parapet about 1.2 m high runs round the roof.
  - Near the set-up: a penthouse (the stair or elevator housing), HVAC units, and long ducts on
    stands.
  - Beyond: tall eucalyptus trees, and mountains on the northern horizon.
  - So the sky is open above roughly 10-20° elevation, less towards the penthouse and the trees.
- **Power:** a yellow extension cord from a roof outlet.
- **Cover (15:03 PST):** brown kraft paper taped over the whole sheet. In the sun it trapped heat:
  the LBE-1421s rose 5.4 °C in 15 min.
- **Cover (15:22 PST, 23:22Z):** cardboard shipping boxes stand over the antennas, weighed down,
  with the paper draped over them and its sides open for airflow (the north and east sides were
  opened first, at ~23:20Z, after the paper trapped the heat). This was done on the visits of
  23:12-23:22Z and 23:27-23:36Z: the run notes log the boxes at 23:34Z
  (`gateware/board/gpsdo_units_20261209/roof_20261210/notes.txt`). A last visit, 00:00-00:08Z, was
  to unit 9's cable.
- **Light:** low winter sun from the south-west (about 10° up), with long shadows. The stair
  closet was expected to shade the set-up within about 30 minutes of these photos.

**Not visible, but worth knowing:**
- **Thermometers:** five 1-Wire probes are taped on (ambient, the ZYT-Samsung top, the Vectron cans, the
  LBE-1421s, the Rb case).
- **The PurpleAir** station is about 10 m S-SE on the parapet.
- **Still to come:** each antenna's position, from the takedown photos below (metre rules on the
  platform's edges; the platform is aligned with the building, whose bearing a map gives), and each
  antenna cable's length, for the PPS cable delays.

### The takedown (2026-12-20, evening)

Taken by Jason at night as he took the set-up down, the units still recording. The platform is
90 x 120 cm and aligned with the building. The antennas labelled 2 and 4 in the first two photos are those of units 2 and 4; Jason then labelled every unit and antenna by channel, in photos still to come.

| photo | when (local, PST) | what |
|---|---|---|
| `20261220_takedown_antenna4_web.jpg` | 2026-12-20, about 21:10 | an edge of the platform: antenna 4 (unit 4's, labelled), a GPS puck, a PLL-GPSDO box's SMA and BNC connectors, the board's blue LEDs behind |
| `20261220_takedown_antenna2_web.jpg` | the same | the same corner from the side: antenna 2 (unit 2's), the cables to the board, the yellow extension cord |
| `20261220_takedown_amazon_screen_web.jpg` | the same | the Amazon unit's screen: `PPb 0.5`, `PWM37427` |
| `20261220_takedown_platform_web.jpg` | the same | the whole platform at an angle, lit by a bike light, a metre rule along its near long edge: the antennas along the edges, the board in the middle, a vent pipe on the roof beyond |
| `20261220_takedown_overhead_web.jpg` | the same | the platform from above, a metre rule along its far edge: the board and PYNQ, the units, the power supplies, the WiFi antennas on the left |
| `20261220_takedown_power_end_web.jpg` | the same | the power-supply end from above: the Rb, the supplies (each labelled), a coil of antenna cable, antenna 4 |
| `20261220_takedown_corner_rules_web.jpg` | the same | one corner with metre rules along both edges, for the scale and the square |
| `20261220_takedown_corner_dome_web.jpg` | the same | the same corner from above: the white dome antenna at the corner, a GNSS puck, the ZYT-Samsung's box |

## Rev A on the bench (October-November 2026)

The originals are committed as taken (4 MB each), with the phone's metadata removed. In the two bench
photos a desk phone's screen, a note and a label on a power strip are blurred; the board photo is as
taken. The READMEs show the `_web` copies.

| file | what |
|---|---|
| `20261007_082534.jpg` | the board on its PYNQ-Z2, cabled to generators and a scope, 2026-10-07 |
| `20261008_092541.jpg` | the same bench a day later |
| `20261104_133241.jpg` | the board alone, from above, with its repairs: the strap wire, the added resistors |
