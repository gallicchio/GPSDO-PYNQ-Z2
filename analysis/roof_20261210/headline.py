#!/usr/bin/env python3
"""The README's headline figure: every unit's overlapping ADEV alone (three-cornered hat), GPS-locked
on the roof, each in its best setting (fig_headline_adev.png).

    python3 headline.py

Stretch b (Dec 11-13, 60 h) is the base: the TM-4 in Static after its survey, nothing touched.  The
two LBE-1421s each come from the stretch with their better mode (SETTINGS_TESTS.md): the drone (3)
from stretch c, a day in FLL.  Over that whole day FLL is better than PLL from 1 to 75 s (3.4 times
at 10-20 s), the same at 100 s, and up to 1.5 times worse from 130 to 1000 s; a drone's correlator
needs the short taus.  The cart (5) comes from stretch b, PLL, until its FLL day (stretch d, to
01:00Z Dec 16) is final and compared.  Each unit's curve is that stretch's three-cornered hat, so curves from two
stretches can sit on one plot; the stretches are never mixed inside a curve.  To change a unit's
source, edit BEST.

It is plot_roof.py's fig_dev_all, with the module's R switched to the other stretch's results while
that unit is drawn.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["ROOF_JSON"] = "roof_b.json"                 # plot_roof's own R (and its "_b" settings)
import plot_roof as P                                    # noqa: E402
import roof                                              # noqa: E402

# unit -> (stretch's json, the mode it ran in, its label)
BEST = {3: ("roof_c.json", "FLL", "c"),
        5: ("roof_b.json", "PLL", "b")}
OUT = "fig_headline_adev.png"

RB = P.R
RS = {fn: roof.load(os.path.join(HERE, fn)) for fn, _, _ in BEST.values() if fn != "roof_b.json"}
RS["roof_b.json"] = RB


def r_of(u):
    return RS[BEST[u][0]] if u in BEST else RB


def per_unit(f, uarg=0):
    """f(...) run with P.R set to unit u's stretch (u is f's positional argument number uarg)."""
    def g(*a, **k):
        old = P.R
        P.R = r_of(a[uarg])
        try:
            return f(*a, **k)
        finally:
            P.R = old
    return g


CUR = [None]                     # the unit fig_dev_all is drawing: dev_curve(u) comes before draw_dev
_dev_curve, _draw_dev = P.dev_curve, P.draw_dev


def dev_curve(u, kind):
    CUR[0] = u
    return per_unit(_dev_curve)(u, kind)


def draw_dev(*a, **k):           # its T/8 thinning reads the stretch's length from P.R
    old = P.R
    P.R = r_of(CUR[0]) if CUR[0] is not None else RB
    try:
        return _draw_dev(*a, **k)
    finally:
        P.R = old


P.stat = per_unit(P.stat, 2)                             # stat(part, kind, u)
P.long_ok = per_unit(P.long_ok)
P.hat2_series = per_unit(P.hat2_series)
P.dev_curve, P.draw_dev = dev_curve, draw_dev


def hours(R):
    return R["long"]["12-11"]["hours"]


def relabel(ax, kind, curves, texts, colors, ranges, avoid):
    for u, (fn, mode, tag) in BEST.items():
        R = RS[fn]
        texts[u] = "%d  %s, %s (stretch %s, %.0f h)" % (u, P.SHORT[u], mode, tag, hours(R))


def main():
    rc = RS["roof_c.json"]
    span_c = P.span_text(max(rc["start"], next(s for s in rc["sessions"] if s["name"] == rc["main_session"])["first"]),
                         rc.get("end") or rc["sessions"][-1]["last"])
    title = ("Overlapping ADEV of each unit alone (three-cornered hat), GPS-locked on the roof, each in its best "
             "setting\nstretch b: %s, %.0f h, the TM-4 in Static, the LBE-1421 cart (5) in PLL;  "
             "the LBE-1421 drone (3) from stretch c: %s, %.0f h, in FLL"
             % (P.MSPAN, hours(RB), span_c, hours(rc)))
    P.fig_dev_all("adev", OUT, extra=relabel, title=title)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
