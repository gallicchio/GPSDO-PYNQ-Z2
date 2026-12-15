#!/usr/bin/env python3
"""PEACC's clock test on the roof units.  Bhopi et al. (arXiv:2604.09859, section 2.5, Precision
Clocking) sample two Furuno GF-8804s' 10 MHz with an ICEBoard disciplined by the first (Time-Only
mode, the correlator's reference); the second is in Navigation mode, as on the drone.  The phase
is averaged over 169.972 ms and, since their calibration signal resets every second, each second's
mean is removed; the requirement is that this stays within 1.7 ns.  Over 13 h they report an sd of
0.1 ns for the Navigation clock, with excursions that approach 1.7 ns, and ~100 ns of excursion
before the means are removed.  (Their Time-Only figure, 0.15 ns, is that clock against the board
it disciplines.)

    python3 peacc_test.py [START] [END] [TAG]  # UTC, default stretch b (to 2026-12-14T00:00Z) -> peacc_test.txt
                                                # with TAG (_c, _d, ...): -> peacc_test_c.txt, from roof_c.json

The same for our pairs, from roof.py's cached chunks (100 ms means of each pair's phase):
200 ms means (the nearest to their 170 ms), less each second's mean, every second of the stretch;
sd, the largest |value|, and how many seconds reach 0.1 ns and 1.7 ns.  A frequency offset between
the two units adds a ramp within each second (1 ppb: +-0.4 ns at the ends of a second of 200 ms
means), which is what PEACC's mean subtraction leaves in.
Pairs: every unit against the ZYT-Samsung (12), the ZYT-Samsung against the TF, and the two pairs of like units
(3 - 5 and 2 - 4: the nearest to PEACC's two Furunos).  Ours have separate antennas.
Also, for reference (not PEACC's metric): the largest excursion of the 10 s phase means over 13 h
windows, from the stretch's roof JSON (roof_b.json by default).
"""
import calendar
import glob
import json
import multiprocessing
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import roof as R                                         # noqa: E402

START, END = "2026-12-11T11:40Z", "2026-12-14T00:00Z"   # stretch b, the untouched one (it ended at the first settings test)
PAIRS = [(u, 12) for u in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13)] + [(3, 5), (2, 4)]
THR = (100.0, 1700.0)                                    # ps
T0 = T1 = None


def get(g, u, r):
    for k, s in (("%d-%d" % (u, r), 1.0), ("%d-%d" % (r, u), -1.0)):
        if k in g["pairs"]:
            d = g["pairs"][k]
            return np.asarray(d["t100"]), s * np.asarray(d["x100"])
    return None


def one(fn):
    g = R.chunk(fn)
    if "error" in g or not g["pairs"]:
        return None
    tm = min(p["t_mid"] for p in g["pairs"].values())
    if tm - 30 < T0 or (T1 is not None and tm + 30 > T1):
        return None
    out = {}
    for u, r in PAIRS:
        if (u, r) in ((3, 5), (2, 4)):
            a, b = get(g, u, 12), get(g, r, 12)
            if a is None or b is None:
                continue
            t, x = a[0], a[1] - np.interp(a[0], b[0], b[1])
        else:
            s = get(g, u, r)
            if s is None:
                continue
            t, x = s
        n = len(x) // 10 * 10
        if n < 100:
            continue
        x2 = x[:n].reshape(-1, 5, 2).mean(axis=2)        # 200 ms means, 5 per second
        d = x2 - x2.mean(axis=1, keepdims=True)
        mx = np.abs(d).max(axis=1)
        out["%d-%d" % (u, r)] = (float((d ** 2).sum()), d.size, float(mx.max()),
                                 [int((mx >= th).sum()) for th in THR], len(mx))
    return out


def main():
    global T0, T1
    a = sys.argv[1] if len(sys.argv) > 1 else START
    b = sys.argv[2] if len(sys.argv) > 2 else END
    tag = sys.argv[3] if len(sys.argv) > 3 else "_b"
    js = "roof%s.json" % tag
    T0 = calendar.timegm(time.strptime(a, "%Y-%m-%dT%H:%MZ"))
    T1 = None if b == "none" else calendar.timegm(time.strptime(b, "%Y-%m-%dT%H:%MZ"))
    sess = max((d for d in glob.glob(os.path.join(R.RUN, "cont_*")) if os.path.isdir(d)),
               key=lambda d: len(glob.glob(os.path.join(d, "chunk_*.npz.bz2"))))
    files = sorted(glob.glob(os.path.join(sess, "chunk_*.npz.bz2")))
    with multiprocessing.get_context("fork").Pool(min(24, os.cpu_count() or 4)) as pool:
        got = [g for g in pool.map(one, files, chunksize=4) if g]
    names = R.load(os.path.join(HERE, "roof_b.json"))["names"]
    lines = [__doc__.split("\n\n")[0].replace("\n", " "), "",
             "%s to %s, %d chunks: 200 ms means less each second's mean (ps)" % (a, b, len(got)),
             "%-46s %9s %9s %10s %12s %12s" % ("pair", "sd", "largest", "seconds", ">= 0.1 ns", ">= 1.7 ns")]
    for u, r in PAIRS:
        k = "%d-%d" % (u, r)
        v = [g[k] for g in got if k in g]
        if not v:
            continue
        ss, n, mx = sum(x[0] for x in v), sum(x[1] for x in v), max(x[2] for x in v)
        c = [sum(x[3][i] for x in v) for i in range(len(THR))]
        ns = sum(x[4] for x in v)
        lines.append("%-46s %9.1f %9.1f %10d %12s %12s" % (
            ("%s - %s" % (names[str(u)], names[str(r)]))[:46], np.sqrt(ss / n), mx, ns,
            "%d (%.3g%%)" % (c[0], 100.0 * c[0] / ns), "%d (%.3g%%)" % (c[1], 100.0 * c[1] / ns)))
    lines += ["", "For reference, not PEACC's metric: the largest excursion (peak to peak) of the 10 s phase means in "
              "13 h windows sliding by 10 min, ns (best / median / worst window), %s" % js]
    J = R.load(os.path.join(HERE, js))
    L = J["long"]

    def ser(u, r):
        for kk, s in (("%d-%d" % (u, r), 1.0), ("%d-%d" % (r, u), -1.0)):
            if kk in L:
                return np.array(L[kk]["t10"]), s * np.array(L[kk]["x10_ps"])
        return None
    for u, r in [(8, 12), (11, 12), (3, 5), (2, 4), (3, 12), (5, 12), (7, 12), (1, 12)]:
        if (u, r) in ((3, 5), (2, 4)):
            p, q = ser(u, 12), ser(r, 12)
            if p is None or q is None:
                continue
            t, x = p[0], p[1] - np.interp(p[0], q[0], q[1])
        else:
            s = ser(u, r)
            if s is None:
                continue
            t, x = s
        w = []
        for s0 in np.arange(t[0], t[-1] - 13 * 3600 + 1, 600):
            m = (t >= s0) & (t < s0 + 13 * 3600)
            w.append((x[m].max() - x[m].min()) / 1000)
        if w:
            lines.append("%-46s %8.1f %8.1f %8.1f" % (("%s - %s" % (names[str(u)], names[str(r)]))[:46],
                                                       min(w), np.median(w), max(w)))
    txt = "\n".join(lines) + "\n"
    open(os.path.join(HERE, "peacc_test.txt" if tag == "_b" else "peacc_test%s.txt" % tag), "w").write(txt)
    print(txt)


if __name__ == "__main__":
    main()
