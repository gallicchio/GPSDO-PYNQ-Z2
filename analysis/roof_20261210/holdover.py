#!/usr/bin/env python3
"""The antennas unplugged: how far each unit's time runs off without GPS (fig21_holdover.png,
holdover.txt).

    python3 holdover.py

At the takedown Jason unplugged every antenna, one after another in the dark, at 05:57-05:59Z Dec 21
(21:57-21:59 PST Dec 20), and the units recorded on, powered, until the TM-4 was power-cycled at
07:26:32Z: 88 minutes.  It was not a gentle test: the cover had come off an hour before, so the units
sat in the open night air (the board at 12-15 C), and the probe on the Vectron cans was moved.

Every GPSDO is adrift, so the clock to judge them by is the free-running Rb (13).  Its frequency is
taken against the mean of the ZYT-Samsung, the TM-4 and the TF while they were locked and the Rb's case
was at 19-20 C (CAL), before its fan was moved at 05:15Z; the fan was back by 06:03Z and the case at
21-22 C from 06:10Z.  How well that predicts is measured, not assumed: the same fit and the same wait,
slid over the nights of stretch e, against the same three units locked (the grey band: rms).  The HP
10811B, the second free-running unit, judges the ZYT-Samsung and the TM-4 as a check.

A unit's zero is its mean over the last 30 s before the first receiver lost its fix (FIRST).
"""
import calendar
import glob
import multiprocessing
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("ROOF_JSON", "roof_b.json")        # plot_roof's colours and names
import numpy as np                                        # noqa: E402
import roof                                               # noqa: E402

T = lambda s: calendar.timegm(time.strptime("2026-12-21T" + s, "%Y-%m-%dT%H:%M:%S"))
CAL = (T("04:00:00"), T("05:14:00"))
FIRST = T("05:57:20")                                     # the ZYT-Samsung: "PLL unlocked (Holdover)"
END = T("07:26:20")
CHUNKS = (14580, 14790)
LOCKED = (12, 8, 11)
# when each receiver said it had lost its fix, and in what words (the serial logs)
LOST = {12: ("05:57:20", "FFOM: PLL unlocked (Holdover)"), 5: ("05:57:27", "GGA fix 0"),
        3: ("05:57:32", "GGA fix 0"), 7: ("05:57:45", "GGA fix 0"), 1: ("05:57:49", "GGA fix 0"),
        8: ("05:57:57", "#65 alarm, then #80 9 to 5"), 11: ("05:59:09", "clock state: holdover")}
STILL = (4, 9)                                            # no sign of losing GPS (main() prints the evidence)
AT = (1, 5, 10, 30, 60, 88)                               # minutes


def chunks():
    fs = [f for f in sorted(glob.glob(os.path.join(roof.RUN, "cont_*", "chunk_*.npz.bz2")))
          if CHUNKS[0] <= int(os.path.basename(f).split("_")[1].split(".")[0]) <= CHUNKS[1]]
    with multiprocessing.get_context("fork").Pool(8) as pool:
        got = pool.map(roof.chunk, fs)
    return sorted((g for g in got if "error" not in g), key=lambda g: g["n"])


def series(got, u, r):
    """(UTC s, ns) of unit u minus unit r, the chunks joined; and the worst join (ns)."""
    k, s = ("%d-%d" % (u, r), 1.0) if "%d-%d" % (u, r) in got[-1]["pairs"] else ("%d-%d" % (r, u), -1.0)
    t, x, mis = roof.join([(g["pairs"][k]["t100"], g["pairs"][k]["x100"]) for g in got if k in g["pairs"]])
    starts = [g["pairs"][k]["t100"][0] + got[0]["off"] for g in got if k in g["pairs"]][1:]
    return t + got[0]["off"], s * x / 1e3, max(abs(m) for m, a in zip(mis, starts) if FIRST <= a < END) / 1e3


def predict(t, x, t0):
    """x less the line fitted CAL-long, the same time before t0 as CAL is before FIRST, and less its mean over the
    30 s before t0."""
    a, b = (t0 - (FIRST - c) for c in CAL)
    k = (t >= a) & (t < b)
    if k.sum() < 0.9 * np.ptp(CAL) / np.median(np.diff(t)):
        return None
    q = np.polyfit(t[k] - t0, x[k], 1)
    y = x - np.polyval(q, t - t0)
    z = (t >= t0 - 30) & (t < t0)
    return y - y[z].mean() if z.any() else None


def reference_error(R, r):
    """The free-running unit r against the mean of LOCKED, the same prediction from every half hour of
    stretch e's nights (20:00-05:00 PST, 90 minutes ahead) -> (s ahead, rms ns, number)."""
    L = R["long"]
    t = np.asarray(L["12-11"]["t10"], float)
    ph = []
    for u in LOCKED:
        k, s = ("%d-%d" % (r, u), 1.0) if "%d-%d" % (r, u) in L else ("%d-%d" % (u, r), -1.0)
        ph.append(s * np.interp(t, L[k]["t10"], L[k]["x10_ps"]) / 1e3)
    x = np.mean(ph, axis=0)
    ah = np.arange(60, 5341, 60.0)
    E = []
    for t0 in np.arange(np.ceil(t[0] / 1800) * 1800 + 7200, t[-1] - 5400, 1800):
        if not (time.gmtime(t0 - 8 * 3600).tm_hour >= 20 or time.gmtime(t0 - 8 * 3600).tm_hour < 5):
            continue
        y = predict(t, x, t0)
        if y is not None:
            E.append(np.interp(t0 + ah, t, y))
    E = np.array(E)
    return ah, np.sqrt(np.mean(E ** 2, axis=0)), len(E)


def main():
    import plot_roof as P
    import labels
    plt = P.plt
    got = chunks()
    R = roof.load(os.path.join(HERE, "roof_e.json"))
    te, fr, jn = {}, {}, {}
    # the Rb's and the HP's rate against the locked mean over CAL
    rate = {}
    for r in (13, 10):
        v = []
        for u in LOCKED:
            t, x, _ = series(got, u, r)
            k = (t >= CAL[0]) & (t < CAL[1])
            v.append(np.polyfit(t[k] - FIRST, x[k], 1)[0])      # ns/s of u - r
        rate[r] = float(np.mean(v))
    for u in range(1, 13):
        if u == 10:
            continue
        for r in (13, 10):
            t, x, j = series(got, u, r)
            x = x - rate[r] * (t - FIRST)
            z = (t >= FIRST - 30) & (t < FIRST)
            te[u, r] = (t, x - x[z].mean())
            jn[u, r] = j
        t, x = te[u, 13]
        m = np.arange(CAL[0], END, 60.0)
        xm = np.interp(np.r_[m, m[-1] + 60], t, x)
        fr[u] = (m + 30, np.diff(xm) / 60.0)                    # ppb: ns/s
    band = {r: reference_error(R, r) for r in (13, 10)}

    out = [__doc__.split("\n\n")[0].replace("\n", " "), "",
           "first receiver without a fix 21:57:20 PST Dec 20 (05:57:20Z Dec 21); to 23:26:20 PST, %.1f min" % ((END - FIRST) / 60),
           "time error in ns against the Rb, its rate from %s-%sZ (locked, before the takedown touched it)" % (
               time.strftime("%H:%M", time.gmtime(CAL[0])), time.strftime("%H:%M", time.gmtime(CAL[1]))), "",
           "%-34s" % "unit" + "".join("%11s" % ("%d min" % a) for a in AT) + "   mean ppb   its own report (UTC)"]
    order = sorted((u for u in range(1, 13) if u != 10), key=lambda u: abs(np.interp(END, *te[u, 13])))
    for u in order:
        t, x = te[u, 13]
        v = [np.interp(min(FIRST + 60 * a, END), t, x) for a in AT]
        out.append("%2d %-31s" % (u, P.SHORT[u]) + "".join("%11.4g" % q for q in v)
                   + "   %+8.3f   %s" % (v[-1] / (60.0 * AT[-1]), "no sign of losing GPS (below)" if u in STILL else
                                          "%s %s" % LOST[u] if u in LOST else "no serial output"))
    for r, nm in ((13, "the Rb"), (10, "the HP")):
        ah, e, n = band[r]
        out.append("%-34s" % ("%s as the clock, rms (%d nights' trials)" % (nm, n)) [:34]
                   + "".join("%11.4g" % np.interp(60 * a, ah, e) for a in AT))
    out += ["", "the check with the HP 10811B as the clock instead, ns at 88 min: "
            + ", ".join("%s %+.3g" % (P.SHORT[u], np.interp(END, *te[u, 10])) for u in LOCKED)]
    # units 4 and 9: no drift; 4 keeps its minute-to-minute scatter, and 9 does not start its basement sweep
    out += ["", "minute-to-minute frequency, ppb (rms step / sqrt 2), and mean: 05:05-05:57Z, antennas on | 06:02-07:26Z, off"]
    for u in order:
        m, y = fr[u]
        a, b = (m > T("05:05:00")) & (m < FIRST), (m > T("06:02:00")) & (m < END)
        s = lambda k: (np.sqrt(np.mean(np.diff(y[k]) ** 2) / 2), y[k].mean())
        out.append("%2d %-20s %8.3f %+9.3f  | %8.3f %+9.3f" % ((u, P.SHORT[u]) + s(a) + s(b)))
    out += ["", "worst chunk join without GPS, ns (past 50 a cycle, 100 ns, could be miscounted): " + ", ".join("%d %.1f" % (u, jn[u, 13]) for u in sorted(order))]
    txt = "\n".join(out) + "\n"
    open(os.path.join(HERE, "holdover.txt"), "w").write(txt)
    print(txt)

    # the figure
    fig, (ax, af) = plt.subplots(1, 2, figsize=(15, 7.2), dpi=130, gridspec_kw=dict(width_ratios=[1.15, 1]))
    ah, e, _ = band[13]
    ax.fill_between(ah / 60, 0.1, e, color=P.FLOORC, alpha=0.35, lw=0, zorder=1)
    curves, texts, colors = {}, {}, {}
    ls = {u: P.GROUP_LS[i] for i, (_, us) in enumerate(P.GROUPS) for u in us}
    tq = np.r_[np.arange(30, 300, 10), np.geomspace(300, END - FIRST, 160)]
    for u in order:
        t, x = te[u, 13]
        # |time error|, 20 s means so that a crossing of zero is a dip and not a spike
        y = np.abs([x[(t >= FIRST + q - 10) & (t < FIRST + q + 10)].mean() for q in tq])
        c = P.MUTED if u in STILL else P.COLOR[u]
        ax.plot(tq / 60, y, color=c, lw=1.1 if u in STILL else 1.7, ls=ls[u], zorder=2 if u in STILL else 3)
        curves[u], colors[u] = (tq / 60, y), c
        end = np.interp(END, t, x)
        amt = "%+.1f ms" % (end / 1e6) if abs(end) >= 1e6 else "%+.0f \u00b5s" % (end / 1e3) if abs(end) >= 1e4 else \
            "%+.1f \u00b5s" % (end / 1e3) if abs(end) >= 1e3 else "%+.0f ns" % end
        texts[u] = "%d  %s%s, %s" % (u, P.SHORT[u], " (still on GPS?)" if u in STILL else "", amt)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlim(0.5, 100); ax.set_ylim(1, 5e6)
    ax.set_yticks([1, 10, 100, 1e3, 1e4, 1e5, 1e6], ["1 ns", "10 ns", "100 ns", "1 \u00b5s", "10 \u00b5s", "100 \u00b5s", "1 ms"])
    ax.set_xticks([1, 3, 10, 30, 88], ["1", "3", "10", "30", "88"])
    ax.minorticks_off()
    P.grid(ax)
    ax.set_xlabel("minutes since the first receiver lost its fix (21:57:20 PST Dec 20)")
    ax.set_ylabel("|time error|, against the Rb")
    ax.set_title("How far each unit's 10 MHz ran off (labels: at 88 min)", fontsize=10, color=P.INK)
    fc, ft, fk = {}, {}, {}
    for u in [u for g in P.GROUPS for u in g[1]]:
        if u not in fr:
            continue
        m, y = fr[u]
        c = P.MUTED if u in STILL else P.COLOR[u]
        af.plot((m - FIRST) / 60, y, color=c, lw=1.0 if u in STILL else 1.4, ls=ls[u], zorder=2 if u in STILL else 3)
        fc[u], ft[u], fk[u] = ((m - FIRST) / 60, y), "%d  %s" % (u, P.SHORT[u]), c
    af.axvspan((T("05:57:20") - FIRST) / 60, (T("05:59:09") - FIRST) / 60, color=P.MUTED, alpha=0.35, lw=0, zorder=1)
    tr = af.get_xaxis_transform()
    top = af.text(3, 0.985, "the antennas come off", transform=tr, fontsize=8, color=P.INK, va="top")
    af.set_yscale("symlog", linthresh=0.2, linscale=0.9)
    af.set_ylim(-200, 1000)
    tk = [-100, -10, -1, -0.1, 0, 0.1, 1, 10, 100]
    af.set_yticks(tk, ["%g" % v for v in tk])
    af.set_xlim(-20, (END - FIRST) / 60 + 1)
    P.grid(af)
    af.set_xlabel("minutes since the first receiver lost its fix")
    af.set_ylabel("frequency against the Rb, 1 min means (ppb; linear within \u00b10.2)")
    af.set_title("Their frequency, before and after", fontsize=10, color=P.INK)
    fig.suptitle("Holdover: every antenna unplugged at 21:57-21:59 PST Dec 20, the units in the open night air: 88 minutes without GPS",
                 x=0.01, y=0.985, ha="left", fontsize=11, color=P.INK)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    note = ax.text(0.02, 0.98, "grey area: how far the Rb itself strays in this time\n(rms, the same prediction on the nights "
                   "of Dec 15-20)\n\na dip: the time error passes through zero",
                   transform=ax.transAxes, fontsize=8, color=P.INK, ha="left", va="top")
    labels.place(ax, curves, texts, colors, avoid=[note])
    labels.place(af, fc, ft, fk, ranges={u: (25, 86) for u in fc}, avoid=[top])
    P.save(fig, "fig21_holdover", "")
    plt.close(fig)
    print("wrote fig21_holdover.png")


if __name__ == "__main__":
    main()
