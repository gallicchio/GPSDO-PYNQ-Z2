#!/usr/bin/env python3
"""Figures for rev B's first night, against rev A (run revb_night.py first).

    python3 plot_revb.py      # -> revb_vs_reva_tdev.png, revb_night_series.png

TDEV: rev A's curves are floor_compare.json's -- the 300 s recording (short tau) and
N3b, its 14 h quiet night (overnight_20261009T1714Z, long tau).  Rev B's are this
night's: the median over the 110 recordings of each 20 s recording's TDEV (short tau)
and the 20 s means every 5 minutes (long tau).  Colour is the revision, the line
style the pair: same helper buffer solid, across buffers dashed.
"""
import json, os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
A = json.load(open(os.path.join(HERE, "..", "floor_compare", "floor_compare.json")))
R = json.load(open(os.path.join(HERE, "revb_night.json")))
N3B = "overnight_20261009T1714Z"

# the reference palette's first two categorical slots (dataviz skill, palette.md)
BLUE, ORANGE = "#2a78d6", "#eb6834"
INK, MUTED, GRID = "#1f1f1e", "#6b6a64", "#e4e3de"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
                     "axes.spines.right": False})


def reva(pair):
    s = A["ddmtd_short"][pair]["tdev"]
    l = A["ddmtd_logs"][N3B][pair]["tdev"]
    return (np.array(s[0]), np.array(s[1]) * 1e12), (np.array(l[0]), np.array(l[1]) * 1e12)


def revb(pair):
    p = R["pairs"][pair]
    sh = sorted((float(k), v) for k, v in p["short"]["tdev_ps"].items() if v == v)
    l = p["long"]["tdev"]
    return ((np.array([k for k, _ in sh]), np.array([v for _, v in sh])),
            (np.array(l[0]), np.array(l[1]) * 1e12))


fig, ax = plt.subplots(figsize=(7.5, 5.2), dpi=150)
series = [("rev A, same buffer (2 - 1)", reva("2-1"), ORANGE, "-", "s"),
          ("rev A, across buffers (10 - 1)", reva("10-1"), ORANGE, "--", "s"),
          ("rev B, same buffer (2 - 1)", revb("2-1"), BLUE, "-", "o"),
          ("rev B, across buffers (10 - 1)", revb("10-1"), BLUE, "--", "o")]
for name, (short, long_), c, ls, mk in series:
    for k, (t, d) in enumerate((short, long_)):
        ax.plot(t, d, color=c, ls=ls, lw=2, marker=mk, ms=4, markevery=max(1, len(t) // 8),
                label=name if k == 0 else None)

# direct labels where the four curves are apart (at the right-hand end they cross)
for name, (short, long_), c, ls, mk in series:
    at_tau, dy = {"rev A, same buffer (2 - 1)": (20.0, -12),
                  "rev A, across buffers (10 - 1)": (2.0, 12),
                  "rev B, same buffer (2 - 1)": (2.0, -10),
                  "rev B, across buffers (10 - 1)": (2.0, 10)}[name]
    t, d = short
    y = float(np.exp(np.interp(np.log(at_tau), np.log(t), np.log(d))))
    ax.annotate(name.replace(" (", "\n("), (at_tau, y), xytext=(4, dy), textcoords="offset points",
                va="center", fontsize=7.5, color=INK)
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xlabel("averaging time tau (s)"); ax.set_ylabel("TDEV (ps)")
ax.set_xlim(1e-3, 3e5)
ax.grid(True, which="major", color=GRID, lw=0.8); ax.set_axisbelow(True)
ax.set_title("One 10 MHz source into two channels: the board's own floor\n"
             "rev A: 300 s recording + N3b, a 14 h night (Oct 2026).  "
             "Rev B: 20 s every 5 min, 9 h (Nov 24)",
             fontsize=9.5, color=INK, loc="left")
ax.legend(frameon=False, fontsize=8.5, loc="lower left")
fig.tight_layout()
fig.savefig(os.path.join(HERE, "revb_vs_reva_tdev.png"))

# the night itself: each pair's 20 s mean, less its first value, and the board temperature
fig, (a1, a2) = plt.subplots(2, 1, figsize=(7.5, 5.6), dpi=150, sharex=True,
                             gridspec_kw=dict(height_ratios=(2.2, 1)))
order = [("2-1", BLUE, "-"), ("10-1", ORANGE, "-"), ("11-1", "#1baf7a", "-"),
         ("11-10", "#6250d6", "-")]
t0 = None
for k, c, ls in order:
    p = R["pairs"][k]
    t = np.array(p["series"]["t"]); m = np.array(p["series"]["mean_ps"])
    t0 = t0 or t[0]
    h = (t - t0) / 3600.0
    a1.plot(h, m - m[0], color=c, lw=1.6, ls=ls, label="%s  (%s)" % (k, p["what"]))
    a1.annotate(k, (h[-1], m[-1] - m[0]), xytext=(5, 0), textcoords="offset points",
                va="center", fontsize=8, color=INK)
p = R["pairs"]["2-1"]
a2.plot((np.array(p["series"]["t"]) - t0) / 3600.0, p["series"]["temp_C"], color=MUTED, lw=1.6)
a1.set_ylabel("pair phase change (ps)"); a2.set_ylabel("board mean (C)")
a2.set_xlabel("hours from 07:10 UTC, 2026-11-24 (23:10 PST)")
for a in (a1, a2):
    a.grid(True, color=GRID, lw=0.8); a.set_axisbelow(True)
a1.legend(frameon=False, fontsize=8, ncol=2, loc="upper left")
a1.set_title("Rev B, first night: four splitter pairs (20 s means every 5 min) and the "
             "eight TMP1075s' mean", fontsize=9.5, color=INK, loc="left")
fig.tight_layout()
fig.savefig(os.path.join(HERE, "revb_night_series.png"))
print("wrote revb_vs_reva_tdev.png, revb_night_series.png")
