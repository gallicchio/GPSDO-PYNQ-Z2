#!/usr/bin/env python3
"""The unbroken recording (continuous.py's cont_<UTC>.json) as one figure: continuous.png.

    python3 plot_continuous.py [cont_<UTC>.json]

left    the six splitter pairs' phase over the whole recording, 10 s means, each about its own
        mean and spaced apart; the board's mean temperature beneath
right   flight-window wander (GPSDO_COMPARISON_PLAN.md section 1): the rms of the 1 s mean
        phase in a window of T minutes, mean removed, median and 95th percentile over every
        window and pair, against what a flight at 1.4 GHz can afford
"""
import datetime as dt
import glob, json, os, sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "revb_night2"))
import night2 as N2                 # noqa: E402  (RN.temps)
fn = sys.argv[1] if len(sys.argv) > 1 else sorted(glob.glob(os.path.join(HERE, "cont_*.json")))[-1]
K = json.load(open(fn))
P = K["pairs"]
SAME = ["2-1", "11-10", "10-1", "11-1", "10-2", "11-2"]
C = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"]
INK, MUTED, GRID = "#1f1f1e", "#6b6a64", "#e4e3de"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
                     "axes.spines.right": False})
PST = dt.timezone(dt.timedelta(hours=-8), "PST")
t0 = K["wall0"]
when = lambda t: [dt.datetime.fromtimestamp(float(x), PST) for x in np.atleast_1d(t)]

fig = plt.figure(figsize=(12, 5.4), dpi=150)
gs = fig.add_gridspec(2, 2, height_ratios=[3.2, 1], width_ratios=[1.35, 1], hspace=0.08, wspace=0.22)
a1, a3, a2 = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[:, 1])
for i, k in enumerate(SAME):
    x = np.array(P[k]["series_1s"])
    n = len(x) // 10
    x10 = x[:n * 10].reshape(n, 10).mean(axis=1)
    tt = t0 + 5 + 10 * np.arange(n)
    a1.plot(when(tt), x10 - x10.mean() - 1.5 * i, color=C[i], lw=0.9, label=k)
a1.set_ylabel("pair phase, 10 s means (ps)\neach about its own mean, 1.5 ps apart")
a1.set_title("One unbroken %.1f h recording: the splitter\non units 1, 2, 10, 11 (%s)"
             % (P["2-1"]["hours"], K["dir"]), fontsize=9.5, color=INK, loc="left")
a1.legend(frameon=False, fontsize=8, ncol=6, loc="upper left", bbox_to_anchor=(0, 1.0))
a1.set_ylim(-9.5, 1.8)
a1.tick_params(labelbottom=False)
for ax in (a1, a3, a2):
    ax.grid(True, which="major", color=GRID, lw=0.8)
T = N2.RN.temps(os.path.join(HERE, "..", "..", "gateware", "board", "night3_20261125T1606Z"))
s = (T[:, 0] >= t0 - 300) & (T[:, 0] <= t0 + P["2-1"]["hours"] * 3600 + 300)
a3.plot(when(T[s, 0]), T[s, 1:].mean(axis=1), color=INK, lw=1.2)
a3.set_ylabel("board (C)")
a3.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M", tz=PST))
a3.set_xlabel("PST, 2026-11-25/26")

M = [1, 3, 10, 30, 60]
for kind, ls, lab in (("mean_rms", "-", "mean removed"), ("slope_rms", "--", "mean and slope removed")):
    med = np.array([[P[k]["windows"][str(m)][kind]["p50"] for m in M] for k in SAME])
    p95 = np.array([[P[k]["windows"][str(m)][kind]["p95"] for m in M] for k in SAME])
    a2.fill_between(M, med.min(0), p95.max(0), color=C[0] if ls == "-" else C[1], alpha=0.15, lw=0)
    a2.plot(M, np.median(med, 0), color=C[0] if ls == "-" else C[1], lw=2, ls=ls,
            marker="o", ms=4, label="board, %s: median (band to the worst pair's 95th pct)" % lab)
a2.axhline(1e12 * 10 / 360 / 1.4e9, color=MUTED, lw=1.1, ls="-.")
a2.text(1.05, 1e12 * 10 / 360 / 1.4e9 * 1.15, "10 deg at 1.4 GHz (19.8 ps)", fontsize=8, color=MUTED)
a2.axhline(1e12 * 1 / 360 / 1.4e9, color=MUTED, lw=1.1, ls=":")
a2.text(1.05, 1e12 * 1 / 360 / 1.4e9 * 1.15, "1 deg at 1.4 GHz (2.0 ps)", fontsize=8, color=MUTED)
a2.set_xscale("log"); a2.set_yscale("log"); a2.set_ylim(0.1, 50)
a2.set_xticks(M); a2.set_xticklabels([str(m) for m in M])
a2.set_xlabel("flight window T (min)")
a2.set_ylabel("rms phase in the window, 1 s means (ps)")
a2.set_title("Flight-window wander: what the board adds to a flight's\n"
             "phase record (1 s averaging)", fontsize=9.5, color=INK, loc="left")
a2.legend(frameon=False, fontsize=7.5, loc="upper left")
fig.savefig(os.path.join(HERE, "continuous.png"), bbox_inches="tight")
print("wrote continuous.png")
