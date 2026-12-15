#!/usr/bin/env python3
"""One 10 MHz channel, from its SMA to the beat signal that goes to the Raspberry Pi header, for the
top-level README (docs/images/sch_chain_unit1.png).

    python3 docs/sch_chain.py

Exports the schematic with kicad-cli (KiCad 10, gen/kicad_env.py) as SVG and renders the unit 1 sheet
with Inkscape at 200 dpi, its strokes (wires, outlines and KiCad's stroked text) made 1.4 times as
thick so that they survive being shown at the README's width.  The crop is the channel's dashed frame
and the two notes under it: J101 to BEAT_00, every shaded note, and the "WHERE THE BEAT GOES" box
(gen/sheet_unit.py) that says where BEAT_00 goes.  Nothing is drawn on the image: what it says is
on the sheet.  The crop is in sheet millimetres (A2), from the parts' positions in
hardware/unit_01.kicad_sch: if the generator moves them, move it.

Needs the wire_width in the project's Default net class (gen/gen.py): without it kicad-cli draws no
wires.
"""
import glob
import os
import re
import subprocess
import sys
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "gen"))
import kicad_env                                          # noqa: E402

DPI = 200
K = DPI / 25.4                                            # px per mm
THICK = 1.4                                               # stroke widths up to 0.26 mm are multiplied by this
OUT = os.path.join(HERE, "images", "sch_chain_unit1.png")
SHEET = "Unit 01"
CROP = (13.5, 36, 540, 234)                               # x0, y0, x1, y1 mm


def thicken(svg):
    def f(m):
        w = float(m.group(1))
        return "stroke-width:%.4f" % (w * THICK if w <= 0.26 else w)
    return re.sub(r"stroke-width:([0-9.]+)", f, svg)


def render(tmp):
    sch = os.path.join(ROOT, "hardware", "GPSDO-PYNQ-Z2.kicad_sch")
    subprocess.run(kicad_env.kicad_cli() + ["sch", "export", "svg", "-o", tmp, sch],
                   check=True, capture_output=True)
    svg = open(glob.glob(os.path.join(tmp, "*-%s.svg" % SHEET))[0]).read()
    if "stroke:#009600" not in svg:
        sys.exit("no wires in the export: is wire_width set in the .kicad_pro's Default net class?")
    thick = os.path.join(tmp, "thick.svg")
    open(thick, "w").write(thicken(svg))
    png = os.path.join(tmp, "sheet.png")
    subprocess.run(["inkscape", thick, "--export-type=png", "--export-dpi=%d" % DPI,
                    "--export-background=white", "--export-background-opacity=1",
                    "--export-filename=" + png], check=True, capture_output=True)
    return Image.open(png).convert("RGBA")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        im = render(tmp)
    im = im.crop(tuple(int(v * K) for v in CROP)).convert("RGB")
    im.save(OUT, optimize=True)
    print("wrote %s, %dx%d" % (os.path.relpath(OUT, ROOT), *im.size))


if __name__ == "__main__":
    main()
