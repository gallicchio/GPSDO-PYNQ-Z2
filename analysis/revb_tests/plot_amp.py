#!/usr/bin/env python3
"""AM-to-PM on rev B: gateware/board/hpcheck.py amp, units 4 and 9 (2026-11-25), and the bottom
33120A again on unit 7 (2026-11-29).

    python3 plot_amp.py      # -> am2pm.png and a summary

Each point is one 6 s dwell at a level, less the mean of the 0 dB dwells either side of it,
as the unit against the mean of the four splitter units (which nothing moves).  Both passes
are shown.  Rev A's line is round 43's K = 1.085 ns.V (unit 1, terminated), which had the
generator's own delay taken out with the scope; rev B's points still include the 33120A's.
"""
import glob, json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(HERE, "..", "..", "gateware", "board")
C = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]
INK, MUTED, GRID = "#1f1f1e", "#6b6a64", "#e4e3de"
A0 = 1.47 / 2                      # V peak at the SMA, into 50 ohm
fig, ax = plt.subplots(figsize=(8, 5.2), dpi=150)
d = np.linspace(-3.2, 0.5, 100)
ax.plot(d, 1085 / A0 * (10 ** (-d / 20) - 1), color=MUTED, lw=1.4, ls="--")
ax.text(-1.9, 470, "rev A, round 43: K = 1.085 ns.V\n(the generator's share taken out)",
        fontsize=7.5, color=MUTED, ha="left")
summary = []
# unit 7 is the bottom 33120A again, on another channel (its cable moved from 9 on 2026-11-28);
# unit 6 is the top one on another channel (recabled 2026-11-30)
TOP = (4, 6)
for u, c in ((4, C[0]), (6, "#2a78d6"), (9, C[1]), (7, C[2])):
    runs = sorted(glob.glob(os.path.join(BOARD, "hpcheck_amp%d_*" % u)))
    runs = [r for r in runs if os.path.exists(os.path.join(r, "result.json"))]
    r = json.load(open(os.path.join(runs[-1], "result.json")))
    x = np.array([p["dB"] for p in r["points"]]); y = np.array([p["delay_mean"] for p in r["points"]])
    inr = x >= -1.0                # unit 4: the 33120A changes range between -1 and -1.5 dB
    ax.scatter(x[inr], y[inr], s=28, color=c, zorder=3, marker="o" if u in (4, 9) else "^",
               label="unit %d (%s 33120A): %+.0f ps/dB, K = %.2f ns.V" % (
                   u, "top" if u in TOP else "bottom", r["ps_per_dB"],
                   -r["ps_per_dB"] / (np.log(10) / 20) * A0 / 1000))
    if (~inr).any():
        ax.scatter(x[~inr], y[~inr], s=28, facecolor="none", edgecolor=c, zorder=3,
                   label="unit %d past the 33120A's range change (-1.25 dB): its own phase jumps" % u)
    xx = np.linspace(-1, 0.4, 20)
    ax.plot(xx, r["ps_per_dB"] * xx, color=c, lw=1)
    summary.append((u, r["ps_per_dB"], r["residual_ps"], r["zero_wander_ps"],
                    np.mean([np.mean(p["rms_ps"]) for p in r["points"]])))
ax.axhline(0, color=MUTED, lw=0.8)
ax.set_xlabel("amplitude change at the SMA, dB re 1.47 Vpp into 50 ohm")
ax.set_ylabel("the unit's delay change, ps (+ = later)")
ax.set_title("AM-to-PM, rev B, generator included: the slope follows the generator, not the channel.\n"
             "Top 33120A 132-133 ps/dB on units 4 and 6, bottom one 81-87 on units 9 and 7. Rev A's K/A\n"
             "at the same level would give ~170 ps/dB: item 18 gained at most ~2x, not 10x",
             fontsize=9.5, color=INK, loc="left")
ax.legend(frameon=False, fontsize=7.5, loc="upper right")
ax.grid(True, color=GRID, lw=0.8); ax.set_axisbelow(True)
for sp in ("top", "right"):
    ax.spines[sp].set_visible(False)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "am2pm.png"))
for s in summary:
    print("unit %d: %+.1f ps/dB, residual %.1f ps, 0 dB dwells span %.1f ps, rms/edge %.1f ps" % s)
