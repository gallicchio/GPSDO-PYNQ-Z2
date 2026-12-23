#!/usr/bin/env python3
"""Rev B's measurement floor under the thirteen units it measured: where is the board the
limiting factor, and where the oscillator?  The rev B version of ../floor_compare/.

    python3 floor_revb.py [UNITS_JSON]    # -> floor_revb_adev.png, floor_revb_tdev.png, a table

UNITS_JSON defaults to ../baseline_20261210/baseline.json (the basement, no GPS: each unit's own
oscillator); ../roof_20261210/roof.json gives the GPS-locked roof (outputs get a _roof suffix).

The units: each unit alone, from the three-cornered hat (baseline.py's hat_best).  Below 1 s:
10 ms bins; from 1 s: 100 ms means of the session joined into one record.

The rev B floor, ONE channel (a same-source pair / sqrt 2, the median of the six pairs):
  - ../revb_longrun/cont_20261126T063133Z.json: one source split into units 1, 2, 10, 11, 4 h
    unbroken, every transition.  Below 1 s its 10 ms bins; from 1 s its 100 ms means, the
    units' own binning, so ADEV compares like with like (white PM's ADEV depends on the bin).
  - beyond that record (tau > 4800 s): ../revb_longrun/longrun.json "quiet", 76 h of 20 s means
    every 5 minutes.  For ADEV the white PM of 100 ms means is added back to it, as
    ../floor_compare/floor_plot.py does for its logs.
The other floors, for reference, one channel too, from ../floor_compare/floor_compare.json:
rev A within one helper buffer (300 s and the quiet night N3b) and the RFSoC 4x2 null (one
LBE-1421 split into two ADCs, 8.5 h outdoors).  Their ADEV is at 10 ms bins throughout, so right
of 1 s it sits about sqrt(10) above what 100 ms means would give.  TDEV does not depend on the
bin there.
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, "..")
UJ = sys.argv[1] if len(sys.argv) > 1 else os.path.join(A, "baseline_20261210", "baseline.json")
SUFFIX = "_roof" if "roof" in os.path.basename(UJ) else ""
R = json.load(open(UJ))
CONT = json.load(open(os.path.join(A, "revb_longrun", "cont_20261126T063133Z.json")))
LONG = json.load(open(os.path.join(A, "revb_longrun", "longrun.json")))
FC = json.load(open(os.path.join(A, "floor_compare", "floor_compare.json")))
SAME = ("2-1", "11-10", "10-1", "11-1", "10-2", "11-2")
S2 = np.sqrt(2.0)
NAMES = {int(k): v.replace("ZYT GPSDO 2019 (Samsung)", "ZYT-Samsung GPSDO 2019")   # roof.display_name
         for k, v in R["names"].items()}
REF = R["refs"][0]                                 # the hat's join check: 13 (Rb) or 11 (TF)

SLOT = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]
GROUPS = [("Drone candidates", [2, 4, 3, 5]),
          ("Lab GPSDOs and the Rb", [8, 11, 12, 1, 13]),
          ("The others", [7, 6, 9, 10])]
COLOR = {u: SLOT[i] for _, us in GROUPS for i, u in enumerate(us)}
INK, MUTED, GRID, RFC = "#0b0b0b", "#898781", "#e1e0d9", "#b0aea6"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#c3c2b7", "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.titlesize": 9.5, "axes.titlelocation": "left",
                     "axes.titlecolor": INK, "legend.frameon": False, "legend.fontsize": 7,
                     "figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb",
                     "savefig.facecolor": "#fcfcfb"})


def arr(v):
    return np.array([np.nan if q is None else q for q in v], dtype=float)


def med(curves):
    """Median over pairs of [tau, value] curves, on the first one's taus."""
    t = np.array(curves[0][0])
    return t, np.median([np.interp(t, c[0], c[1]) for c in curves], axis=0)


# ---- rev B floor, one channel ------------------------------------------------------------------
T_JOIN = 1000.0      # the unbroken record to here (T/14), the long run's quiet stretch beyond


def revb_floor(kind):
    """(tau, one channel's floor) with 100 ms means from 1 s, the same at 10 ms bins
    throughout (the references' bandwidth), and the quiet stretch's hours."""
    P = CONT["pairs"]
    t10, d10 = med([P[k]["bins10ms"][kind] for k in SAME])
    t01, d01 = med([P[k]["bins100ms"][kind] for k in SAME])
    Q = {k: v for k, v in LONG["quiet"].items() if k in SAME and v and kind in v}
    tq, dq0 = med([Q[k][kind] for k in Q])
    lq = tq > T_JOIN

    def tail(tb, db):                     # the quiet stretch, at the bandwidth of (tb, db)
        if kind == "tdev":
            return dq0[lq] * 1e12
        a_w = float(np.median((db * tb)[(tb >= 1) & (tb <= 100)]))   # white PM: ADEV x tau
        return np.sqrt(dq0[lq] ** 2 + (a_w / tq[lq]) ** 2)
    s, l = t10 < 1.0, (t01 >= 1.0) & (t01 <= T_JOIN)
    t = np.r_[t10[s], t01[l], tq[lq]]
    d = np.r_[d10[s], d01[l], tail(t01, d01)] / S2
    k10 = t10 <= T_JOIN
    tc = np.r_[t10[k10], tq[lq]]
    dc = np.r_[d10[k10], tail(t10, d10)] / S2
    return t, d, tc, dc, Q["2-1"]["hours"]


def revb_cophased(kind, pair="10-1"):
    """Rev B's one co-phased pair (REVC_NOTES C3), one channel, 10 ms bins throughout: the
    like-for-like partner of rev A's 2-1."""
    c = CONT["pairs"][pair]["bins10ms"][kind]
    t, d = np.array(c[0]), np.array(c[1])
    q = LONG["quiet"][pair][kind]
    tq, dq = np.array(q[0]), np.array(q[1])
    k, lq = t <= T_JOIN, tq > T_JOIN
    if kind == "tdev":
        dq = dq * 1e12
    else:
        a_w = float(np.median((d * t)[(t >= 1) & (t <= 100)]))
        dq = np.sqrt(dq ** 2 + (a_w / tq) ** 2)
    return np.r_[t[k], tq[lq]], np.r_[d[k], dq[lq]] / S2


def reva_floor(kind):
    t, d = np.array(FC["ddmtd_short"]["2-1"][kind][0]), np.array(FC["ddmtd_short"]["2-1"][kind][1])
    k = (t >= 0.0095) & (t <= 30.0)        # a single 300 s recording: to T/10, past which it dips
    t, d = t[k], d[k]
    n = FC["ddmtd_logs"]["overnight_20261009T1714Z"]["2-1"][kind]
    t2, d2 = np.array(n[0]), np.array(n[1])
    k2 = t2 >= 240
    if kind == "adev":
        a_w = float(np.median((d * t)[(t >= 0.1) & (t <= 10)]))
        d2 = np.sqrt(d2 ** 2 + (a_w / t2) ** 2)
    sc = 1e12 if kind == "tdev" else 1.0
    return t * 1.0, d * sc / S2, t2[k2], d2[k2] * sc / S2


def rfsoc_floor(kind):
    c = FC["rfsoc_sky"]["ADC_A-ADC_D"][kind]
    t, d = np.array(c[0]), np.array(c[1])
    k = t >= 0.01
    return t[k], d[k] * (1e12 if kind == "tdev" else 1.0) / S2


# ---- the units -----------------------------------------------------------------------------------
JOIN_OK = 10e3 if REF == 13 else 20e3      # ps, as plot_baseline.py (against the Rb) and plot_roof.py


def long_ok(u):
    k = "%d-%d" % (u, REF) if u != REF else ("8-%d" % REF if REF == 13 else "12-%d" % REF)
    return R["long"].get(k, {}).get("worst_join_ps", 1e9) < JOIN_OK


def unit(u, kind):
    H = R["hat"]
    sc = 1e12 if kind == "tdev" else 1.0
    ts = np.array(H["short"]["taus"])
    vs = arr(H["short"][kind].get(str(u), [None] * len(ts))) * sc
    tl = np.array(H["long"]["taus"])
    vl = arr(H["long"][kind].get(str(u), [None] * len(tl))) * sc
    s, l = ts < 1.0, (tl >= 1.0) & long_ok(u)
    return np.r_[ts[s], tl[l]], np.r_[vs[s], vl[l]], ts[s].max() if s.any() else 1.0


def at(t, d, tt):
    """The floor at taus tt, log-log interpolated (nan outside)."""
    ok = np.isfinite(d) & (d > 0)
    lt, ld = np.log10(t[ok]), np.log10(d[ok])
    out = 10 ** np.interp(np.log10(tt), lt, ld, left=np.nan, right=np.nan)
    return out


# ---- the figure ----------------------------------------------------------------------------------
def figure(kind):
    tb, db, tc, dc, hrs = revb_floor(kind)
    ta, da, ta2, da2 = reva_floor(kind)
    tr, dr = rfsoc_floor(kind)
    tp, dp = revb_cophased(kind)
    where = ("the basement, no GPS: each unit's own oscillator" if not SUFFIX
             else "the roof, GPS-locked")
    fig, axs = plt.subplots(2, 3, figsize=(16, 10.2), dpi=130, sharex=True,
                            gridspec_kw=dict(height_ratios=[2.4, 1], hspace=0.06, wspace=0.06))
    fig.subplots_adjust(top=0.86)
    rows = []
    for col, (gname, us) in enumerate(GROUPS):
        ax, bx = axs[0, col], axs[1, col]
        hs, hu = [], []
        hs += ax.plot(tb, db, color=INK, lw=2.6, zorder=2,
                      label="rev B floor: the median of six pairs, one channel")
        if kind == "adev":
            hs += ax.plot(tc[tc >= 1], dc[tc >= 1], color=INK, lw=1.0, ls="--", zorder=2,
                          label="the same at 10 ms bins: compare the thin lines with this")
        href = ax.plot(tp, dp, color="#5a5953", lw=1.2, zorder=1,
                       label="rev B's co-phased pair (10-1), 10 ms bins")
        ax.plot(ta, da, color=MUTED, lw=1.4, ls=":", zorder=1)
        href += ax.plot(ta2, da2, color=MUTED, lw=1.4, ls=":", zorder=1,
                        label="rev A's co-phased pair (2-1), 10 ms bins")
        href += ax.plot(tr, dr, color=RFC, lw=1.4, ls="--", zorder=1,
                        label="RFSoC 4x2 null, 10 ms bins")
        bx.axhspan(0.3, 3.0, color="#e9e8e1", lw=0, zorder=0)
        bx.axhline(1.0, color=INK, lw=1.2, zorder=1)
        for u in us:
            t, v, _ = unit(u, kind)
            ok = np.isfinite(v)
            if not ok.any():
                continue
            hu += ax.plot(t, v, color=COLOR[u], lw=1.6, marker="o", ms=2.5, zorder=3,
                          label="%d  %s" % (u, NAMES[u]) + ("" if long_ok(u) else "  (to 1 s)"))
            f = at(tb, db, t[ok])        # a gap where the hat cannot separate the unit stays a gap
            bx.plot(t, v / at(tb, db, t), color=COLOR[u], lw=1.4, marker="o", ms=2.2, zorder=3)
            rows.append((u, t[ok], v[ok], v[ok] / f))
        for a in (ax, bx):
            a.set_xscale("log"); a.set_yscale("log")
            a.grid(True, which="major", color=GRID, lw=0.7); a.set_axisbelow(True)
            a.axvline(1.0, color=MUTED, lw=0.6, ls=":")
            a.set_xlim(7e-3, 1.2e5)
        ax.set_title(gname)
        if kind == "adev":
            ax.set_ylim(1e-17, 1e-7)
            ax.text(0.85, 5e-8, "10 ms bins", ha="right", va="top", fontsize=7, color=MUTED)
            ax.text(1.18, 5e-8, "100 ms means", ha="left", va="top", fontsize=7, color=MUTED)
        else:
            ax.set_ylim(1e-2, 1e6)
        bx.set_ylim(0.4, 3e3)
        bx.text(1.0e5, 0.62, "shaded: within 3x of the floor, board-limited", fontsize=7, color=MUTED,
                ha="right", va="center")
        bx.set_xlabel("averaging time tau (s)")
        # top to bottom as the traces: by each curve's mean log height
        hu = sorted(hu, key=lambda h: -np.nanmean(np.log(np.asarray(h.get_ydata(), float))))
        ax.legend(handles=hu, loc="lower left" if kind == "adev" else "upper left",
                  bbox_to_anchor=(0.0, 0.04) if kind == "adev" else None, fontsize=7)
        if col == 0:
            fig.legend(handles=hs + href, loc="upper left", bbox_to_anchor=(0.07, 0.935), ncol=3,
                       fontsize=7.5, columnspacing=2.5)
        if col:
            ax.tick_params(labelleft=False); bx.tick_params(labelleft=False)
    axs[0, 0].set_ylabel("overlapping ADEV" if kind == "adev" else "TDEV (ps)")
    axs[1, 0].set_ylabel("unit / rev B floor")
    what = "Overlapping ADEV" if kind == "adev" else "TDEV"
    bw = ("Bins: 10 ms left of 1 s, 100 ms means right of it, for the units and the floor alike, "
          "so ADEV steps down there for both." if kind == "adev" else
          "TDEV hardly depends on the bin size: one curve throughout.")
    fig.suptitle(
        "%s of each unit alone (three-cornered hat; %s, %.1f h) over rev B's own floor.\n"
        "Floor: one oscillator split into four channels, a pair's noise / sqrt 2 = one channel; "
        "4 h unbroken to %d s, then the bench run's %.0f h quiet stretch (20 s means every 5 min).\n%s"
        % (what, where, R["long"][next(iter(R["long"]))]["hours"], T_JOIN, hrs, bw),
        x=0.07, y=1.02, ha="left", fontsize=10, color=INK)
    fn = os.path.join(HERE, "floor_revb_%s%s.png" % (kind, SUFFIX))
    fig.savefig(fn, bbox_inches="tight")
    plt.close(fig)
    return tb, db, rows


def ratio(r):
    if r < 10:
        return "%.1f" % r
    if r < 1000:
        return "%.0f" % r
    e = int(np.floor(np.log10(r)))
    return "%.0fe%d" % (r / 10 ** e, e) if round(r / 10 ** e) < 10 else "1e%d" % (e + 1)


def table(kind, tb, db, rows):
    taus = (0.01, 0.1, 1.0, 10.0, 100.0, 1000.0, 10000.0)
    fmt = (lambda v: "%.1e" % v) if kind == "adev" else (lambda v: "%.2g" % v)
    print("\n%s%s, one channel: rev B floor, then each unit as a multiple of the floor" %
          (kind.upper(), " (ps)" if kind == "tdev" else ""))
    print("| | " + " | ".join("%g s" % t for t in taus) + " |")
    print("|---" * (len(taus) + 1) + "|")
    print("| rev B floor | " + " | ".join(fmt(float(at(tb, db, np.array([t]))[0])) for t in taus) + " |")
    for u, t, v, r in sorted(rows):
        cells = []
        for tt in taus:
            k = np.argmin(np.abs(np.log10(t) - np.log10(tt)))
            cells.append(ratio(r[k]) if abs(np.log10(t[k] / tt)) < 0.15 else "")
        print("| %d %s | " % (u, NAMES[u]) + " | ".join(cells) + " |")


if __name__ == "__main__":
    for kind in ("adev", "tdev"):
        table(kind, *figure(kind))
