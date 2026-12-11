#!/usr/bin/env python3
"""Did the extra NMEA messages change the 10 MHz?  (Jason asked for this check.)

At 07:15:38-07:16:14Z the TM4313 (unit 1) lost GLL and VTG and gained GST, and the BG7TBL
green+silver (unit 7) gained GST and GRS (SETTINGS_TESTS.md).  Each against the TF (11), the two
hours before (05:15-07:15Z) against the two hours after (07:17-09:17Z), with untouched units as
the control: if a test unit changed no more than the controls did, the messages did nothing.

Per 60 s chunk (roof.py's chunk()): the frequency y and the ADEV/TDEV at 10 ms - 10 s.  A phase
step at the change would show as one chunk's y far off its neighbours.  Also the TM4313's GGA
count (it skipped epochs before, its 9600-baud port overfull).

    python3 nmea_check.py   # -> nmea_check.txt, fig10_nmea_check.png
"""
import bz2
import calendar
import glob
import multiprocessing
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates                       # noqa: E402
import matplotlib.pyplot as plt                         # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import roof                                             # noqa: E402
import sky                                              # noqa: E402

utc = lambda h, m, s=0: calendar.timegm((2026, 12, 11, h, m, s, 0, 0, 0))
CHANGE = (utc(7, 15, 38), utc(7, 16, 14))
BEFORE = (utc(5, 15), utc(7, 15))
AFTER = (utc(7, 17), utc(9, 17))
TEST = (1, 7)
CONTROL = (2, 4, 3, 5, 12)                  # untouched and locked (not the TM-4: Auto Survey at 06:52Z)
REF = 11
TAUS = roof.SHORT_TAUS
SHOW = (0.01, 0.1, 1.0, 10.0)


def main():
    sess = sorted(glob.glob(os.path.join(roof.RUN, "cont_*")))[-1]
    files = sorted(glob.glob(os.path.join(sess, "chunk_*.npz.bz2")))
    t0 = calendar.timegm((2026, 12, 10, 22, 40, 1, 0, 0, 0))
    files = [f for f in files if BEFORE[0] - 120 <= t0 + 60 * int(os.path.basename(f)[6:11]) <= AFTER[1] + 60]
    with multiprocessing.get_context("fork").Pool(min(28, os.cpu_count() or 4)) as pool:
        got = [g for g in pool.map(roof.chunk, files, chunksize=2) if "error" not in g]
    out = []
    P = lambda *a: out.append(" ".join(str(x) for x in a))
    P("NMEA check: %d chunks, %s; before 05:15-07:15Z, after 07:17-09:17Z, each unit against the TF (11)"
      % (len(got), os.path.basename(sess)))
    P("%-34s %10s %10s %9s %9s | ADEV before/after at %s s" % ("unit", "y before", "y after", "sd bef", "sd aft",
                                                               "/".join("%g" % t for t in SHOW)))
    series = {}
    for u in TEST + CONTROL:
        k = "%d-%d" % (u, REF)
        rows = sorted((g["pairs"][k]["t_mid"], g["pairs"][k]["y"], g["pairs"][k]["dev"]) for g in got if k in g["pairs"])
        series[u] = rows
        b = [r for r in rows if BEFORE[0] <= r[0] < BEFORE[1]]
        a = [r for r in rows if AFTER[0] <= r[0] < AFTER[1]]
        if not a or not b:
            P("%2d: no data" % u)
            continue
        yb, ya = np.array([r[1] for r in b]), np.array([r[1] for r in a])
        def adev(rs):
            v = np.array([[np.nan if q is None else q for q in r[2]["adev"]] for r in rs], dtype=float)
            return np.sqrt(np.nanmean(v ** 2, axis=0))
        ab, aa = adev(b), adev(a)
        ratio = " ".join("%.2f" % (aa[TAUS.index(t)] / ab[TAUS.index(t)]) for t in SHOW)
        P("%-34s %+10.3e %+10.3e %9.2e %9.2e | %s %s" % (
            ("TEST " if u in TEST else "ctrl ") + "%2d %s" % (u, roof_name(u)[:26]),
            np.median(yb), np.median(ya), np.std(yb), np.std(ya), ratio,
            " ".join("%.1e" % ab[TAUS.index(t)] for t in SHOW)))
        # the chunks spanning the change: their y against the before spread
        mid = [r for r in rows if CHANGE[0] - 60 <= r[0] <= CHANGE[1] + 60]
        if mid:
            P("    chunks at the change: %s (before median %.3e, sd %.2e)" % (
                ", ".join("%.3e" % r[1] for r in mid), np.median(yb), np.std(yb)))
    # the TM4313's GGA count
    for name, w in (("before", BEFORE), ("after", AFTER)):
        n = 0
        for fn in sky.files(roof.RUN, "tm4313"):
            op = bz2.open if fn.endswith(".bz2") else open
            with op(fn, "rt", errors="replace") as fh:
                for line in fh:
                    ts, _, body = line.partition("\t")
                    if body[3:6] == "GGA" and len(ts) >= 23 and w[0] <= sky.stamp(ts) < w[1]:
                        n += 1
        P("TM4313 GGA %s: %d in %d s" % (name, n, w[1] - w[0]))
    txt = "\n".join(out)
    print(txt)
    open(os.path.join(HERE, "nmea_check.txt"), "w").write(txt + "\n")
    # figure: y per chunk, test units and two controls, with the change
    fig, axs = plt.subplots(len(TEST) + 2, 1, figsize=(10, 8), sharex=True)
    for ax, u in zip(axs, TEST + (4, 12)):
        rs = series[u]
        t = [r[0] for r in rs if BEFORE[0] <= r[0] < AFTER[1]]
        y = [r[1] * 1e9 for r in rs if BEFORE[0] <= r[0] < AFTER[1]]
        ax.plot(sky.when(t), y, ".", ms=3, color=sky.SLOT[0] if u in TEST else sky.MUTED)
        ax.axvspan(sky.when(CHANGE[0])[0], sky.when(CHANGE[1])[0], color="#f6dfa4", lw=0)
        ax.axvline(sky.when(CHANGE[0])[0], color=sky.MUTED, lw=0.8, ls="--")
        ax.set_ylabel("y vs TF (ppb)")
        ax.set_title(("%d  %s" % (u, roof_name(u))) + ("  (changed)" if u in TEST else "  (control)"), fontsize=8.5)
        sky.grid(ax)
    axs[-1].xaxis.set_major_formatter(mdates.DateFormatter("%H:%M", tz=sky.PST))
    axs[-1].set_xlabel("PST, 2026-12-10/11.  Dashed: the NMEA changes (07:15:38-07:16:14Z).  One point per 60 s chunk.")
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "fig10_nmea_check.png"), dpi=130, bbox_inches="tight")


_names = {}


def roof_name(u):
    if not _names:
        import importlib.util
        cf = sorted(glob.glob(os.path.join(roof.RUN, "cabling_*.py")))[-1]
        spec = importlib.util.spec_from_file_location("cab", cf)
        cab = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cab)
        _names.update({i: cab.BEAT_NAMES[i - 1] for i in range(1, 14)})
    return _names[u]


if __name__ == "__main__":
    main()
