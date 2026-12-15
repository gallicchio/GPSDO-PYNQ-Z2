#!/usr/bin/env python3
"""The LBE-1421 PLL/FLL tests (SETTINGS_TESTS.md): each LBE against the TF, ADEV at 20 s and 100 s
in 3 h windows by time of day (PST), PLL against FLL.

The cart is noisy when warm (GPSDO_QUIRKS.md), so a whole-stretch ADEV would mostly compare
temperatures. Windows at the same time of day, from different days, compare like with like:
stretch b (both in PLL), c (the drone in FLL, the cart in PLL) and d (the cart in FLL, the drone
in PLL). The other unit in each stretch is the control: if its windows match its own PLL days,
the day itself was ordinary.

Also the TM-4 against the ZYT-Samsung (8-12), untouched in every stretch: its quirk, noisier by day than by
night (GPSDO_QUIRKS.md), from the same windows.

Reads roof_b.json, roof_c.json and roof_d.json (whichever exist) with roof.load; uses each pair's
10 s phase (long[pair]["x10_ps"]), overlapping ADEV, gaps skipped. A window needs 80 % of its
10 s points. Writes lbe_fll.txt.
"""
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import roof  # noqa: E402

PAIRS = (("3-11", "LBE drone (3) against the TF"), ("5-11", "LBE cart (5) against the TF"),
         ("8-12", "TM-4 (8) against the ZYT-Samsung, untouched (its day/night quirk)"))
STRETCHES = (("b", "both PLL"), ("c", "drone FLL"), ("d", "cart FLL"))
TAUS = (20.0, 100.0)
WIN_H = 3
PST = -8 * 3600


def adev(x, tau0, m):
    """Overlapping ADEV from phase x (s) at tau = m tau0; NaN-gapped points are skipped."""
    d = x[2 * m:] - 2 * x[m:-m] + x[:-2 * m]
    d = d[np.isfinite(d)]
    if len(d) < 10:
        return np.nan
    return float(np.sqrt(np.mean(d ** 2) / (2 * (m * tau0) ** 2)))


def windows(t, x, tau0):
    """(start of window, PST hour of day, n good points, {tau: adev}) for each aligned 3 h window."""
    out = []
    t0 = np.floor((t[0] + PST) / (WIN_H * 3600)) * WIN_H * 3600 - PST
    while t0 < t[-1]:
        sel = (t >= t0) & (t < t0 + WIN_H * 3600)
        n = int(np.isfinite(x[sel]).sum())
        if n >= 0.8 * WIN_H * 3600 / tau0:
            xs = x[sel]
            out.append((t0, int(time.gmtime(t0 + PST).tm_hour), n,
                        {tau: adev(xs, tau0, int(round(tau / tau0))) for tau in TAUS}))
        t0 += WIN_H * 3600
    return out


def main():
    rows = {}                                            # (pair, stretch) -> windows
    spans = {}
    for s, _ in STRETCHES:
        fn = os.path.join(HERE, "roof_%s.json" % s)
        if not os.path.exists(fn):
            continue
        R = roof.load(fn)
        for pair, _ in PAIRS:
            d = R["long"].get(pair)
            if not d:
                continue
            t = np.asarray(d["t10"], float)
            x = np.asarray(d["x10_ps"], float) * 1e-12
            tau0 = float(np.median(np.diff(t)))
            rows[(pair, s)] = windows(t, x, tau0)
            spans[s] = (t[0], t[-1])

    L = ["LBE-1421 PLL/FLL: ADEV in %d h windows by PST time of day (lbe_fll.py)" % WIN_H, ""]
    for s, what in STRETCHES:
        if s in spans:
            a, b = spans[s]
            L.append("stretch %s (%s): %s to %s PST, %.1f h" % (s, what, time.strftime("%m-%d %H:%M", time.gmtime(a + PST)),
                                                             time.strftime("%m-%d %H:%M", time.gmtime(b + PST)), (b - a) / 3600))
    for tau in TAUS:
        L += ["", "ADEV at %g s (each entry: stretch, date of the window's start, value)" % tau]
        for pair, name in PAIRS:
            L.append(name)
            for h in range(0, 24, WIN_H):
                cells = []
                for s, _ in STRETCHES:
                    for (t0, hh, n, dv) in rows.get((pair, s), []):
                        if hh == h:
                            cells.append("%s %s %.1e" % (s, time.strftime("%m-%d", time.gmtime(t0 + PST)), dv[tau]))
                if cells:
                    L.append("  %02d-%02d PST  %s" % (h, h + WIN_H, "   ".join(cells)))
    out = "\n".join(L) + "\n"
    open(os.path.join(HERE, "lbe_fll.txt"), "w").write(out)
    print(out)


if __name__ == "__main__":
    main()
