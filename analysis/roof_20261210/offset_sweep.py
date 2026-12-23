#!/usr/bin/env python3
"""Does the board's noise per transition depend on the phase offset between the two inputs?

The board compares two inputs by timing each one's beat edge against the same helper clock.
Two inputs with a phase offset d (input time, mod one 100 ns cycle) cross the helper d x 8100
apart in time (the DDMTD gain): up to 0.4 ms for d = 50 ns.  The helper's own jitter cancels
between them only where both crossings fall on the same helper edges.  JPL's analyzer (an
offset oscillator and a common time tagger, the same plan as this board) saw its floor rise to
2e-14 at 1 s with its beats not in phase (Greenhall 2000; Greenhall, Kirk and Tjoelker 2007), and the
bench (analysis/revb_night2, REVC_NOTES C3) found co-phased pairs (within one count, 12.34 ps)
at 4.1 ps per transition and pairs 2-22 counts apart at 7.7-9.5 ps.  Every pair on the roof
sits at some fixed offset, unknown to the floor test, which used a few offsets under 0.3 ns.

The roof gives a sweep for free: the BG7TBL green+silver (unit 7) runs 7e-11 low against the
other locked units, 250 ns an hour, so its offset to each of them passes through every value
from 0 to 100 ns every 24 minutes.  Its pairs with clean, locked units (no 5 MHz component,
one edge per transition: PAPER_PLAN.md section 3) are cut into 0.1 s windows; in each, the
offset is nearly fixed (it moves 7 ps), and the noise per transition is the rms of the
transition-to-transition step / sqrt 2 (the slow wander drops out of a first difference).
The same is done on 10 ms bin means in 1 s windows.  Both are then binned by |offset|.

    python3 offset_sweep.py [START] [END]      # UTC like 2026-12-10T23:40Z -> offset_sweep.json
    python3 offset_sweep.py plot               # -> fig14_offset_sweep.png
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
sys.path.insert(0, os.path.join(HERE, "..", "gpsdo_units_20261209"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "gateware", "board"))
import chunkio                                          # noqa: E402
import devplot                                          # noqa: E402
import night as N                                       # noqa: E402

RUN = os.path.join(HERE, "..", "..", "gateware", "board", "gpsdo_units_20261209", "roof_20261210")
SWEEP = 7                                # the BG7TBL green+silver, 7e-11 low
PARTNERS = (11, 12, 8, 3, 5, 1, 6)       # clean and locked
COUNT = 12.34                            # ps: one helper count
EDGES = np.r_[0.0, np.logspace(np.log10(0.5), np.log10(50000), 43)]   # |offset| bins, ps


def windows(t, x, w):
    """Per window of w seconds: mean offset (ps, signed), variance of the step / 2, steps."""
    k = np.floor(t / w).astype(np.int64)
    d = np.diff(x)
    kd = k[1:][k[1:] == k[:-1]]
    d = d[k[1:] == k[:-1]]
    if len(d) < 10:
        return None
    med = np.median(d)
    mad = 1.4826 * np.median(np.abs(d - med)) + 1.0
    ok = np.abs(d - med) < 6 * mad + 3 * COUNT          # a missed or extra edge, not noise
    kd, d = kd[ok], d[ok]
    idx, inv = np.unique(kd, return_inverse=True)
    n = np.bincount(inv)
    m1 = np.bincount(inv, weights=d) / n
    v = np.bincount(inv, weights=d * d) / n - m1 ** 2
    ix, invx = np.unique(k, return_inverse=True)
    xm = np.bincount(invx, weights=x) / np.bincount(invx)
    xmax = np.full(len(ix), -np.inf); np.maximum.at(xmax, invx, x)
    xmin = np.full(len(ix), np.inf); np.minimum.at(xmin, invx, x)
    j = np.searchsorted(ix, idx)
    off = xm[j]
    keep = (n >= 5) & (xmax[j] - xmin[j] < 2000)        # not across the +-50 ns fold
    return off[keep], v[keep] / 2, n[keep]


CACHE = os.path.join(HERE, "cache")     # _one()'s results, one pickle a chunk (not in git)
KEY = None


def one(fn):
    """_one(fn), cached under CACHE/sweep_<code hash>/<session>/ (a file's results never change)."""
    import pickle
    import codehash
    global KEY
    if KEY is None:                      # comments and docstrings do not change it (codehash.py)
        KEY = "sweep_" + codehash.key(_one, windows, N, chunkio, extra=(SWEEP, PARTNERS, COUNT))
    cf = os.path.join(CACHE, KEY, os.path.basename(os.path.dirname(fn)),
                      os.path.basename(fn) + ".%d.pkl" % os.stat(fn).st_size)
    try:
        with open(cf, "rb") as f:
            out = pickle.load(f)
        out["fn"] = fn
        return out
    except Exception:                                    # noqa: BLE001
        pass
    out = _one(fn)
    if "error" not in out:
        os.makedirs(os.path.dirname(cf), exist_ok=True)
        tmp = cf + ".%d.tmp" % os.getpid()
        with open(tmp, "wb") as f:
            pickle.dump(out, f, protocol=pickle.HIGHEST_PROTOCOL)
        os.replace(tmp, cf)
    return out


def _one(fn):
    try:
        z = chunkio.load(fn)
        h = float(z["helper_hz"][0])
        U = N.load_units(z, (SWEEP,) + PARTNERS)
    except Exception as e:
        return dict(fn=fn, error=repr(e))
    out = dict(fn=fn, pairs={}, wall=(N.wall_offset(z, U, h) + float(np.median(next(iter(U.values()))["l"])) / h) if U else None)
    if SWEEP not in U:
        return out
    for p in PARTNERS:
        if p not in U:
            continue
        x, l = N.pair(U[SWEEP], U[p])
        if len(x) < 2000:
            continue
        x = (x + 5e4) % 1e5 - 5e4               # the offset within one 100 ns cycle, ps
        t = np.asarray(l, float) / h
        tr = windows(t, x, 0.1)                 # per transition, 0.1 s windows
        idx, tc, xm = N.bins(x, l, h)           # 10 ms bin means
        bn = windows(tc, xm, 1.0)               # per 10 ms bin, 1 s windows
        out["pairs"][p] = dict(tr=None if tr is None else [a.tolist() for a in tr],
                               bin=None if bn is None else [a.tolist() for a in bn])
    return out


def analyse(start, end):
    sessions = sorted(d for d in glob.glob(os.path.join(RUN, "cont_*")) if os.path.isdir(d))
    main_s = max(sessions, key=lambda d: len(glob.glob(os.path.join(d, "chunk_*.npz.bz2"))))
    t0 = calendar.timegm(time.strptime(start, "%Y-%m-%dT%H:%MZ"))
    t1 = calendar.timegm(time.strptime(end, "%Y-%m-%dT%H:%MZ")) if end else 1e12
    files = sorted(glob.glob(os.path.join(main_s, "chunk_*.npz.bz2")))
    tic = time.time()
    with multiprocessing.get_context("fork").Pool(min(int(os.environ.get("ROOF_WORKERS", 28)), os.cpu_count() or 4)) as pool:
        got = pool.map(one, files, chunksize=2)
    got = [g for g in got if g.get("wall") and t0 <= g["wall"] <= t1]
    print("%d chunks in %.0f s (%s .. %s)" % (len(got), time.time() - tic, start, end or "last"))
    res = dict(made=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), session=os.path.basename(main_s),
               start=start, end=end, chunks=len(got), edges_ps=EDGES.tolist(), pairs={})
    for p in PARTNERS:
        r = {}
        for kind in ("tr", "bin"):
            off, v, n = [], [], []
            for g in got:
                q = g.get("pairs", {}).get(p, {}).get(kind) if "pairs" in g else None
                if q:
                    off += q[0]; v += q[1]; n += q[2]
            off, v, n = np.abs(np.array(off)), np.array(v), np.array(n)
            b = np.digitize(off, EDGES) - 1
            rms, cnt, lo, hi = [], [], [], []
            for i in range(len(EDGES) - 1):
                s = b == i
                if s.sum() < 3:
                    rms.append(None); cnt.append(int(s.sum())); lo.append(None); hi.append(None)
                    continue
                w = n[s]
                rms.append(float(np.sqrt(np.sum(v[s] * w) / np.sum(w))))
                cnt.append(int(s.sum()))
                q25, q75 = np.percentile(np.sqrt(v[s]), [25, 75])
                lo.append(float(q25)); hi.append(float(q75))
            r[kind] = dict(rms=rms, windows=cnt, q25=lo, q75=hi)
        res["pairs"][str(p)] = r
    json.dump(res, open(os.path.join(HERE, "offset_sweep.json"), "w"))
    names = None
    for p in PARTNERS:
        r = res["pairs"][str(p)]["tr"]
        sel = lambda a, b: [v for v, e in zip(r["rms"], EDGES[:-1]) if v and a <= e < b]
        f = lambda a: "%5.1f" % np.median(a) if a else "    -"
        print("7-%-2d per transition (ps): |d| < 12 ps %s   12-300 ps %s   0.3-5 ns %s   5-50 ns %s   (windows %d)" % (
            p, f(sel(0, COUNT)), f(sel(COUNT, 300)), f(sel(300, 5000)), f(sel(5000, 5e4)), sum(r["windows"])))


def plot():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    R = json.load(open(os.path.join(HERE, "offset_sweep.json")))
    E = np.array(R["edges_ps"])
    mid = np.r_[0.3, np.sqrt(E[1:-1] * E[2:])]
    SLOT = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6b5bd2"]
    names = {11: "TF-GNSSDO-10", 12: "ZYT-Samsung", 8: "TM-4", 3: "LBE-1421 drone", 5: "LBE-1421 cart",
             1: "TM4313", 6: "Amazon"}
    plt.rcParams.update({"axes.edgecolor": "#c3c2b7", "xtick.color": "#898781", "ytick.color": "#898781",
                         "axes.spines.right": False, "axes.titlesize": 9.5, "axes.titlelocation": "left",
                         "axes.labelsize": 9, "xtick.labelsize": 9, "ytick.labelsize": 9,
                         "figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb", "savefig.facecolor": "#fcfcfb"})
    fig, axs = plt.subplots(1, 2, figsize=(13, 5.0), dpi=130, sharex=True)
    for ax, kind, title in ((axs[0], "tr", "per transition (0.1 s windows)"),
                            (axs[1], "bin", "per 10 ms bin mean (1 s windows)")):
        for i, p in enumerate(PARTNERS):
            r = R["pairs"][str(p)][kind]
            y = np.array([np.nan if v is None else v for v in r["rms"]])
            ax.plot(mid, y, "-o", ms=2.5, lw=1.3, color=SLOT[i], label="7 - %d %s" % (p, names[p]))
        ax.axvline(COUNT, color="#898781", lw=0.7, ls=":")
        ax.text(COUNT * 1.08, ax.get_ylim()[1] if False else 0.98, "one count (12.34 ps)",
                transform=ax.get_xaxis_transform(), fontsize=7, color="#898781", va="top")
        ax.axvline(250, color="#898781", lw=0.7, ls="--")
        # low, right of the line, in both panels: at the top the note's box covered it (Dec 18)
        ax.text(270, 0.24 if kind == "tr" else 0.2, "bench pairs: 2-22 counts (25-270 ps)",
                transform=ax.get_xaxis_transform(), fontsize=7, color="#898781", va="top")
        ax.set_xscale("log")
        ax.set_xlim(0.25, 6e4)
        sec = ax.secondary_xaxis("top", functions=(lambda d: d * 8.1e-3, lambda s: s / 8.1e-3))
        sec.set_xlabel("time between the two beat edges (\u00b5s)", fontsize=7.5, color="#898781")
        sec.tick_params(labelsize=7, colors="#898781")
        ax.set_ylabel("rms (ps)")
        ax.set_title(title)
        ax.grid(True, which="both", color="#e1e0d9", lw=0.4)
    devplot.ordered_legend(axs[0], 100, fontsize=7, loc="upper left")
    t0 = time.strftime("%b %-d %H:%M", time.gmtime(calendar.timegm(time.strptime(R["start"], "%Y-%m-%dT%H:%MZ"))
                                                     - 8 * 3600))
    fig.suptitle("The board's own noise against the phase offset between its two inputs: does a pair's floor depend "
                 "on how far apart they sit?  (roof, %d minutes from %s PST)" % (R["chunks"], t0),
                 x=0.045, y=0.985, ha="left", fontsize=10)
    box = dict(fontsize=7, color="#3d3c38", linespacing=1.2,
               bbox=dict(boxstyle="round,pad=0.35", fc="#fcfcfb", ec="#d9d9d4", lw=0.7))
    axs[0].text(0.98, 0.03, "mostly unit 7's own channel, ~12 ps; toward 50 ns the partner's\nshare falls: each value "
                "there interpolates two of its transitions", transform=axs[0].transAxes, ha="right", va="bottom",
                **box)
    axs[0].set_ylim(top=13.35)                          # room for the notes above the data
    axs[1].set_ylim(top=5.15)
    axs[0].text(0.98, 0.97, "ZYT-Samsung, TM-4: 2.6 and 3.1 ps more,\nthe same at every offset", transform=axs[0].transAxes,
                ha="right", va="top", **box)
    axs[1].text(0.02, 0.97, "what to take from it: from ~0.1 to ~3 ns apart the noise rises by\nabout 1.9 ps (in "
                "quadrature): once the two beat edges are over ~1 \u00b5s\napart, the helper's fast noise stops cancelling. "
                "So a roof pair's\nfloor at 10 ms is up to ~20 % above the bench's (pairs within\n0.3 ns). Nothing "
                "changes from 1 min to 1 h.", transform=axs[1].transAxes, ha="left", va="top", **box)
    axs[1].text(0.98, 0.03, "TM-4, TM4313: 1.5-1.9 ps more at every offset, so not\nthe offset; the ZYT-Samsung's extra "
                "averages away in 10 ms bins", transform=axs[1].transAxes, ha="right", va="bottom", **box)
    for ax in axs:
        ax.set_xlabel("|phase offset| between the two inputs (ps)")
    fig.text(0.045, 0.01, "Unit 7 runs 7e-11 low (its pre-2020 firmware), so it passes every locked unit's phase at 250 "
             "ns/h: each of its pairs sweeps every offset every 24 min.", fontsize=8.5, color="#3d3c38")
    fig.subplots_adjust(left=0.045, right=0.99, top=0.8, bottom=0.13, wspace=0.1)
    fig.savefig(os.path.join(HERE, "fig14_offset_sweep.png"), bbox_inches="tight")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "plot":
        plot()
    else:
        analyse(sys.argv[1] if len(sys.argv) > 1 else "2026-12-10T23:40Z",
                sys.argv[2] if len(sys.argv) > 2 else None)
