#!/usr/bin/env python3
"""Figures for rev B's second night (run night2.py first).

    python3 plot_night2.py     # -> noise_vs_offset.png, stability.png, night2_series.png

noise_vs_offset  each pair's rms per transition against where its mean phase offset falls
                 on the 2-count (24.68 ps) grid that this splitter's source imposes
parity           the evidence for that grid: each unit's share of odd beat-to-beat steps
                 through the night, and one pair's transitions on grid and half a step off
heater_steps     the two heater steps: phase against the board's temperature, and ps/K
long_tau         TDEV to hours three ways, against rev A and two oscillators
stability        ADEV to 100 s against two oscillators' typical figures, and TDEV to hours,
                 rev B night 2 against rev A
night2_series    the night: the six same-polarity pairs' phase, the board's temperature with
                 the heater step, and unit 6's beats
"""
import json, os, time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "night2.json")))
A = json.load(open(os.path.join(HERE, "..", "floor_compare", "floor_compare.json")))
N3B = "overnight_20261009T1714Z"
Q = 12.342                 # ps of input phase per helper cycle
G = 2 * Q                  # the grid this source imposes

# the reference palette's categorical slots in order (dataviz skill, palette.md; validated)
C = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"]
INK, MUTED, GRID, SHADE = "#1f1f1e", "#6b6a64", "#e4e3de", "#efeee9"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
                     "axes.spines.right": False})
SAME = ["2-1", "11-10", "10-1", "11-1", "10-2", "11-2"]


def style(ax):
    ax.grid(True, which="major", color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def delta(m):
    """Distance of a mean offset from the nearest multiple of the 2-count grid, ps."""
    f = np.mod(m, G)
    return np.minimum(f, G - f)


# ---- 1. per-edge noise against the offset's place on the grid ---------------------------
fig, ax = plt.subplots(figsize=(7.5, 5.0), dpi=150)
d = np.linspace(0, Q, 200)
ax.plot(d, np.sqrt(d * (G - d)), color=MUTED, lw=1.5, ls="--")
ax.annotate("2-count quantization alone,\nno other noise", (9.2, np.sqrt(9.2 * (G - 9.2))),
            xytext=(-6, 10), textcoords="offset points", ha="right", fontsize=8, color=MUTED)
for y, txt, va, dy in ((G / np.sqrt(6), "2-count grid, averaged over all offsets: %.1f ps" % (G / np.sqrt(6)), "top", -0.15),
                       (Q / np.sqrt(6), "1-count grid (a clean source), averaged: %.1f ps" % (Q / np.sqrt(6)), "bottom", 0.15)):
    ax.axhline(y, color=MUTED, lw=0.8, ls=":")
    ax.text(Q + 0.2, y + dy, txt, fontsize=7.5, color=MUTED, va=va, ha="right")
co, apart = [], []
for nightname, recs in (("night 1", R["night1"]), ("night 2", R["records"])):
    for r in recs:
        for k, p in r["pairs"].items():
            if k not in SAME:
                continue
            pt = (delta(p["mean_ps"]), p["rms_ps"])
            (co if abs(p["mean_ps"]) < Q else apart).append(pt)
co, apart = np.array(co), np.array(apart)
ax.scatter(apart[:, 0], apart[:, 1], s=14, color=C[1], alpha=0.55, lw=0,
           label="inputs 2-22 counts apart (every other pair, both nights)")
ax.scatter(co[:, 0], co[:, 1], s=14, color=C[0], alpha=0.8, lw=0,
           label="inputs within one count (10 - 1, night 2; heater on and off)")
ra = A["ddmtd_short"]["2-1"]
ax.scatter([1.41], [ra["rms_ps_per_transition"]], s=70, marker="*", color=INK, zorder=5,
           label="rev A's best pair (2 - 1, OCXO bench, offset -1.4 ps)")
ax.set_xlim(0, Q + 0.3); ax.set_ylim(0, 14)
ax.set_xlabel("pair's offset from the nearest multiple of 2 counts (24.68 ps), ps")
ax.set_ylabel("rms per transition, ps")
ax.set_title("Rev B's per-edge noise is set by where each pair sits on a 24.7 ps grid\n"
             "The splitter's source locks every transition to alternate input cycles: "
             "each point is one recording", fontsize=9.5, color=INK, loc="left")
ax.legend(frameon=False, fontsize=8, loc="lower right")
style(ax)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "noise_vs_offset.png"))

# ---- 2. stability ---------------------------------------------------------------------------
fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.5, 5.0), dpi=150)
LC = R["long_curves"]
t = np.array(LC["2-1"]["adev_curve"][0])
ad = np.array([LC[k]["adev_curve"][1] for k in SAME])
a1.fill_between(t, ad.min(0), ad.max(0), color=C[0], alpha=0.25, lw=0)
a1.plot(t, np.median(ad, 0), color=C[0], lw=2, label="rev B night 2: six splitter pairs (range, median)")
for pair, ls, lab in (("2-1", "-", "rev A 2 - 1 (co-phased)"), ("11-10", "--", "rev A 11 - 10 (same buffer)"),
                      ("10-1", ":", "rev A 10 - 1 (across buffers)")):
    c = A["ddmtd_short"][pair]["adev"]
    a1.plot(c[0], c[1], color=C[1], lw=1.6, ls=ls, label=lab)
tt = np.logspace(0, 2, 20)
a1.plot(tt, 1.4e-11 / np.sqrt(tt), color=MUTED, lw=1.2, ls="-.")
a1.text(20, 4.2e-12, "FE-5680A\n1.4e-11/sqrt(tau)\n(datasheet)", fontsize=7.5, color=MUTED)
tt = np.logspace(-1, 2, 20)
a1.plot(tt, np.full_like(tt, 1e-12), color=MUTED, lw=1.2, ls="-.")
a1.text(0.12, 1.15e-12, "HP 10811B, ~1e-12 (typical)", fontsize=7.5, color=MUTED)
a1.set_xscale("log"); a1.set_yscale("log")
a1.set_xlabel("averaging time tau (s)"); a1.set_ylabel("ADEV (10 ms bins)")
a1.set_title("ADEV: the board's floor against two oscillators\n"
             "rev B: seven 300 s recordings, heater off", fontsize=9.5, color=INK, loc="left")
a1.legend(frameon=False, fontsize=7.5, loc="lower left")
style(a1)

td = np.array([LC[k]["tdev_curve"][1] for k in SAME]) * 1e12
tq = np.array(LC["2-1"]["tdev_curve"][0])
a2.fill_between(tq, td.min(0), td.max(0), color=C[0], alpha=0.25, lw=0)
a2.plot(tq, np.median(td, 0), color=C[0], lw=2, label="rev B, 6 pairs: 300 s recordings")
lt = R["long_tau"]
tl = np.array(lt["2-1"]["tdev"][0])
dl = np.array([np.interp(tl, lt[k]["tdev"][0], lt[k]["tdev"][1]) for k in SAME]) * 1e12
a2.fill_between(tl, dl.min(0), dl.max(0), color=C[0], alpha=0.25, lw=0)
a2.plot(tl, np.median(dl, 0), color=C[0], lw=2, ls="--",
        label="rev B, 6 pairs: 5 min means, %.0f h" % lt["2-1"]["hours"])
for pair, ls, lab in (("2-1", "-", "rev A 2 - 1 (co-phased)"),
                      ("10-1", ":", "rev A 10 - 1 (across buffers)")):
    s = A["ddmtd_short"][pair]["tdev"]; l = A["ddmtd_logs"][N3B][pair]["tdev"]
    a2.plot(s[0], np.array(s[1]) * 1e12, color=C[1], lw=1.6, ls=ls, label=lab)
    a2.plot(l[0], np.array(l[1]) * 1e12, color=C[1], lw=1.6, ls=ls)
a2.set_xscale("log"); a2.set_yscale("log")
a2.set_xlabel("averaging time tau (s)"); a2.set_ylabel("TDEV (ps)")
a2.set_title("TDEV: one source into two channels, out to hours\n"
              "rev A: its 300 s recording, then its N3b night", fontsize=9.5, color=INK, loc="left")
a2.legend(frameon=False, fontsize=7.5, loc="lower left")
style(a2)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "stability.png"))

# ---- 3. the night ------------------------------------------------------------------------
PST = -8 * 3600
recs = R["records"]
hr = lambda t: (np.asarray(t, float) + PST) / 3600.0 % 24 + 24 * ((np.asarray(t, float) + PST) // 86400
                                                                  - (R["start"] + PST) // 86400)
fig, (b1, b2, b3) = plt.subplots(3, 1, figsize=(9.5, 7.6), dpi=150, sharex=True,
                                 gridspec_kw=dict(height_ratios=(2.4, 1, 0.9)))
for ax in (b1, b2, b3):
    for a, b in R["heater_spans"]:
        ax.axvspan(hr(a), hr(b if b else recs[-1]["t"]), color=SHADE, lw=0)
for k, c in zip(SAME, C):
    pts = [(r["t"], r["pairs"][k]["mean_ps"]) for r in recs if k in r["pairs"]]
    tt = np.array([p[0] for p in pts]); m = np.array([p[1] for p in pts])
    b1.plot(hr(tt), m - m[0], color=c, lw=1.5, label=k)
a0 = R["heater_spans"][0][0]
b3.text(hr(a0) + 0.08, 50, "heater on, 5.7 W", fontsize=8, color=MUTED, va="center")
b1.set_ylabel("pair phase change (ps)")
b1.legend(frameon=False, fontsize=8, ncol=6, loc="upper left")
b1.set_title("Rev B, night 2 (18.4 h, two heater steps): the six same-polarity splitter pairs, the board's temperature, "
             "and unit 6", fontsize=9.5, color=INK, loc="left")
T = np.array(R["temps"]["t"])
b2.plot(hr(T), R["temps"]["mean"], color=INK, lw=1.5)
b2.set_ylabel("board mean (C)")
r6 = [(r["t"], 100.0 * r["counts"].get("6", 0) / np.median([v for u, v in r["counts"].items() if u != "4"]))
      for r in recs if "6" in r["counts"]]
b3.plot(hr([p[0] for p in r6]), [p[1] for p in r6], color=C[0], lw=0, marker="o", ms=3.5)
b3.set_ylabel("unit 6 beats\nreceived (%)"); b3.set_ylim(-8, 108)
b3.set_xlabel("PST, 2026-11-24/25 (hours; 24 = midnight)")
for ax in (b1, b2, b3):
    style(ax)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "night2_series.png"))

# ---- 4. parity: the evidence for the 2-count grid ------------------------------------------
import sys
sys.path.insert(0, HERE)
import night2 as N2                       # noqa: E402  (xcheck through revb_night)
UN = {"1": "1", "2": "2", "10": "10", "11": "11", "4": "4 (33120A)", "9": "9 (33120A)",
      "13": "13 (HO, the TCXO)", "6": "6 (port 8)"}
fig, (p1, p2) = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=150, gridspec_kw=dict(width_ratios=(1.25, 1)))
for (u, lab), c in zip([("1", "1, 2, 10, 11 (splitter)"), ("4", UN["4"]), ("9", UN["9"]),
                        ("13", UN["13"]), ("6", UN["6"])], C):
    pts = [(r["t"], r["odd"][u]) for r in recs if r["odd"].get(u) is not None]
    p1.plot(hr([q[0] for q in pts]), [q[1] for q in pts], lw=0, marker="o", ms=2.5, color=c, label=lab)
for a, b in R["heater_spans"]:
    p1.axvspan(hr(a), hr(b if b else recs[-1]["t"]), color=SHADE, lw=0, zorder=0)
p1.set_ylim(0, 1.05); p1.set_ylabel("share of beat-to-beat steps that are odd")
p1.set_xlabel("PST, 2026-11-24/25 (hours; 24 = midnight)")
p1.set_title("Every splitter unit steps an odd number of helper cycles per beat, all night\n"
             "(a clean source gives 0.3-0.7, set by the beat period)", fontsize=9.5, color=INK, loc="left")
p1.legend(frameon=False, fontsize=7.5, loc="lower left", ncol=2); style(p1)


def hist_of(r, label, c):
    fn = os.path.join(N2.NIGHT, r["file"]) if "file" in r else None
    z = np.load(fn)
    h = float(z["helper_hz"][0])
    U = {u: N2.X.unit(z, "unit%d" % u, h, force=True) for u in (1, 10)}
    x, _ = N2.X.pair_series(U[10], U[1])
    n = np.arange(len(x))
    x = x - np.polyval(np.polyfit(n, x, 1), n) + np.mean(x)
    p2.hist(x, bins=np.arange(-60, 60, 1.0), color=c, alpha=0.75, label=label)


with open(os.path.join(HERE, "night2.json")) as f:
    pass
files = sorted(os.listdir(N2.NIGHT))
cand = []
for r in recs:
    if "10-1" in r["pairs"] and not r["long"]:
        cand.append((delta(r["pairs"]["10-1"]["mean_ps"]), r))
lo = min(cand, key=lambda q: q[0])[1]; hi = max(cand, key=lambda q: q[0])[1]
for r, lab, c in ((lo, "on a grid point: %.1f ps rms", C[0]), (hi, "half a step off: %.1f ps rms", C[1])):
    stamp = time.strftime("%Y%m%dT%H%M", time.gmtime(r["t"]))
    r["file"] = [f for f in files if stamp in f and f.startswith("beats_1_2_4_6_9_10_11_13")][0]
    hist_of(r, lab % r["pairs"]["10-1"]["rms_ps"], c)
p2.set_xlabel("unit 10 - unit 1 at each transition, ps (one 20 s recording each)")
p2.set_ylabel("transitions per 1 ps bin")
p2.set_title("So a pair reads in 24.7 ps steps: two inputs within a count\n"
             "of each other, at two offsets", fontsize=9.5, color=INK, loc="left")
p2.set_xlim(-45, 45)
p2.legend(frameon=False, fontsize=8, loc="upper right"); style(p2)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "parity.png"))

# ---- 5. the heater steps ---------------------------------------------------------------------
fig, (h1, h2) = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=150, gridspec_kw=dict(width_ratios=(1, 1.2)))
Tt, Tm = np.array(R["temps"]["t"]), np.array(R["temps"]["mean"])
a0, b1 = R["heater_spans"][0][0] - 2700, R["heater_spans"][-1][1] + 5400
for k, c in (("2-1", C[0]), ("11-1", C[1])):
    pts = [(r["t"], r["pairs"][k]["mean_ps"]) for r in recs if k in r["pairs"] and a0 <= r["t"] <= b1
           and not r["long"]]
    t = np.array([q[0] for q in pts]); m = np.array([q[1] for q in pts])
    h1.plot(np.interp(t, Tt, Tm), m - m[0], color=c, lw=1.0, marker="o", ms=2.5,
            label="%s (%s)" % (k, "same buffer" if k == "2-1" else "across buffers"))
h1.set_xlabel("board mean temperature (C)"); h1.set_ylabel("pair phase change (ps)")
h1.set_title("Both steps, 45 min before to 90 min after:\nthe phase follows the board's temperature, "
             "up and down", fontsize=9.5, color=INK, loc="left")
h1.legend(frameon=False, fontsize=8, loc="lower left"); style(h1)
names = ["step 1 on", "step 1 off", "step 2 on", "step 2 off"]
x = np.arange(len(SAME)); w = 0.2
for i, (nm, c) in enumerate(zip(names, C)):
    v = []
    for k in SAME:
        st = R["steps"][i // 2]["pairs"][k]
        v.append(st["on_ps_per_K"] if i % 2 == 0 else st["off_ps_per_K"])
    h2.bar(x + (i - 1.5) * w, v, w * 0.9, color=c, label=nm)
h2.axhline(-3.55, color=MUTED, lw=1, ls="--")
h2.text(len(SAME) - 0.5, -3.45, "rev A across helper groups (N2): -3.4 to -3.7", fontsize=7.5,
        color=MUTED, ha="right", va="bottom")
h2.axhline(0, color=MUTED, lw=0.8)
h2.set_xticks(x); h2.set_xticklabels(["%s\n%s" % (k, "same" if k in ("2-1", "11-10") else "across")
                                      for k in SAME])
h2.set_ylabel("ps per K of the board's mean")
h2.set_ylim(-4.2, 0.6)
h2.set_title("Each pair's coefficient, each way through each step\n(heater 5.7 W for 2 h, +8.4 to "
             "+8.6 K)", fontsize=9.5, color=INK, loc="left")
h2.legend(frameon=False, fontsize=7.5, ncol=4, loc="lower left"); style(h2)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "heater_steps.png"))

# ---- 6. long tau -------------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(8.5, 5.4), dpi=150)
for name, c, lab in (("long_tau", C[0], "before the heater (%.1f h)"),
                     ("long_tau_after", C[2], "the quiet tail after it (%.1f h)"),
                     ("long_tau_tcorr", C[1], "the whole night less each pair's ps/K (%.1f h)")):
    L = R[name]
    t0 = np.array(L["2-1"]["tdev"][0])
    d = np.array([np.interp(t0, L[k]["tdev"][0], L[k]["tdev"][1]) for k in SAME]) * 1e12
    ax.fill_between(t0, d.min(0), d.max(0), color=c, alpha=0.2, lw=0)
    ax.plot(t0, np.median(d, 0), color=c, lw=2, label="rev B, six pairs: " + lab % L["2-1"]["hours"])
tq = np.array(LC["2-1"]["tdev_curve"][0])
ax.plot(tq, np.median(td, 0), color=C[0], lw=1.2, ls=":", label="rev B, six pairs: 300 s recordings (median)")
for pair, ls, lab in (("2-1", "-", "rev A 2 - 1, N3b night"), ("10-1", "--", "rev A 10 - 1, N3b night")):
    l = A["ddmtd_logs"][N3B][pair]["tdev"]
    ax.plot(l[0], np.array(l[1]) * 1e12, color=C[3], lw=1.4, ls=ls, label=lab)
tt = np.logspace(0, 4.4, 40)
ax.plot(tt, tt * 1e-12 / np.sqrt(3) * 1e12, color=MUTED, lw=1.2, ls="-.")
ax.text(1.5, 1.5 * 1e-12 / np.sqrt(3) * 1e12 * 1.6, "HP 10811B at a 1e-12 floor", fontsize=7.5, color=MUTED)
ax.plot(tt, 1.4e-11 * np.sqrt(tt) / np.sqrt(3) * 1e12, color=MUTED, lw=1.2, ls="-.")
ax.text(1.5, 1.4e-11 * np.sqrt(1.5) / np.sqrt(3) * 1e12 * 1.5, "FE-5680A, 1.4e-11/sqrt(tau)", fontsize=7.5,
        color=MUTED)
ax.set_xscale("log"); ax.set_yscale("log"); ax.set_ylim(0.03, 3000)
ax.set_xlabel("averaging time tau (s)"); ax.set_ylabel("TDEV (ps)")
ax.set_title("Rev B's floor to hours: 0.05-1.3 ps, two to four decades below the oscillators it "
             "will measure\n(one source into two channels; the oscillators' TDEV = tau x ADEV / sqrt 3)",
             fontsize=9.5, color=INK, loc="left")
ax.legend(frameon=False, fontsize=7.5, loc="upper left"); style(ax)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "long_tau.png"))
print("wrote noise_vs_offset, stability, night2_series, parity, heater_steps, long_tau (.png)")
