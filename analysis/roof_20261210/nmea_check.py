#!/usr/bin/env python3
"""Did the extra NMEA messages change the 10 MHz?  (Jason asked for this check.)

Extra messages, all logged in SETTINGS_TESTS.md:
  - the TM4313 (unit 1), 07:15:38-07:16:14Z: GLL and VTG off, GST on;
  - the BG7TBL green+silver (unit 7), 07:15:39-07:34:03Z: GST and GRS on, read-only UBX polls,
    then GRS off and UBX TIM-TP, NAV-CLOCK (1 s), NAV-SVINFO, MON-HW, MON-TXBUF (10 s) on.
Each unit against the TF (11): the two hours before (05:15-07:15Z) against the two hours after
its own last change, with untouched units over the same windows as the control.  If a changed
unit moved no more than the controls did, the messages did nothing.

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
import time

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
BEFORE = (utc(5, 15), utc(7, 15))
WIN = {1: ((utc(7, 15, 38), utc(7, 16, 14)), (utc(7, 17), utc(9, 17))),   # unit: (change, after)
       7: ((utc(7, 15, 39), utc(7, 34, 3)), (utc(7, 36), utc(9, 36)))}
TEST = tuple(WIN)
LAST = max(a[1] for c, a in WIN.values())
CONTROL = (2, 4, 3, 5, 12)                  # untouched and locked (not the TM-4: Auto Survey at 06:52Z)
REF = 11
TAUS = roof.SHORT_TAUS
SHOW = (0.01, 0.1, 1.0, 10.0)


def main():
    sess = sorted(glob.glob(os.path.join(roof.RUN, "cont_*")))[-1]
    files = sorted(glob.glob(os.path.join(sess, "chunk_*.npz.bz2")))
    t0 = calendar.timegm((2026, 12, 10, 22, 40, 1, 0, 0, 0))
    files = [f for f in files if BEFORE[0] - 120 <= t0 + 60 * int(os.path.basename(f)[6:11]) <= LAST + 60]
    with multiprocessing.get_context("fork").Pool(min(28, os.cpu_count() or 4)) as pool:
        got = [g for g in pool.map(roof.chunk, files, chunksize=2) if "error" not in g]
    out = []
    P = lambda *a: out.append(" ".join(str(x) for x in a))
    P("Extra-message check: %d chunks, %s; each unit against the TF (11); before 05:15-07:15Z"
      % (len(got), os.path.basename(sess)))
    series = {}
    for u in TEST + CONTROL:
        k = "%d-%d" % (u, REF)
        series[u] = sorted((g["pairs"][k]["t_mid"], g["pairs"][k]["y"], g["pairs"][k]["dev"]) for g in got if k in g["pairs"])

    def adev(rs):
        v = np.array([[np.nan if q is None else q for q in r[2]["adev"]] for r in rs], dtype=float)
        return np.sqrt(np.nanmean(v ** 2, axis=0))
    for tu, (CHANGE, AFTER) in WIN.items():
        P("")
        P("== unit %d: changed %s-%sZ, after %s-%sZ" % (tu, *(time.strftime("%H:%M:%S", time.gmtime(x)) for x in CHANGE + AFTER)))
        P("%-34s %10s %10s %9s %9s | ADEV after/before at %s s | ADEV before" % (
            "unit", "y before", "y after", "sd bef", "sd aft", "/".join("%g" % t for t in SHOW)))
        for u in (tu,) + CONTROL:
            rows = series[u]
            b = [r for r in rows if BEFORE[0] <= r[0] < BEFORE[1]]
            a = [r for r in rows if AFTER[0] <= r[0] < AFTER[1]]
            if not a or not b:
                P("%2d: no data" % u)
                continue
            yb, ya = np.array([r[1] for r in b]), np.array([r[1] for r in a])
            ab, aa = adev(b), adev(a)
            ratio = " ".join("%.2f" % (aa[TAUS.index(t)] / ab[TAUS.index(t)]) for t in SHOW)
            P("%-34s %+10.3e %+10.3e %9.2e %9.2e | %s | %s" % (
                ("TEST " if u in TEST else "ctrl ") + "%2d %s" % (u, roof_name(u)[:26]),
                np.median(yb), np.median(ya), np.std(yb), np.std(ya), ratio,
                " ".join("%.1e" % ab[TAUS.index(t)] for t in SHOW)))
            if u == tu:              # the chunks spanning the change, against the before spread
                mid = [r for r in rows if CHANGE[0] - 60 <= r[0] <= CHANGE[1] + 60]
                P("    chunks at the change: %s (before median %.3e, sd %.2e)" % (
                    ", ".join("%.3e" % r[1] for r in mid), np.median(yb), np.std(yb)))
    # the TM4313's GGA count
    P("")
    for unit, name, w in (("tm4313", "before", BEFORE), ("tm4313", "after", WIN[1][1]),
                          ("bg7tbl_green_silver", "before", BEFORE), ("bg7tbl_green_silver", "after", WIN[7][1])):
        n = 0
        for fn in sky.files(roof.RUN, unit):
            op = bz2.open if fn.endswith(".bz2") else open
            with op(fn, "rt", errors="replace") as fh:
                for line in fh:
                    ts, _, body = line.partition("\t")
                    if body[3:6] == "GGA" and len(ts) >= 23 and w[0] <= sky.stamp(ts) < w[1]:
                        n += 1
        P("%s GGA %s: %d in %d s" % (unit, name, n, w[1] - w[0]))
    txt = "\n".join(out)
    print(txt)
    open(os.path.join(HERE, "nmea_check.txt"), "w").write(txt + "\n")
    # figure: y per chunk, test units and two controls, with the change
    fig, axs = plt.subplots(len(TEST) + 2, 1, figsize=(10, 8), sharex=True)
    for ax, u in zip(axs, TEST + (4, 12)):
        rs = series[u]
        t = [r[0] for r in rs if BEFORE[0] <= r[0] < LAST]
        y = [r[1] * 1e9 for r in rs if BEFORE[0] <= r[0] < LAST]
        ax.plot(sky.when(t), y, ".", ms=3, color=sky.SLOT[0] if u in TEST else sky.MUTED)
        for tu, (c, a) in WIN.items():
            ax.axvspan(sky.when(c[0])[0], sky.when(c[1])[0], color="#f6dfa4", lw=0)
            ax.axvline(sky.when(c[0])[0], color=sky.MUTED, lw=0.8, ls="--")
        ax.set_ylabel("y vs TF (ppb)")
        ax.set_title(("%d  %s" % (u, roof_name(u))) + ("  (changed)" if u in TEST else "  (control)"), fontsize=8.5)
        sky.grid(ax)
    axs[-1].xaxis.set_major_formatter(mdates.DateFormatter("%H:%M", tz=sky.PST))
    axs[-1].set_xlabel("PST, Dec 10 to 11.  Dashed and shaded: the changes (units 1 and 7, 23:15-23:34 PST).  One point a minute.")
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
        _names.update({i: roof.display_name(cab.BEAT_NAMES[i - 1]) for i in range(1, 14)})
    return _names[u]


if __name__ == "__main__":
    main()
