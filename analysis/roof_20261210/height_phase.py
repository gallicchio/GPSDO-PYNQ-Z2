#!/usr/bin/env python3
"""Does a unit's reported height move its 10 MHz?  The roof's counterpart of SimpleClock's Fig. 10
(Lau, Pollarolo & Mena-Parra, arXiv:2611.16023), which plots the B-C receiver clock bias against the
height difference hB - hC.  None of our receivers' clock bias is logged, so the 10 MHz phase is used
in its place: it is what reaches an experiment.

    python3 height_phase.py      # -> fig19_height_phase.png, fig19_height_phase_b.png, height_phase.txt

Phase: each unit against the ZYT-Samsung (12), whose receiver holds a fixed surveyed position, so the ZYT-Samsung's
clock is not moved by a height.  roof.py's cached chunks (100 ms means), joined as roof.py joins
them, then minute means.  Height: the receivers' own fixes (sky.py's parse()), minute means.  For the
pair of LBE-1421s, (3-12) - (5-12) = 3 - 5 against h3 - h5: the nearest thing to SimpleClock's B-C.
As in SimpleClock's Fig. 10, independent linear trends (with intercepts) are removed from both series
on their common minutes, nothing is smoothed and no outlier is rejected.  The height is drawn as
h/c in ns (1 m = 3.34 ns), so both series share one axis.

Stretches: a, 23:40Z Dec 10 - 06:52Z Dec 11 (7.2 h; the TM-4 in its factory Dynamic mode, its
height free) and b, the first 12 h from 11:40Z Dec 11 (the TM-4 in Static: its height is held and
it is left out).  r is the correlation at zero lag; the lag of the largest |r| within 60 min is
reported too, since a GPSDO's loop delays and smooths what its receiver sees.  Two slow curves
correlate easily over a few hours (temperature moves both through the day), so r is also given for
what changes within an hour: both series less their centred 61-minute running means ("r < 1 h").
"""
import calendar
import glob
import multiprocessing
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                          # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import roof as R                                         # noqa: E402
import sky as S                                          # noqa: E402

C_NS_PER_M = 1e9 / 299792458.0
REF = 12
# (channel, sky log name, label)
UNITS = [(1, "tm4313", "TM4313"), (3, "lbe1421_drone", "LBE-1421 drone"), (5, "lbe1421_cart", "LBE-1421 cart"),
         (7, "bg7tbl_green_silver", "BG7TBL green+silver"), (8, "tm4", "TM-4"), (11, "tf_gnssdo", "TF-GNSSDO-10")]
KEYS = ["%d-%d" % (u, REF) for u, _, _ in UNITS]
STRETCH = dict(a=("2026-12-10T23:40Z", "2026-12-11T06:52Z"), b=("2026-12-11T11:40Z", "2026-12-11T23:40Z"))
INK, MUTED, GRID = "#0b0b0b", "#898781", "#e1e0d9"
PH_COL, H_COL = "#c8432f", "#2a78d6"
NOTE = dict(
    a="Within an hour the TM4313 (-3.3 ns/m) and the TF-GNSSDO-10 (-5.3 ns/m) follow -h/c (-1/c = -3.34 ns/m, dashed "
      "in the right-hand panels). The TM-4 (factory Dynamic mode) let a 50 m height spike at 03:28Z\npass with no "
      "phase step: its loop is far slower than a minute. The LBE cart's r over the whole span is not a coupling: its "
      "phase swings by hundreds of ns while its height moves by about 1 m, and within an hour r = 0.14.",
    b="Within an hour the TM4313 (-3.3 ns/m) and the LBE drone (-3.5 ns/m) follow -h/c (-3.34 ns/m, dashed in the "
      "right-hand panels), and over the whole span the TM4313 (-4.5) and the TF-GNSSDO-10 (-3.5): a receiver's\nclock "
      "solution takes up a height error almost metre for metre. Both LBEs also swing with the morning's warming "
      "(16:40-18:00Z), which no height explains; the LBE cart's r over the span is that (its height sd 0.34 m).")


def utc(s):
    return calendar.timegm(__import__("time").strptime(s, "%Y-%m-%dT%H:%MZ"))


def one(fn):
    """A chunk's pairs against the ZYT-Samsung as 1 s means of the phase, on UTC (off + helper s)."""
    g = R.chunk(fn)
    if "error" in g:
        return None
    out = dict(n=g["n"], p={})
    for k in KEYS:
        u = k.split("-")[0]
        src, sign = (k, 1.0) if k in g["pairs"] else ("%d-%s" % (REF, u), -1.0)   # roof.py has 12-11, not 11-12
        if src in g["pairs"]:
            d = g["pairs"][src]
            t, x = np.asarray(d["t100"]), sign * np.asarray(d["x100"])
            m = len(x) // 10 * 10
            out["p"][k] = (g["off"] + t[:m].reshape(-1, 10).mean(axis=1), x[:m].reshape(-1, 10).mean(axis=1))
    return out


def join(segs):
    """roof.join with 1 s points: each chunk's whole-cycle offset continues the last 10 s line."""
    T, X = [], []
    for t, x in segs:
        if T and t[0] - T[-1][-1] < 30:
            pt, px = T[-1][-10:], X[-1][-10:]
            c = np.polyfit(pt - pt[-1], px, 1)
            pred = np.polyval(c, t[:10] - pt[-1])
            x = x + np.round(np.median(pred - x[:10]) / R.CYCLE) * R.CYCLE
        elif T:
            return None                                  # a gap: not joined across
        T.append(t)
        X.append(x)
    return np.concatenate(T), np.concatenate(X)


def minutes(t, v):
    k = np.floor(np.asarray(t) / 60)
    u, inv = np.unique(k, return_inverse=True)
    return (u * 60 + 30).astype(int), np.bincount(inv, v) / np.bincount(inv)


def detrend(t, v):
    return v - np.polyval(np.polyfit(t - t.mean(), v, 1), t - t.mean())


def highpass(g, w=61):
    """g (1 min grid, NaN for missing) less its centred w-minute running mean: what changes within an hour."""
    ok = np.isfinite(g)
    k = np.ones(w)
    num = np.convolve(np.where(ok, g, 0.0), k, "same")
    den = np.convolve(ok.astype(float), k, "same")
    out = g - num / np.maximum(den, 1)
    out[den < w / 2] = np.nan
    return out


def lagged(a, b, maxlag=60):
    """Largest |r| of a(t) against b(t - lag), lag in minutes (b leads for lag > 0), on a 1 min grid."""
    best = (0.0, 0)
    for L in range(-maxlag, maxlag + 1):
        x, y = (a[L:], b[:len(b) - L]) if L >= 0 else (a[:L], b[-L:])
        ok = np.isfinite(x) & np.isfinite(y)
        if ok.sum() > 60:
            r = np.corrcoef(x[ok], y[ok])[0, 1]
            if abs(r) > abs(best[0]):
                best = (float(r), L)
    return best


def main():
    run = R.RUN
    sess = max((d for d in glob.glob(os.path.join(run, "cont_*")) if os.path.isdir(d)),
               key=lambda d: len(glob.glob(os.path.join(d, "chunk_*.npz.bz2"))))
    files = sorted(glob.glob(os.path.join(sess, "chunk_*.npz.bz2")))
    t_hi = utc(STRETCH["b"][1]) + 120
    with multiprocessing.get_context("fork").Pool(min(24, os.cpu_count() or 4)) as pool:
        got = [g for g in pool.map(one, files, chunksize=4) if g]
        H = dict(zip([n for _, n, _ in UNITS], pool.map(S.parse, [n for _, n, _ in UNITS])))
    got.sort(key=lambda g: g["n"])
    lines = [__doc__.split("\n\n")[0].replace("\n", " "), ""]
    for name, (s0, s1) in STRETCH.items():
        ta, tb = utc(s0), utc(s1)
        rows = []
        ph, hh = {}, {}
        for u, log, lab in UNITS:
            k = "%d-%d" % (u, REF)
            segs = [g["p"][k] for g in got if k in g["p"] and g["p"][k][0][0] >= ta and g["p"][k][0][-1] <= tb]
            if len(segs) < 60:
                continue
            j = join(segs)
            if j is None:
                continue
            tm, xm = minutes(*j)
            pos = [(p[0], p[3]) for p in H[log]["pos"] if ta <= p[0] < tb]
            if len(pos) < 60:
                continue
            ht, hv = minutes(*zip(*pos))
            ph[u] = dict(zip(tm, xm / 1000.0))           # ns
            hh[u] = dict(zip(ht, hv))
        series = []
        for u, log, lab in UNITS:
            if u in ph:
                series.append((lab, ph[u], hh[u]))
        if 3 in ph and 5 in ph:
            series.append(("LBE drone - LBE cart (3-5)",
                           {t: ph[3][t] - ph[5][t] for t in ph[3] if t in ph[5]},
                           {t: hh[3][t] - hh[5][t] for t in hh[3] if t in hh[5]}))
        lines.append("stretch %s, %s to %s: phase against the ZYT-Samsung (minute means, ns) and the unit's height (m), "
                     "independent linear trends removed" % (name, s0, s1))
        lines.append("%-28s %6s %8s %8s %8s %7s %9s %9s %6s %8s %10s" % (
            "unit", "min", "sd ph ns", "sd h m", "sd h/c", "r", "slope", "best r", "lag", "r < 1 h", "slope<1h"))
        out = []
        for lab, P, Hd in series:
            common = sorted(t for t in P if t in Hd)
            if len(common) < 60:
                continue
            t = np.array(common, dtype=float)
            p = detrend(t, np.array([P[c] for c in common]))
            h = detrend(t, np.array([Hd[c] for c in common]))
            sd_h = float(np.std(h))
            if sd_h < 1e-3:                               # a held position: nothing to correlate
                lines.append("%-28s %6d %8.2f   held position (sd %.4f m): left out" % (lab, len(t), np.std(p), sd_h))
                continue
            r = float(np.corrcoef(p, h)[0, 1])
            slope = float(np.polyfit(h, p, 1)[0])        # ns per m
            grid = np.arange(t[0], t[-1] + 1, 60)
            pg = np.full(len(grid), np.nan)
            hg = np.full(len(grid), np.nan)
            ii = ((t - t[0]) / 60).astype(int)
            pg[ii], hg[ii] = p, h
            br, bl = lagged(pg, hg)
            ph_, hh_ = highpass(pg), highpass(hg)
            ok = np.isfinite(ph_) & np.isfinite(hh_)
            rh = float(np.corrcoef(ph_[ok], hh_[ok])[0, 1])
            sh = float(np.polyfit(hh_[ok], ph_[ok], 1)[0])
            lines.append("%-28s %6d %8.2f %8.2f %8.2f %7.2f %+8.2f/m %9.2f %+5d min %8.2f %+8.2f/m" % (
                lab, len(t), np.std(p), sd_h, sd_h * C_NS_PER_M, r, slope, br, bl, rh, sh))
            out.append((lab, t, p, h, r, slope, br, bl, rh, sh))
        lines.append("")
        if out:
            fig(out, name, s0, s1)
    lines.append("slope: the phase's regression on the height, ns per m (1 m of path = 3.34 ns).  lag > 0: "
                 "the height leads the phase.")
    txt = "\n".join(lines) + "\n"
    open(os.path.join(HERE, "height_phase.txt"), "w").write(txt)
    print(txt)


def fig(out, name, s0, s1):
    n = len(out)
    f, axs = plt.subplots(n, 2, figsize=(11, 1.75 * n + 0.9), gridspec_kw=dict(width_ratios=(3.2, 1)),
                          squeeze=False)
    t0 = utc(s0)
    for i, (lab, t, p, h, r, slope, br, bl, rh, sh) in enumerate(out):
        a, b = axs[i]
        hr = (t - t0) / 3600
        a.plot(hr, p, color=PH_COL, lw=0.9, label="10 MHz phase against the ZYT-Samsung")
        a.plot(hr, h * C_NS_PER_M, color=H_COL, lw=0.9, label="height / c")
        a.axhline(0, color=GRID, lw=0.6, zorder=0)
        a.set_ylabel("ns", color=MUTED)
        a.text(0.0, 1.03, "%s    r = %.2f at zero lag (largest |r| %.2f at %+d min); within an hour r = %.2f, "
               "%+.1f ns/m" % (lab, r, br, bl, rh, sh),
               transform=a.transAxes, va="bottom", fontsize=8, color=INK)
        a.set_xlim(0, (utc(s1) - t0) / 3600)
        b.scatter(h, p, s=3, color=INK, alpha=0.35, lw=0)
        hh = np.linspace(h.min(), h.max(), 2)
        b.plot(hh, np.polyval(np.polyfit(h, p, 1), hh), color=PH_COL, lw=1)
        b.plot(hh, -C_NS_PER_M * (hh - h.mean()) + p.mean(), color=MUTED, lw=0.9, ls="--")
        b.text(0.0, 1.03, "slope %+.1f ns/m" % slope, transform=b.transAxes, va="bottom", fontsize=8, color=INK)
        b.set_ylabel("phase, ns", color=MUTED)
        for ax in (a, b):
            ax.grid(True, color=GRID, lw=0.5)
            ax.tick_params(labelsize=7.5)
            for sp in ("top", "right"):
                ax.spines[sp].set_visible(False)
    axs[-1][0].set_xlabel("hours from %s (UTC)" % s0.replace("T", " "), color=MUTED)
    axs[-1][1].set_xlabel("height, m", color=MUTED)
    f.suptitle("Phase against reported height, minute means, linear trends removed (stretch %s)" % name,
               x=0.01, y=0.992, ha="left", fontsize=10, color=INK)
    a0 = axs[0][0]
    f.legend(handles=[plt.Line2D([], [], color=PH_COL, lw=1.2), plt.Line2D([], [], color=H_COL, lw=1.2),
                      plt.Line2D([], [], color=MUTED, lw=1, ls="--")],
             labels=["10 MHz phase against the ZYT-Samsung", "height / c", "-1/c (right)"],
             loc="upper right", bbox_to_anchor=(1.0, 0.978), ncol=3, fontsize=8, frameon=False)
    import textwrap
    f.text(0.01, 0.005, textwrap.fill(NOTE.get(name, "").replace("\n", " "), 200), fontsize=7.5, color=INK,
           va="bottom")
    f.tight_layout(rect=(0, 0.035, 1, 0.965))
    f.savefig(os.path.join(HERE, "fig19_height_phase%s.png" % ("" if name == "a" else "_b")), dpi=130)
    plt.close(f)


if __name__ == "__main__":
    main()
