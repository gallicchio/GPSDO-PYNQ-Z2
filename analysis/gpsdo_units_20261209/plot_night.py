#!/usr/bin/env python3
"""night.py's night.json as three figures.

    python3 plot_night.py      # -> freq_wander.png, stability.png, psd.png

freq_wander.png  each unit's fractional frequency against the Rb (unit 13) over the
                 night, about its own mean (in the panel's title): the 5-minute points
                 (20 s means) and, where the unbroken recording has the unit, its 60 s
                 means.  The Rb's own panel shows it against the TM-4 and the TF: a
                 wiggle in both is the Rb's.  The temperatures beneath, each as a change
                 from its first reading.
stability.png    ADEV and TDEV of each unit ALONE (three-cornered hat; night.py), by
                 group.  Lines: 20 s recordings averaged (to 5 s), or the unbroken
                 recording (8, 10, 11, 13), or the hourly 300 s recordings (2-5, a hat
                 among the four); dots: the 5-minute points (300 s up; open dots where the
                 phase between points is not known to the cycle).  Grey: the board's own
                 floor per channel (the 2026-11-26 splitter run, 10 ms bins).
psd.png          the PSD of each unit's fractional frequency S_y(f), alone, from the same
                 data sets, with the power-law slopes for reading it.
"""
import datetime as dt
import json, os, sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "night.json")))
FLOOR = json.load(open(os.path.join(HERE, "..", "revb_longrun", "cont_20261126T063133Z.json")))
NAMES = {int(k): v for k, v in R["names"].items()}

# categorical slots (dataviz reference palette), fixed per unit within its group
SLOT = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"]
GROUPS = [("Drone candidates", [2, 4, 3, 5]),
          ("Lab GPSDOs and the Rb", [8, 11, 12, 1, 13]),
          ("The others", [7, 6, 9, 10])]
COLOR = {u: SLOT[i] for _, us in GROUPS for i, u in enumerate(us)}
INK, MUTED, GRID, FLOORC = "#0b0b0b", "#898781", "#e1e0d9", "#b5b4ad"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#c3c2b7", "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.titlesize": 9, "axes.titlelocation": "left",
                     "axes.titlecolor": INK, "legend.frameon": False, "legend.fontsize": 7.5,
                     "figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb",
                     "savefig.facecolor": "#fcfcfb"})
PST = dt.timezone(dt.timedelta(hours=-8), "PST")
when = lambda t: [dt.datetime.fromtimestamp(float(x), PST) for x in np.atleast_1d(t)]
# the HP 10811B oven test (GPSDO-PCB-Test-Setup.md), UTC
HP_EVENTS = [("2026-12-10T00:03:00Z", "24 V off"), ("2026-12-10T00:23:00Z", "SMB reseated"),
             ("2026-12-10T00:41:00Z", "24 V on")]
ts = lambda s: dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc).timestamp()


def label(u):
    return "%d  %s" % (u, NAMES[u])


def grid(ax):
    ax.grid(True, which="major", color=GRID, lw=0.7)
    ax.set_axisbelow(True)


def arr(v):
    return np.array([np.nan if q is None else q for q in v], dtype=float)


# ---------------------------------------------------------------------------
def cont_y60(k):
    """60 s mean fractional frequency of a continuous pair, and its times."""
    C = R["cont"]
    if not C or k not in C["pairs"]:
        return None
    y1 = np.array(C["pairs"][k]["y1"])
    n = len(y1) // 60
    y = y1[:n * 60].reshape(n, 60).mean(axis=1)
    t = C["t0"] + 0.5 + 60 * np.arange(n) + 30
    return t, y


def fig_wander():
    F = R["five"]
    fig = plt.figure(figsize=(16.5, 12), dpi=130)
    gs = fig.add_gridspec(4, 4, hspace=0.6, wspace=0.3)
    g3 = lambda v: "%.3g" % v if abs(v) < 100 else "%.0f" % v
    replug = ts(HP_EVENTS[-1][0])
    axes = []
    for row, (gname, us) in enumerate(GROUPS):
        us = [u for u in us if u != 13]
        for col, u in enumerate(us):
            ax = fig.add_subplot(gs[row, col], sharex=axes[0] if axes else None)
            axes.append(ax)
            k = "%d-13" % u
            if k not in F:
                ax.set_title(label(u) + "\n(no data)", color=MUTED)
                continue
            t, y = np.array(F[k]["t"]), np.array(F[k]["y"]) * 1e9
            cy = cont_y60(k)
            note = ""
            if u == 10:                  # the oven test has its own panel: here, after it
                late = t > replug + 300
                note = "\nfrom 5 min after the oven's 24 V went back on"
                t, y, cy = t[late], y[late], None
            m = y.mean()
            if cy is not None:
                ax.plot(when(cy[0]), cy[1] * 1e9 - m, color=COLOR[u], lw=0.9, alpha=0.55,
                        label="unbroken record, 60 s means")
            ax.plot(when(t), y - m, color=COLOR[u], lw=1.2, marker="o", ms=3,
                    label="every 5 min, 20 s means")
            drift = np.polyfit((t - t[0]) / 3600, y, 1)[0]
            ax.set_title("%s\n%s ppb vs Rb; span %s ppb; drift %+.2g ppb/h%s"
                         % (label(u), ("+" if m > 0 else "") + g3(m), g3(np.ptp(y)), drift, note),
                         fontsize=8.5)
            if col == 0:
                ax.set_ylabel("%s\nppb about the mean" % gname)
            if cy is not None:
                ax.legend(loc="lower right", fontsize=6.5)
            grid(ax)
    # the Rb's own panel
    ax = fig.add_subplot(gs[3, 0], sharex=axes[0])
    for k, ls, lab in (("8-13", "-", "Rb against the TM-4"), ("11-13", "--", "Rb against the TF")):
        if k in F:
            t, y = np.array(F[k]["t"]), -np.array(F[k]["y"]) * 1e9
            ax.plot(when(t), y - y.mean(), color=COLOR[13], lw=1.2, ls=ls, marker="o", ms=3, label=lab)
    ax.set_title("13  FE-5680A Rb (the reference)\nagainst the two best OCXO units")
    ax.set_ylabel("ppb about the mean")
    ax.legend(loc="best", fontsize=6.5)
    grid(ax)
    axes.append(ax)
    # the HP 10811B oven test at full scale
    ax = fig.add_subplot(gs[3, 1], sharex=axes[0])
    cy = cont_y60("10-13")
    if cy is not None:
        ax.plot(when(cy[0]), cy[1] * 1e6, color=COLOR[10], lw=1.2, label="unbroken record, 60 s means")
    t, y = np.array(F["10-13"]["t"]), np.array(F["10-13"]["y"]) * 1e6
    ax.plot(when(t), y, color=COLOR[10], lw=0, marker="o", ms=3, label="every 5 min, 20 s means")
    for s_, txt in HP_EVENTS:
        ax.axvline(when(ts(s_))[0], color=MUTED, lw=0.8, ls=":")
        ax.text(when(ts(s_))[0], 0.97, txt + " ", transform=ax.get_xaxis_transform(),
                fontsize=6.5, color=MUTED, rotation=90, va="top", ha="right")
    ax.set_title("10  HP 10811B: the oven-supply test\nfull scale, ppm vs Rb", fontsize=8.5)
    ax.set_ylabel("ppm")
    ax.legend(loc="lower right", fontsize=6.5)
    grid(ax)
    axes.append(ax)
    # temperatures
    ax = fig.add_subplot(gs[3, 2:], sharex=axes[0])
    T = R["temps"]
    b = np.array(T["board"])
    ax.plot(when(b[:, 0]), b[:, 1] - b[0, 1], color=INK, lw=1.2,
            label="board, mean of 8 (%.1f C at start)" % b[0, 1])
    for i, (pid, what) in enumerate((("1C28", "ambient (table)"), ("3A28", "ZYT-Samsung top"),
                                     ("0E28", "Vectron cans (2, 4)"), ("3928", "LBE-1421s (3, 5)"),
                                     ("6B28", "Rb case"))):
        p = np.array(T["probes"].get(pid, []))
        if len(p):
            ax.plot(when(p[:, 0]), p[:, 1] - p[0, 1], color=SLOT[i], lw=1.1,
                    label="%s %s (%.1f C)" % (pid, what, p[0, 1]))
    ax.set_title("Temperatures, change from the first reading")
    ax.set_ylabel("K")
    ax.legend(loc="upper left", ncol=1, fontsize=6.5)
    grid(ax)
    axes.append(ax)
    for ax in axes:
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M", tz=PST))
        ax.yaxis.get_major_formatter().set_useOffset(False)
    t0, t1 = R["first"], R["last"]
    if R["cont"]:
        t0 = min(t0, R["cont"]["t0"])
    axes[0].set_xlim(when(t0 - 300)[0], when(t1 + 300)[0])
    fig.suptitle("How each unit's 10 MHz wanders: fractional frequency against the FE-5680A Rb "
                 "(PST, %s; basement, no GPS: every unit free-running or in holdover)"
                 % dt.datetime.fromtimestamp(t1, PST).strftime("%Y-%m-%d"),
                 x=0.06, y=0.995, ha="left", fontsize=11, color=INK)
    fig.savefig(os.path.join(HERE, "freq_wander.png"), bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
def floor_curve(kind):
    P = FLOOR["pairs"]
    ks = [k for k in ("2-1", "11-10", "10-1", "11-1", "10-2", "11-2") if k in P]
    t = np.array(P[ks[0]]["bins10ms"][kind][0])
    d = np.median([np.interp(t, P[k]["bins10ms"][kind][0], P[k]["bins10ms"][kind][1]) for k in ks], axis=0)
    return t, d / np.sqrt(2)          # one channel's share of a pair


def curves_for(u, kind):
    """(taus, values, style) segments for one unit, ADEV dimensionless, TDEV in ps."""
    H = R["hat"]
    sc = 1e12 if kind == "tdev" else 1.0
    out = []
    if "cont" in H and str(u) in H["cont"][kind]:
        out.append((H["cont"]["taus"], arr(H["cont"][kind][str(u)]) * sc, "line"))
    else:
        if str(u) in H["short"][kind]:
            out.append((H["short"]["taus"], arr(H["short"][kind][str(u)]) * sc, "line"))
        if u in (2, 3, 4, 5) and "u2345" in H and str(u) in H["u2345"][kind]:
            t = np.array(H["u2345"]["taus"])          # beyond the 20 s recordings' reach
            v = arr(H["u2345"][kind][str(u)]) * sc
            out.append((t[t >= 5], v[t >= 5], "line"))
    if str(u) in H["five"][kind]:
        ok = R["five"].get("%d-13" % u, {}).get("unwrap_ok", False)
        out.append((H["five"]["taus"], arr(H["five"][kind][str(u)]) * sc, "dots" if ok else "open"))
    return out


def fig_stability():
    fig, axs = plt.subplots(2, 3, figsize=(15, 9.5), dpi=130)
    for col, (gname, us) in enumerate(GROUPS):
        for row, kind in enumerate(("adev", "tdev")):
            ax = axs[row, col]
            ft, fd = floor_curve(kind)
            ax.plot(ft, fd, color=FLOORC, lw=2.2, ls="-", zorder=1,
                    label="board floor, one channel (11-26 splitter run)")
            for u in us:
                first = True
                for t, v, style in curves_for(u, kind):
                    lab = label(u) if first else None
                    first = False
                    if style == "line":
                        ax.plot(t, v, color=COLOR[u], lw=1.6, label=lab, zorder=3)
                    else:
                        ax.plot(t, v, color=COLOR[u], lw=1.0, ls=":", marker="o", ms=4.5,
                                mfc=COLOR[u] if style == "dots" else "#fcfcfb", mew=1.2,
                                label=lab, zorder=3)
            ax.set_xscale("log"); ax.set_yscale("log")
            ax.set_xlim(0.008, 3e4)
            grid(ax); ax.grid(True, which="minor", color=GRID, lw=0.3)
            if row == 0:
                ax.set_title(gname)
                ax.set_ylim(1e-13, 1e-6)
                ax.legend(loc="upper right", fontsize=7)
            else:
                ax.set_ylim(1e-1, 1e5)
                ax.set_xlabel("tau (s)")
            if col == 0:
                ax.set_ylabel("overlapping ADEV" if row == 0 else "TDEV (ps)")
    fig.suptitle("Each unit alone (three-cornered hat), %s to %s PST.  Lines: 20 s recordings "
                 "averaged, or the unbroken recording (8, 10, 11, 13), or the hourly 300 s "
                 "recordings (2-5);\ndots: 5-minute points (open: phase between points not known "
                 "to the 100 ns cycle).  A gap is where the hat cannot separate the unit "
                 "(it is quieter than its references there)."
                 % (dt.datetime.fromtimestamp(R["first"], PST).strftime("%H:%M"),
                    dt.datetime.fromtimestamp(R["last"], PST).strftime("%H:%M")),
                 x=0.06, y=1.0, ha="left", fontsize=9.5, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(os.path.join(HERE, "stability.png"), bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
def psd_for(u):
    H = R["hat"]
    out = []
    if "cont" in H and str(u) in H["cont"]["psd"]:
        f = R["cont"]["pairs"]["8-13"]["psd"][0]
        out.append((f, arr(H["cont"]["psd"][str(u)]), "line"))
    else:
        if str(u) in H["short"]["psd"]:
            out.append((R["short"]["8-13"]["psd"][0], arr(H["short"]["psd"][str(u)]), "line"))
        if u in (2, 3, 4, 5) and "u2345" in H and str(u) in H["u2345"]["psd"]:
            k = "3-2" if "3-2" in R["u2345"] else "2-3"
            f = np.array(R["u2345"][k]["psd"][0])     # below the 20 s recordings' reach
            v = arr(H["u2345"]["psd"][str(u)])
            out.append((f[f < 0.05], v[f < 0.05], "line"))
    if "psd" in H["five"] and str(u) in H["five"]["psd"]:
        ok = R["five"].get("%d-13" % u, {}).get("unwrap_ok", False)
        out.append((R["five"]["8-13"]["psd"][0], arr(H["five"]["psd"][str(u)]), "dots" if ok else "open"))
    return out


def fig_psd():
    fig, axs = plt.subplots(1, 3, figsize=(15, 5.4), dpi=130, sharey=True)
    for col, (gname, us) in enumerate(GROUPS):
        ax = axs[col]
        for u in us:
            first = True
            for fr, p, style in psd_for(u):
                lab = label(u) if first else None
                first = False
                if style == "line":
                    ax.plot(fr, p, color=COLOR[u], lw=1.3, label=lab, zorder=3)
                else:
                    ax.plot(fr, p, color=COLOR[u], lw=1.0, ls=":", marker="o", ms=4.5,
                            mfc=COLOR[u] if style == "dots" else "#fcfcfb", mew=1.2, label=lab, zorder=3)
        # slope key: one decade from a common point, in the empty lower left
        fk = np.array([1.5e-5, 1.5e-4])
        for alpha, txt in ((2, "f^2  white PM"), (0, "f^0  white FM"), (-1, "f^-1  flicker FM"),
                           (-2, "f^-2  random-walk FM")):
            g = 1e-23 * (fk / fk[0]) ** alpha
            ax.plot(fk, g, color=MUTED, lw=0.9, zorder=0)
            ax.text(fk[1] * 1.15, g[1], txt, fontsize=6.5, color=MUTED, ha="left", va="center")
        ax.text(0.98, 0.03, "above ~3 Hz every unit rises together:\nthe board's own white PM, not the units",
                transform=ax.transAxes, fontsize=6.5, color=MUTED, ha="right", va="bottom")
        ax.set_xscale("log"); ax.set_yscale("log")
        ax.set_xlim(1e-5, 60); ax.set_ylim(1e-26, 1e-12)
        grid(ax); ax.grid(True, which="minor", color=GRID, lw=0.3)
        ax.set_title(gname)
        ax.set_xlabel("Fourier frequency f (Hz)")
        ax.legend(loc="upper right", fontsize=7)
    axs[0].set_ylabel("S_y(f), fractional frequency PSD (1/Hz)")
    fig.suptitle("The PSD of each unit's frequency wander, alone (three-cornered hat), drift removed.  "
                 "Lines: 20 s recordings averaged (0.05-50 Hz), the unbroken record (8, 10, 11, 13) "
                 "or the hourly 300 s recordings (2-5);\ndots: 5-minute points (below 1.7 mHz; "
                 "open: phase between points not known to the cycle).  "
                 "S_phi(f) at 10 MHz = (2 pi 10^7)^2 S_y(f) / (2 pi f)^2.",
                 x=0.06, y=1.02, ha="left", fontsize=9.5, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(os.path.join(HERE, "psd.png"), bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    fig_wander()
    fig_stability()
    fig_psd()
    print("wrote freq_wander.png, stability.png, psd.png")
