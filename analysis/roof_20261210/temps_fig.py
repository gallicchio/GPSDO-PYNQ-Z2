#!/usr/bin/env python3
"""Temperatures on the roof for the whole run, and the sun (fig20_temps.png): the board's mean and
the five probes (temps.txt, through roof.py), the outside air (KPOC, Brackett Field, and Open-Meteo's
model) and the sun on a flat surface (Open-Meteo's shortwave radiation, W/m2), with the stretches,
the settings changes and the visits marked.

    python3 temps_fig.py [roof_X.json]

The temperatures come from the newest roof JSON (by default the roof*.json last written), whose
"temps" run from the start of the recording to its last chunk, whatever its stretch.  The sun is on
its own panel under the temperatures, sharing the time axis: two quantities, two scales, two panels.
"""
import datetime as dt
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
if len(sys.argv) > 1:
    os.environ["ROOF_JSON"] = sys.argv[1]
else:
    os.environ["ROOF_JSON"] = os.path.basename(max(glob.glob(os.path.join(HERE, "roof*.json")),
                                                   key=os.path.getmtime))
import plot_roof as P                                    # noqa: E402
import update_roof                                       # noqa: E402  (its STRETCHES)
import matplotlib.dates as mdates                        # noqa: E402
import matplotlib.pyplot as plt                          # noqa: E402
from matplotlib.patches import Patch                     # noqa: E402
import numpy as np                                       # noqa: E402

OUT = "fig20_temps.png"
utc = lambda *a: dt.datetime(*a, tzinfo=dt.timezone.utc).timestamp()
# Settings changes after the first night (SETTINGS_TESTS.md); plot_roof.CHANGES has the first night's.
# Each is drawn only once the data reach it.
TESTS = [(utc(2026, 12, 14, 0, 0, 0), "drone LBE-1421 (3) to FLL"),
         (utc(2026, 12, 15, 0, 0, 4), "drone back to PLL"),
         (utc(2026, 12, 15, 1, 0, 0), "cart LBE-1421 (5) to FLL"),
         (utc(2026, 12, 16, 1, 0, 0), "cart back to PLL"),
         (utc(2026, 12, 16, 2, 0, 0), "ZYT (12) to holdover"),
         (utc(2026, 12, 16, 14, 0, 0), "ZYT back to GPS")]
TC = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]       # the five probes, plot_roof's order


def main():
    R = P.R
    T = R["temps"]
    board = np.array(T["board"])
    t0, t1 = board[0, 0], board[-1, 0]
    fig, (ax, axS) = plt.subplots(2, 1, figsize=(14, 7.6), dpi=130, sharex=True,
                                  gridspec_kw=dict(height_ratios=[3, 1], hspace=0.08))
    for a in (ax, axS):
        P.shade_gaps(a)
        P.grid(a)
    for (pid, nm), c in zip(P.PROBES.items(), TC):
        d = np.array(T.get("probes", {}).get(pid, []))
        if len(d):
            ax.plot(P.when(d[:, 0]), d[:, 1], color=c, lw=1.1, label=nm)
    ax.plot(P.when(board[:, 0]), board[:, 1], color=P.INK, lw=1.6, label="board (mean of its 8 sensors)")
    (ot, oT), (mt, mT), (st, sS) = P.weather()
    ko, km, ks = ot >= t0 - 900, mt >= t0 - 900, st >= t0 - 900
    if ko.any():
        ax.plot(P.when(ot[ko]), oT[ko], "o--", ms=2.6, color=P.MUTED, lw=0.8, label="outside air, KPOC (hourly)")
    if km.any():
        ax.plot(P.when(mt[km]), mT[km], color=P.MUTED, lw=1.0, ls=":", label="outside air, Open-Meteo")
    ax.set_ylabel("deg C")
    # the stretches, along the top; the settings changes, dashed
    tr = ax.get_xaxis_transform()
    for tag, a, b, what in update_roof.STRETCHES:
        a = update_roof.ts(a)
        b = update_roof.ts(b) if b else t1
        if a >= t1:
            continue
        b = min(b, t1)
        ax.annotate("", (mdates.date2num(P.when(a)[0]), 1.015), (mdates.date2num(P.when(b)[0]), 1.015),
                    xycoords=tr,
                    arrowprops=dict(arrowstyle="|-|", color=P.MUTED, lw=0.8, shrinkA=0, shrinkB=0,
                                    mutation_scale=3))
        ax.text(P.when((a + b) / 2)[0], 1.03, "stretch %s" % (tag[1:] or "a"), transform=tr,
                ha="center", va="bottom", fontsize=7.5, color=P.INK)
    # every settings change, numbered at the top (changes under 3 h apart share one label), listed
    # under the figure; plot_roof.shade_gaps has drawn the first night's lines already
    ch = [c for c in P.CHANGES + TESTS if t0 <= c[0] <= t1]
    for t, what in TESTS:
        if t0 <= t <= t1:
            for a in (ax, axS):
                a.axvline(P.when(t)[0], color=P.MUTED, lw=0.8, ls="--", zorder=1)
    groups = []
    for i, (t, what) in enumerate(ch):
        if groups and t - ch[groups[-1][-1]][0] < 3 * 3600:
            groups[-1].append(i)
        else:
            groups.append([i])
    for g in groups:
        tm = np.mean([ch[i][0] for i in g])
        lab = "%d" % (g[0] + 1) if len(g) == 1 else "%d-%d" % (g[0] + 1, g[-1] + 1)
        ax.text(P.when(tm)[0], 0.975, lab, transform=tr, ha="center", va="top", fontsize=7.5, color=P.INK,
                bbox=dict(boxstyle="round,pad=0.25", fc="#fcfcfb", ec=P.MUTED, lw=0.6), zorder=5)
    notes = ["%d %s %s" % (i + 1, P.when(t)[0].strftime("%b %-d %H:%M"), what) for i, (t, what) in enumerate(ch)]
    if ks.any():
        axS.fill_between(P.when(st[ks]), 0, sS[ks], color=P.SUNC, alpha=0.35, lw=0)
        axS.plot(P.when(st[ks]), sS[ks], color=P.SUNC, lw=1.0)
    axS.set_ylim(0, 800)
    axS.set_ylabel("sun on a flat\nsurface (W/m2)")
    # the legend in the traces' own order, top to bottom (Jason, 2026-12-14): each line's mean over the
    # span every line covers, on one grid (KPOC is hourly and starts earlier, so its own mean would mislead)
    hh, ll = ax.get_legend_handles_labels()
    xy = []
    for h in hh:
        x = mdates.date2num(np.asarray(h.get_xdata()))
        y = np.asarray(h.get_ydata(), dtype=float)
        k = np.isfinite(x) & np.isfinite(y)
        xy.append((x[k], y[k]))
    g = np.linspace(max(x[0] for x, _ in xy), min(x[-1] for x, _ in xy), 4000)
    order = sorted(range(len(hh)), key=lambda i: -np.mean(np.interp(g, *xy[i])))
    hh, ll = [hh[i] for i in order], [ll[i] for i in order]
    hh.append(Patch(color=P.SHADE)); ll.append("not recorded")
    hh.append(Patch(color=P.VISITC)); ll.append("someone at the board")
    hh.append(plt.Line2D([], [], color=P.MUTED, lw=0.8, ls="--")); ll.append("a settings change")
    ax.legend(hh, ll, loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=7.5)
    P.time_axis(axS, t0, t1)
    lo, hi = P.when(t0 - 1800)[0], P.when(t1 + 1800)[0]
    axS.set_xlim(lo, hi)
    axS.set_xlabel("PST")
    # each day's board swing, in the title's second line
    days = {}
    for t, v in board:
        days.setdefault(P.when(t)[0].date(), []).append(v)
    sw = ", ".join("%s %.0f-%.0f" % (d.strftime("%b %-d"), min(v), max(v))
                   for d, v in sorted(days.items()) if len(v) > 20 * 60)
    ax.set_title("Temperatures on the roof, the whole run: %s\nthe board's mean, day by day (deg C, days "
                 "with 20 h or more): %s" % (P.span_text(t0, t1), sw), fontsize=10.5, color=P.INK, pad=26)
    if notes:
        fig.text(0.125, 0.0, "Settings changes (PST, SETTINGS_TESTS.md):  " + ";  ".join(notes), fontsize=7.2,
                 color=P.MUTED, ha="left", va="top", wrap=True)
    fig.savefig(os.path.join(HERE, OUT), bbox_inches="tight")
    print("wrote %s from %s" % (OUT, os.environ["ROOF_JSON"]))


if __name__ == "__main__":
    main()
