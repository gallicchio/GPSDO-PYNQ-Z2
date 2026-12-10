#!/usr/bin/env python3
"""Figures for rev B's long run (run longrun.py first).

    python3 plot_longrun.py    # -> longrun_series.png, longrun_stability.png

longrun_series     the whole run: the six same-polarity splitter pairs' phase (by port, through
                   the recabling), each pair's rms per transition per recording, the board's
                   temperature, and every unit's beats per recording (channel reliability)
longrun_stability  ADEV from 10 ms to days, and TDEV, against rev A and the oscillators that
                   the board is for
"""
import datetime as dt
import glob, json, os

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "longrun.json")))
A = json.load(open(os.path.join(HERE, "..", "floor_compare", "floor_compare.json")))
N3B = "overnight_20261009T1714Z"
C = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"]
INK, MUTED, GRID, SHADE = "#1f1f1e", "#6b6a64", "#e4e3de", "#efeee9"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
                     "axes.spines.right": False})
SAME = ["2-1", "11-10", "10-1", "11-1", "10-2", "11-2"]
PST = dt.timezone(dt.timedelta(hours=-8), "PST")
when = lambda t: [dt.datetime.fromtimestamp(float(x), PST) for x in np.atleast_1d(t)]


def style(ax):
    ax.grid(True, which="major", color=GRID, lw=0.8)
    ax.set_axisbelow(True)


recs = R["records"]
days = (R["last"] - R["start"]) / 86400

# ---- 1. the run ----------------------------------------------------------------------------
fig, (b1, b2, b3, b4) = plt.subplots(4, 1, figsize=(10, 11), dpi=150, sharex=True,
                                     gridspec_kw=dict(height_ratios=(2.4, 1.3, 1, 1.7)))
for ax in (b1, b2, b3, b4):
    for a, b in R["heater_spans"]:
        ax.axvspan(*when([a, b]), color=SHADE, lw=0)
# The six floor pairs by splitter PORT: on units 1, 2, 10, 11 until 2026-11-30 18:16Z, then on
# 3, 5, 7, 9.  Each port pair keeps its colour, and starts again from zero on its new channels.
SAME2 = ["7-3", "5-9", "9-3", "5-3", "9-7", "5-7"]
PORTS = ["2-6", "5-1", "1-6", "5-6", "1-2", "5-2"]
for k, k2, pp, c in zip(SAME, SAME2, PORTS, C):
    for kk, lab in ((k, "%s, then %s (ports %s)" % (k, k2, pp)), (k2, None)):
        pts = [(r["t"], r["pairs"][kk]["mean_ps"], r["pairs"][kk]["rms_ps"], r["long"])
               for r in recs if kk in r["pairs"]]
        if not pts:
            continue
        t = np.array([p[0] for p in pts]); m = np.array([p[1] for p in pts])
        b1.plot(when(t), m - m[0], color=c, lw=1.2, label=lab)
        s = np.array([not p[3] for p in pts])
        b2.plot(when(t[s]), np.array([p[2] for p in pts])[s], color=c, lw=0, marker="o", ms=1.5)
b1.set_ylabel("pair phase change (ps)")
b1.legend(frameon=False, fontsize=7.5, ncol=3, loc="upper left")
b1.set_title("Rev B's long run: night 2 (two heater steps, shaded) and the open-ended run after it, "
             "%.1f days so far" % days, fontsize=9.5, color=INK, loc="left")
b2.set_ylabel("rms per transition,\nper 20 s recording (ps)")
b2.set_ylim(0, 16)
T = np.array(R["temps"]["t"])
b3.plot(when(T), R["temps"]["mean"], color=INK, lw=1.2)
b3.set_ylabel("board mean (C)")
# Channel reliability: every unit in every 20 s recording, by the share of the recording's median
# count of beats it received.  Cables moved at the dashed lines: 2026-11-28 ~15:20Z (port 8 and
# the bottom 33120A from 6 and 9 to 8 and 7), 2026-11-30 16:36Z (back), 18:16-18:44Z (recabled).
MOVES = (1795879200, 1796056560, 1796062560)
pts = {"full": [], "partial": [], "dead": []}
for r in recs:
    if r["long"]:
        continue
    med = np.median(list(r["counts"].values()))
    for u, cnt in r["counts"].items():
        p = 100.0 * cnt / med
        pts["full" if p >= 95 else "partial" if p >= 5 else "dead"].append((r["t"], int(u)))
for kind, c, ms, lab in (("full", "#b9b8b2", 1.2, "every beat"), ("partial", "#eda100", 3, "5-95 %"),
                         ("dead", "#d03b3b", 3, "under 5 %")):
    if pts[kind]:
        b4.plot(when([p[0] for p in pts[kind]]), [p[1] for p in pts[kind]], color=c, lw=0,
                marker="s", ms=ms, label=lab)
for mv in MOVES:
    if R["last"] > mv:
        for ax in (b1, b4):
            ax.axvline(when(mv)[0], color=MUTED, lw=0.8, ls="--")
b4.legend(frameon=False, fontsize=7.5, ncol=3, loc="upper left", bbox_to_anchor=(0, 1.16))
b4.set_ylabel("unit: beats\nper 20 s recording"); b4.set_ylim(13.6, 0.4)
b4.set_yticks(range(1, 14))
b4.tick_params(axis="y", labelsize=7)
b4.xaxis.set_major_formatter(mdates.DateFormatter("%a %H:%M", tz=PST))
b4.set_xlabel("PST")
for ax in (b1, b2, b3, b4):
    style(ax)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "longrun_series.png"))

# ---- 2. stability ------------------------------------------------------------------------------
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5.2), dpi=150)
LC = R["long_curves"]
if LC:
    t = np.array(LC["2-1"]["adev_curve"][0])
    ad = np.array([LC[k]["adev_curve"][1] for k in SAME if k in LC])
    a1.fill_between(t, ad.min(0), ad.max(0), color=C[0], alpha=0.25, lw=0)
    a1.plot(t, np.median(ad, 0), color=C[0], lw=2,
            label="rev B, six pairs: 300 s recordings, quiet (%d), 10 ms bins" % LC["2-1"]["n"])
for name, c, lab in (("quiet", C[2], "rev B: 20 s means every 5 min, quiet stretch (%.1f h)"),
                     ("tcorr", C[1], "rev B: 20 s means every 5 min, whole run less ps/K (%.1f h)")):
    L = {k: v for k, v in R[name].items() if k in SAME and v and "adev" in v}
    if not L:
        continue
    t0 = np.array(L["2-1"]["adev"][0])
    d = np.array([np.interp(t0, L[k]["adev"][0], L[k]["adev"][1]) for k in L])
    a1.fill_between(t0, d.min(0), d.max(0), color=c, alpha=0.2, lw=0)
    a1.plot(t0, np.median(d, 0), color=c, lw=2, label=lab % L["2-1"]["hours"])
    td = np.array([np.interp(t0, L[k]["tdev"][0], L[k]["tdev"][1]) for k in L]) * 1e12
    a2.fill_between(t0, td.min(0), td.max(0), color=c, alpha=0.2, lw=0)
    a2.plot(t0, np.median(td, 0), color=c, lw=2, label=lab % L["2-1"]["hours"])
if LC:
    tq = np.array(LC["2-1"]["tdev_curve"][0])
    tdq = np.array([LC[k]["tdev_curve"][1] for k in SAME if k in LC]) * 1e12
    a2.plot(tq, np.median(tdq, 0), color=C[0], lw=2, label="rev B, six pairs: 300 s recordings")
# one unbroken recording of hours (continuous.py): the bridge, at one bandwidth throughout
CONT = sorted(glob.glob(os.path.join(HERE, "cont_*.json")))
if CONT:
    K = json.load(open(CONT[-1]))
    P = K["pairs"]
    hrs = P["2-1"]["hours"]
    for ax, kind, sc in ((a1, "adev", 1.0), (a2, "tdev", 1.0)):
        t0 = np.array(P["2-1"]["bins10ms"][kind][0])
        d = np.array([np.interp(t0, P[k]["bins10ms"][kind][0], P[k]["bins10ms"][kind][1]) for k in SAME]) * sc
        ax.fill_between(t0, d.min(0), d.max(0), color=C[4], alpha=0.25, lw=0)
        ax.plot(t0, np.median(d, 0), color=C[4], lw=2,
                label="rev B, six pairs: one unbroken %.1f h recording, 10 ms bins" % hrs)
    if P["2-1"]["like5min"]:
        t5 = np.array(P["2-1"]["like5min"]["adev"][0])
        d5 = np.array([np.interp(t5, P[k]["like5min"]["adev"][0], P[k]["like5min"]["adev"][1]) for k in SAME])
        a1.plot(t5, np.median(d5, 0), color=C[4], lw=1.4, ls="--",
                label="the same recording sampled as the 5-min points (20 s means)")
for pair, ls, lab in (("2-1", "-", "rev A 2 - 1 (co-phased)"), ("10-1", "--", "rev A 10 - 1 (across buffers)")):
    c = A["ddmtd_short"][pair]["adev"]
    a1.plot(c[0], c[1], color=C[3], lw=1.4, ls=ls, label=lab + ", 300 s, 10 ms bins")
    l = A["ddmtd_logs"][N3B][pair]["tdev"]
    a2.plot(l[0], np.array(l[1]) * 1e12, color=C[3], lw=1.4, ls=ls, label=lab + ", N3b night")
tt = np.logspace(-2, 5.3, 50)
refs = (("HP 10811B, ~1e-12 floor", np.full_like(tt, 1e-12)),
        ("FE-5680A, 1.4e-11/sqrt(tau)", 1.4e-11 / np.sqrt(tt)))
for lab, y in refs:
    a1.plot(tt, y, color=MUTED, lw=1.1, ls="-.")
    a2.plot(tt, y * tt / np.sqrt(3) * 1e12, color=MUTED, lw=1.1, ls="-.")
a1.text(0.015, 1.25e-12, refs[0][0], fontsize=7.5, color=MUTED)
a1.text(0.015, 1.4e-11 / np.sqrt(0.015) * 1.3, refs[1][0], fontsize=7.5, color=MUTED)
a2.text(1.2, 1e-12 * 1.2 / np.sqrt(3) * 1e12 * 2.2, refs[0][0], fontsize=7.5, color=MUTED)
a2.text(1.2, 1.4e-11 * np.sqrt(1.2) / np.sqrt(3) * 1e12 * 1.8, refs[1][0], fontsize=7.5, color=MUTED)
a1.set_xscale("log"); a1.set_yscale("log"); a1.set_ylim(1e-17, 1e-9)
a1.set_xlabel("averaging time tau (s)"); a1.set_ylabel("ADEV")
a1.set_title("ADEV: one source into two channels. White PM falls with the averaging: the\n"
             "unbroken recording gives both curves (pink) (oscillators: typical figures)",
             fontsize=9.5, color=INK, loc="left")
a1.legend(frameon=False, fontsize=7, loc="lower left"); style(a1)
a2.set_xscale("log"); a2.set_yscale("log"); a2.set_ylim(0.02, 3000)
a2.set_xlabel("averaging time tau (s)"); a2.set_ylabel("TDEV (ps)")
a2.set_title("TDEV: the board stays 2-4 decades below the oscillators\n"
             "(oscillators: tau x ADEV / sqrt 3)", fontsize=9.5, color=INK, loc="left")
a2.legend(frameon=False, fontsize=7, loc="upper left"); style(a2)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "longrun_stability.png"))
print("wrote longrun_series.png, longrun_stability.png")
