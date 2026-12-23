#!/usr/bin/env python3
"""baseline.py's baseline.json as the night's summary figures.

    python3 plot_baseline.py     # -> fig1_freq_wander.png  fig2_adev.png  fig3_tdev.png
                                 #    fig4_psd.png  fig5_time_error.png

fig1  each unit's fractional frequency against the Rb (unit 13), one point per 60 s chunk,
      over the whole night, in its own panel and scale, about its night mean (in the
      title).  The Rb's panel shows the TM-4 (8) and the TF (11) against it: what moves
      in both is the Rb.  Shaded: no recording (recorder restarts, the 1.2 bitstream).
      Bottom: the thermometers.
fig2  overlapping ADEV of each unit alone (three-cornered hat with the quietest pair of
      references at each tau), by group.  Below 1 s: 10 ms bins, every 60 s chunk of the
      main session averaged; from 1 s: that session joined into one record, 100 ms means.
      Grey: the board's floor, one channel.
fig3  TDEV, the same.
fig4  S_y(f) of each unit alone, the same data (the long record below 0.1 Hz).
fig5  the time error over the main session, each unit against the Rb, with its mean
      frequency and linear drift removed: what remains of the phase after a fit that a
      calibration could take out.
"""
import datetime as dt
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import matplotlib.transforms as mtransforms
from matplotlib.patches import Patch
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "roof_20261210"))
import devplot  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "baseline.json")))
FLOOR = json.load(open(os.path.join(HERE, "..", "revb_longrun", "cont_20261126T063133Z.json")))
NAMES = {int(k): v.replace("ZYT GPSDO 2019 (Samsung)", "ZYT-Samsung GPSDO 2019")   # roof.display_name
         for k, v in R["names"].items()}

SLOT = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"]
GROUPS = [("Drone candidates", [2, 4, 3, 5]),
          ("Lab GPSDOs and the Rb", [8, 11, 12, 1, 13]),
          ("The others", [7, 6, 9, 10])]
COLOR = {u: SLOT[i] for _, us in GROUPS for i, u in enumerate(us)}
INK, MUTED, GRID, FLOORC, SHADE = "#0b0b0b", "#898781", "#e1e0d9", "#b5b4ad", "#efeee9"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#c3c2b7", "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.titlesize": 9, "axes.titlelocation": "left",
                     "axes.titlecolor": INK, "legend.frameon": False, "legend.fontsize": 7.5,
                     "figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb",
                     "savefig.facecolor": "#fcfcfb"})
PST = dt.timezone(dt.timedelta(hours=-8), "PST")
when = lambda t: [dt.datetime.fromtimestamp(float(x), PST) for x in np.atleast_1d(t)]
PROBES = {"1C28": "ambient (table)", "3A28": "ZYT-Samsung top", "0E28": "Vectron cans (2, 4)",
          "3928": "LBE-1421s (3, 5)", "6B28": "Rb case (13)"}
MAIN = next(s for s in R["sessions"] if s["name"] == R["main_session"])
def span_text(t0, t1):
    a, b = when(t0)[0], when(t1)[0]
    if a.date() == b.date():
        return "%s to %s PST" % (a.strftime("%H:%M"), b.strftime("%H:%M"))
    return "%s to %s PST" % (a.strftime("%b %-d %H:%M"), b.strftime("%b %-d %H:%M"))


SPAN = span_text(R["sessions"][0]["first"], R["sessions"][-1]["last"])
MSPAN = span_text(MAIN["first"], MAIN["last"])


PAPER_FIGS = {"fig1_freq_wander", "fig2_adev_all", "fig3_tdev_all", "fig5_time_error"}


def save(fig, fn):
    """The PNG, and as basement_*.pdf in ../paper_figs/ the ones the paper will want."""
    stem = fn[:-4]
    devplot.save(fig, os.path.join(HERE, fn), "basement_" + stem if stem in PAPER_FIGS else None)


def label(u):
    return "%d  %s" % (u, NAMES[u])


def grid(ax):
    ax.grid(True, which="major", color=GRID, lw=0.7)
    ax.set_axisbelow(True)


def arr(v):
    return np.array([np.nan if q is None else q for q in v], dtype=float)


def pair_y(u, r):
    """(t, y) of unit u minus unit r, from whichever way round the pair was recorded."""
    k, s = ("%d-%d" % (u, r), 1.0) if "%d-%d" % (u, r) in R["y"] else ("%d-%d" % (r, u), -1.0)
    d = R["y"].get(k)
    if not d or not d["t"]:
        return None
    return np.array(d["t"]), s * np.array(d["y"])


# Times someone was at the bench (UTC): the drone candidates follow the warming (FINDINGS.md).
VISITS = [(dt.datetime(2026, 12, 10, 19, 10, tzinfo=dt.timezone.utc).timestamp(),
           dt.datetime(2026, 12, 10, 19, 45, tzinfo=dt.timezone.utc).timestamp())]
VISITC = "#f6dfa4"


def shade_visits(ax):
    for a, b in VISITS:
        ax.axvspan(when(a)[0], when(b)[0], color=VISITC, lw=0, zorder=0)


def shade_gaps(ax):
    shade_visits(ax)
    ss = sorted(R["sessions"], key=lambda s: s["first"])
    for a, b in zip(ss[:-1], ss[1:]):
        if b["first"] - a["last"] > 90:
            ax.axvspan(when(a["last"])[0], when(b["first"])[0], color=SHADE, lw=0, zorder=0)
    v12 = next((s["first"] for s in ss if s["gateware"] == "1.2"), None)
    if v12:
        ax.axvline(when(v12)[0], color=MUTED, lw=0.6, ls=":", zorder=0)


# ---------------------------------------------------------------------------
def bad_chunk_times():
    """Chunks where something upset the whole recording (all pairs jump together): the TM-4
    against the Rb, smooth to 0.01 ppb from minute to minute, more than 0.05 ppb off its
    running median.  Their times; every unit's point there is left out of fig1."""
    t, y = pair_y(8, 13)
    from scipy.ndimage import median_filter
    r = y - median_filter(y, 9, mode="nearest")
    return t[np.abs(r) > 0.05e-9]


def fig_wander():
    bad = bad_chunk_times()
    keep = lambda t: np.array([not np.any(np.abs(bad - v) < 30) for v in t], dtype=bool)
    fig = plt.figure(figsize=(17, 11.5), dpi=130)
    gs = fig.add_gridspec(4, 5, height_ratios=[1, 1, 1, 1.05], hspace=0.6, wspace=0.24, top=0.9, bottom=0.075)
    axs = []
    for row, (gname, us) in enumerate(GROUPS):
        for col, u in enumerate(us):
            ax = fig.add_subplot(gs[row, col], sharex=axs[0] if axs else None)
            axs.append(ax)
            shade_gaps(ax)
            if u == 13:
                for r in (8, 11):
                    t, y = pair_y(r, 13)
                    k = keep(t)
                    ax.plot(when(t[k]), -(y[k] - np.median(y[k])) * 1e9, ".", ms=1.6, color=COLOR[r],
                            rasterized=True)
                ax.set_title("13  %s\nagainst the TM-4 (blue), the TF (orange)" % NAMES[13], fontsize=8)
            else:
                t, y = pair_y(u, 13)
                k = keep(t)
                t, y = t[k], y[k]
                r = devplot.freq_panel(ax, when(t), y * 1e9, COLOR[u])
                ax.set_title(devplot.freq_title(label(u), r), fontsize=8)
                if u == 9:
                    ax.text(0.03, 0.04, "swings not yet understood;\nits channel also chatters",
                            transform=ax.transAxes, fontsize=6.5, color=INK, ha="left", va="bottom",
                            bbox=dict(boxstyle="round,pad=0.3", fc="#fcfcfb", ec="#d9d9d4", lw=0.7))
            grid(ax)
            ax.tick_params(labelsize=7)
            if col == 0:
                ax.set_ylabel("%s\ny - median (ppb)" % gname, fontsize=7.5)
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M", tz=PST))
            ax.xaxis.set_major_locator(mdates.HourLocator(byhour=range(0, 24, 4), tz=PST))
    axT = fig.add_subplot(gs[3, :4], sharex=axs[0])
    shade_gaps(axT)
    T = R.get("temps", {})
    tc = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]
    for (pid, nm), c in zip(PROBES.items(), tc):
        d = np.array(T.get("probes", {}).get(pid, []))
        if len(d):
            axT.plot(when(d[:, 0]), d[:, 1], color=c, lw=1.2, label=nm)
    if T.get("board"):
        d = np.array(T["board"])
        axT.plot(when(d[:, 0]), d[:, 1], color=MUTED, lw=1.2, label="board (mean of 8)")
    axT.set_ylabel("deg C")
    hh, ll = axT.get_legend_handles_labels()
    # the legend in the traces' own order, top to bottom (Jason, 2026-12-14): each line's mean
    k = sorted(range(len(hh)), key=lambda i: -np.nanmean(np.asarray(hh[i].get_ydata(), dtype=float)))
    hh, ll = [hh[i] for i in k], [ll[i] for i in k]
    hh += [Patch(color=SHADE), Patch(color=VISITC)]
    ll += ["not recorded (recorder\nrestarts while working on it)", "someone at the bench"]
    axT.legend(hh, ll, loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=7)
    v12 = next((x["first"] for x in sorted(R["sessions"], key=lambda x: x["first"]) if x["gateware"] == "1.2"), None)
    if v12:
        axT.text(when(v12)[0], 1.01, " gateware 1.2 from here", transform=mtransforms.blended_transform_factory(
            axT.transData, axT.transAxes), fontsize=7, color=MUTED, ha="left", va="bottom")
    axT.set_title("Thermometers")
    axT.set_xlabel("PST, Dec 9 to 10")
    grid(axT)
    fig.suptitle("Each unit's frequency against the FE-5680A Rb, one point a minute, each panel on its own scale, "
                 "undisciplined in the basement (no GPS): %s" % SPAN, x=0.125, y=0.965, ha="left", fontsize=11,
                 color=INK)
    fig.text(0.125, 0.018, "Each panel is about its median; triangles at an edge: minutes off its scale.  Left out: "
             "%d minutes in which the whole recording jumped.  1 ppb = 1e-9." % len(bad),
             fontsize=7.5, color=MUTED, ha="left", va="bottom")
    save(fig, "fig1_freq_wander.png")
    plt.close(fig)


# ---------------------------------------------------------------------------
def floor_curve(kind):
    P = FLOOR["pairs"]
    ks = [k for k in ("2-1", "11-10", "10-1", "11-1", "10-2", "11-2") if k in P]
    t = np.array(P[ks[0]]["bins10ms"][kind][0])
    d = np.median([np.interp(t, P[k]["bins10ms"][kind][0], P[k]["bins10ms"][kind][1]) for k in ks], axis=0)
    k = t <= 300                      # the floor run's longest taus rest on too few samples
    return t[k], d[k] / np.sqrt(2)


JOIN_OK = 10e3          # ps: a chunk join this far off the line (of 100 ns) is not trusted


def long_ok(u):
    """Is unit u's phase followed across the main session's chunk joins (against the Rb)?"""
    k = "%d-13" % u if u != 13 else "8-13"
    return R["long"].get(k, {}).get("worst_join_ps", 1e9) < JOIN_OK


def dev_curve(u, kind):
    """Bold parts: the 10 ms bins to 1 s, the 100 ms record from 1 s (a break between)."""
    H = R["hat"]
    sc = 1e12 if kind == "tdev" else 1.0
    ts, vs = np.array(H["short"]["taus"]), arr(H["short"][kind].get(str(u), [None] * len(H["short"]["taus"]))) * sc
    tl, vl = np.array(H["long"]["taus"]), arr(H["long"][kind].get(str(u), [None] * len(H["long"]["taus"]))) * sc
    (t1, v1), _, (t2, v2) = devplot.split(ts, vs, tl, vl, long_ok(u))
    return np.r_[t1, np.nan, t2], np.r_[v1, np.nan, v2]


def faint_curve(u, kind):
    """The 10 ms-bin estimate from 1 to 10 s, drawn thin and faint (devplot)."""
    if not long_ok(u):
        return np.array([]), np.array([])
    H = R["hat"]
    sc = 1e12 if kind == "tdev" else 1.0
    ts, vs = np.array(H["short"]["taus"]), arr(H["short"][kind].get(str(u), [None] * len(H["short"]["taus"]))) * sc
    return devplot.split(ts, vs, [], [], False)[1]


FAINT_NOTE = {"adev": "faint: the 10 ms bins carried on;\nabove the bold line = white phase noise",
              "tdev": "faint: the 10 ms bins carried on;\nTDEV averages white phase noise,\nso the two agree"}
GAP = ("a gap: the hat cannot separate the unit", dict(color="none"))


def fig_dev(kind, fn):
    fig, axs = plt.subplots(1, 3, figsize=(15, 5.6), dpi=130, sharey=True)
    ft, fd = floor_curve(kind)
    for col, (gname, us) in enumerate(GROUPS):
        ax = axs[col]
        ax.plot(ft, fd, color=FLOORC, lw=2.2, zorder=1,          # the floor's TDEV is in ps already
                label="board floor, one channel")
        for u in us:
            t, v = dev_curve(u, kind)
            ax.plot(t, v, color=COLOR[u], lw=1.6, marker="o", ms=2.5, zorder=3,
                    label=label(u) + ("" if long_ok(u) else "  (to 1 s)"))
            devplot.draw_faint(ax, *faint_curve(u, kind), COLOR[u])
        ax.set_xscale("log"); ax.set_yscale("log")
        ax.set_xlim(0.008, 2e4)
        if kind == "adev":
            ax.set_ylim(1e-13, 1e-7)
        else:
            ax.set_ylim(1e-1, 1e6)
        grid(ax); ax.grid(True, which="minor", color=GRID, lw=0.3)
        devplot.mark_1s(ax, INK, MUTED, fontsize=7, small=True)
        ax.set_title(gname)
        ax.set_xlabel("tau (s)")
        where = dict(loc="center left", bbox_to_anchor=(0.0, 0.72)) if kind == "tdev" else \
            dict(loc="lower right") if col == 0 else dict(loc="upper right", bbox_to_anchor=(1.0, 0.86))
        lg = devplot.ordered_legend(ax, fontsize=6.8, **where)
        ax.add_artist(lg)
        if col == 0:
            devplot.style_key(ax, [], "lower left" if kind == "adev" else "lower right", INK, fontsize=6.8,
                              extra=[devplot.faint_key(INK), GAP])
    axs[0].set_ylabel("overlapping ADEV" if kind == "adev" else "TDEV (ps)")
    what = "Overlapping ADEV" if kind == "adev" else "TDEV"
    fig.suptitle("%s of each unit alone (three-cornered hat), undisciplined in the basement: %s, %.1f h"
                 % (what, MSPAN, R["long"]["8-13"]["hours"]), x=0.06, y=0.99, ha="left", fontsize=10.5, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    save(fig, fn)
    plt.close(fig)


SHORT = {1: "TM4313", 2: "PLL-GPSDO tape", 3: "LBE-1421 drone", 4: "PLL-GPSDO no tape",
         5: "LBE-1421 cart", 6: "Amazon", 7: "BG7TBL green+silver", 8: "TM-4", 9: "PLL-GPSDO black box",
         10: "HP 10811B", 11: "TF-GNSSDO-10", 12: "ZYT-Samsung", 13: "FE-5680A Rb"}
GROUP_LS = ("-", (0, (5, 2.2)), (0, (6, 2, 1.2, 2)))    # drone candidates, lab, the others


def fig_dev_all(kind, fn):
    """Every unit on one axes, each labelled by a box with a line to its trace (../roof_20261210/labels.py);
    what applies to a place on the plot is written there."""
    import labels
    fig, ax = plt.subplots(figsize=(13, 8.4), dpi=130)
    ft, fd = floor_curve(kind)
    ax.plot(ft, fd, color=FLOORC, lw=2.2, zorder=1)
    curves, texts, colors, ranges = {"floor": (ft, fd)}, {"floor": "board floor, one channel"}, \
        {"floor": FLOORC}, {"floor": (None, None)}
    faint = {}
    for gi, (gname, us) in enumerate(GROUPS):
        for u in us:
            t, v = dev_curve(u, kind)
            ax.plot(t, v, color=COLOR[u], lw=1.6, ls=GROUP_LS[gi], marker="o", ms=2.2, zorder=3)
            tf, vf = faint[u] = faint_curve(u, kind)
            devplot.draw_faint(ax, tf, vf, COLOR[u])
            curves[u] = (np.r_[t, np.nan, tf], np.r_[v, np.nan, vf])
            texts[u] = "%d  %s%s" % (u, SHORT[u], "" if long_ok(u) else " (to 1 s)")
            colors[u] = COLOR[u]
            ranges[u] = (1.0, None) if long_ok(u) else (None, 1.0)
    H, sc = R["hat"], (1e12 if kind == "tdev" else 1.0)
    l1 = {u: (arr(H["long"][kind].get(str(u), [None]))[0] * sc) for u in faint}
    step = {u: faint[u][1][0] / l1[u] for u in faint if len(faint[u][1]) and long_ok(u)}
    step = {u: r for u, r in step.items() if np.isfinite(r)}
    if step:
        u = max(step, key=step.get) if kind == "adev" else (13 if 13 in step else min(step, key=step.get))
        curves["faint"], texts["faint"], colors["faint"] = faint[u], FAINT_NOTE[kind], MUTED
        ranges["faint"] = (1.6, 7.0)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlim(0.008, 2e4)
    if kind == "adev":
        ax.set_ylim(1e-13, 1e-7)
    else:
        ax.set_ylim(1e-1, 1e6)
    grid(ax); ax.grid(True, which="minor", color=GRID, lw=0.3)
    ax.set_xlabel("tau (s)")
    ax.set_ylabel("overlapping ADEV" if kind == "adev" else "TDEV (ps)")
    avoid = devplot.mark_1s(ax, INK, MUTED)
    avoid.append(devplot.style_key(ax, [("drone candidates", "-"), ("lab GPSDOs and the Rb", "--"),
                                        ("the others", "-.")],
                                   "lower left" if kind == "adev" else "lower right", INK, extra=[GAP]))
    what = "Overlapping ADEV" if kind == "adev" else "TDEV"
    ax.set_title("%s of each unit alone (three-cornered hat), undisciplined in the basement: %s, %.1f h"
                 % (what, MSPAN, R["long"]["8-13"]["hours"]), loc="left", fontsize=10.5, color=INK)
    fig.tight_layout()
    labels.place(ax, curves, texts, colors, ranges=ranges, avoid=avoid)
    save(fig, fn)
    plt.close(fig)


# ---------------------------------------------------------------------------
def fig_psd():
    H = R["hat"]
    fs, fl = np.array(H["short"]["f"]), np.array(H["long"]["f"])
    fig, axs = plt.subplots(1, 3, figsize=(15, 5.6), dpi=130, sharey=True)
    for col, (gname, us) in enumerate(GROUPS):
        ax = axs[col]
        for u in us:
            ps = arr(H["short"]["psd"].get(str(u), [None] * len(fs))) ** 2     # the hat keeps sqrt(S_y)
            pl = arr(H["long"]["psd"].get(str(u), [None] * len(fl))) ** 2
            lo = (fl < 0.1) & long_ok(u)
            f = np.r_[fl[lo], np.nan, fs[fs >= 0.1]]
            p = np.r_[pl[lo], np.nan, ps[fs >= 0.1]]
            ax.plot(f, p, color=COLOR[u], lw=1.3, zorder=3,
                    label=label(u) + ("" if long_ok(u) else "  (above 0.1 Hz only)"))
        # The slope guides: three-quarters of a decade long, in the empty lower left, so that neither
        # they nor their labels touch a curve or an axis
        fk = np.array([1.2e-4, 1.2e-4 * 10 ** 0.75])
        for alpha, txt in ((2, "f^2  white PM"), (0, "f^0  white FM"), (-1, "f^-1  flicker FM"),
                           (-2, "f^-2  random-walk FM")):
            g = 1.6e-25 * (fk / fk[0]) ** alpha
            ax.plot(fk, g, color=MUTED, lw=0.9, zorder=0)
            ax.text(fk[1] * 1.15, g[1], txt, fontsize=6.5, color=MUTED, ha="left", va="center")
        ax.set_xscale("log"); ax.set_yscale("log")
        ax.set_xlim(3e-5, 60); ax.set_ylim(1e-27, 1e-12)
        devplot.mark_split(ax, 0.1, "the whole session\n(100 ms means)", "10 ms bins,\neach minute",
                           INK, MUTED, fontsize=7, y=0.955, span=2.6)
        grid(ax); ax.grid(True, which="minor", color=GRID, lw=0.3)
        ax.set_title(gname)
        ax.set_xlabel("Fourier frequency f (Hz)")
        devplot.ordered_legend(ax, 0, loc="upper right", fontsize=7, bbox_to_anchor=(1.0, 0.83))
    axs[0].set_ylabel("S_y(f), fractional frequency PSD (1/Hz)\n"
                      "at 10 MHz, S_phi(f) = (2 pi 10^7)^2 S_y(f) / (2 pi f)^2", fontsize=8.5)
    fig.suptitle("The spectrum of each unit's frequency wander, alone (three-cornered hat), linear drift removed, "
                 "undisciplined in the basement: %s" % MSPAN, x=0.06, y=0.99, ha="left", fontsize=10.5, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    save(fig, "fig4_psd.png")
    plt.close(fig)


# ---------------------------------------------------------------------------
def fig_time_error():
    fig, axs = plt.subplots(1, 3, figsize=(15, 6.0), dpi=130)
    for col, (gname, us) in enumerate(GROUPS):
        ax = axs[col]
        rows = []
        for u in us:
            c = R["long"].get("%d-13" % u)
            if u != 13 and c and long_ok(u):             # the Rb itself is the zero line
                rows.append((u, np.array(c["x10_resid_ps"]) / 1e3, c["t10"]))
        big = max((np.abs(x).max() for _, x, _ in rows), default=0) > 3000        # this panel in us
        sc, unit = (1e-3, "\u00b5s") if big else (1.0, "ns")
        rows.sort(key=lambda q: -q[1][-len(q[1]) // 20:].mean())   # the traces' order at the right end
        for u, x, t in rows:
            ax.plot(when(t), sc * x, color=COLOR[u], lw=1.0, label="%s: rms %s %s" % (label(u), devplot.num(sc * np.std(x)), unit))
        ax.axhline(0, color=MUTED, lw=0.7, zorder=1)
        grid(ax)
        shade_visits(ax)
        ax.set_title(gname)
        ax.set_ylabel("time error against the Rb (%s)%s" % (
            unit, "\n1 ns is 108 deg at 300 MHz, 540 deg at 1.5 GHz" if col == 0 else ""), fontsize=8.5)
        ax.xaxis.set_major_locator(mdates.HourLocator(byhour=range(0, 24, 2), tz=PST))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M", tz=PST))
        ax.set_xlabel("PST")
        hh, ll = ax.get_legend_handles_labels()
        if col == 0:
            hh.append(Patch(color=VISITC)); ll.append("someone at the bench: the room warmed, and these followed it")
        ax.legend(hh, ll, loc="upper left", fontsize=7.5, bbox_to_anchor=(-0.01, -0.13), borderaxespad=0)
    fig.suptitle("Each unit's time error against the Rb, mean frequency and linear drift fitted out, 10 s means, "
                 "undisciplined in the basement: %s" % MSPAN, x=0.01, y=0.985, ha="left", fontsize=11, color=INK)
    fig.subplots_adjust(left=0.05, right=0.99, top=0.89, bottom=0.27, wspace=0.17)
    save(fig, "fig5_time_error.png")
    plt.close(fig)


if __name__ == "__main__":
    import multiprocessing
    with multiprocessing.get_context("fork").Pool(7) as pool:        # one worker a figure
        for r in [pool.apply_async(f, a) for f, a in (
                (fig_wander, ()), (fig_dev, ("adev", "fig2_adev.png")), (fig_dev, ("tdev", "fig3_tdev.png")),
                (fig_dev_all, ("adev", "fig2_adev_all.png")), (fig_dev_all, ("tdev", "fig3_tdev_all.png")),
                (fig_psd, ()), (fig_time_error, ()))]:
            r.get()
    print("wrote fig1-fig5")
