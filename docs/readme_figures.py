#!/usr/bin/env python3
"""The diagrams the top-level README shows: docs/images/readme_ddmtd.svg, how thirteen 10 MHz inputs become
picoseconds in a counter; and docs/images/readme_sampling.svg, why sampling with a slightly faster clock and
averaging many beat edges measures a fraction of a picosecond (sampling()).

    python3 docs/readme_figures.py            write the SVGs
    python3 docs/readme_figures.py --png DIR  also write PNGs into DIR, to look at

The numbers on it are HANDBOOK.md's: a 10.0012344 MHz helper, 1234.4 Hz beats, time stretched 8101 times,
12.34 ps a count.
"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                  # noqa: E402
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle   # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "images")
PNG_DIR = sys.argv[sys.argv.index("--png") + 1] if "--png" in sys.argv else None
# the data-viz reference palette's first three hues, and its light-surface chrome
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
SURFACE, INK, INK2, AXIS = "#fcfcfb", "#0b0b0b", "#52514e", "#c3c2b7"


def ddmtd():
    W, Hh, U = 140, 70, 0.0845
    fig = plt.figure(figsize=(W * U, Hh * U))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, Hh); ax.axis("off")
    ax.add_patch(Rectangle((0, 0), W, Hh, facecolor=SURFACE, edgecolor="none"))
    FT, FS = 11.0, 9.6

    def box(x, y, w, h, title, sub=None, fill="#ffffff"):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.9", facecolor=fill, edgecolor=AXIS, linewidth=0.9))
        if sub:
            ax.text(x + w / 2, y + h * 0.65, title, ha="center", va="center", fontsize=FT, color=INK, fontweight="bold")
            ax.text(x + w / 2, y + h * 0.28, sub, ha="center", va="center", fontsize=FS, color=INK2)
        elif title:
            ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=FT, color=INK, fontweight="bold")

    def arrow(p0, p1, color, lw=2.0):
        ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle="-|>", mutation_scale=11, color=color, linewidth=lw, shrinkA=0, shrinkB=0, zorder=3))

    def note(x, y, text, ha="center", bold=False):
        ax.text(x, y, text, ha=ha, va="center", fontsize=FS, color=INK if bold else INK2, fontweight="bold" if bold else "normal")

    def jack(x, y, label):
        ax.add_patch(FancyBboxPatch((x - 1.3, y - 1.3), 2.6, 2.6, boxstyle="round,pad=0,rounding_size=1.3", facecolor="#ffffff", edgecolor=INK2, linewidth=1.3))
        ax.text(x - 2.6, y, label, ha="right", va="center", fontsize=FS, color=INK, fontweight="bold")

    H = 8.6
    rows = [(58.5, "10 MHz, unit 1"), (46.5, "10 MHz, unit 2"), (27.5, "10 MHz, unit 13")]
    for y, name in rows:
        jack(22, y, name)
        box(27, y - H / 2, 16, H, "squarer", "to a logic level")
        box(48, y - H / 2, 18, H, "flip-flop", "samples the input")
        arrow((23.3, y), (27, y), ORANGE); arrow((43, y), (48, y), ORANGE); arrow((66, y), (92, y), BLUE)
    note(79, 60.4, "a 1234.4 Hz beat"); note(79, 48.4, "a 1234.4 Hz beat"); note(79, 29.4, "a 1234.4 Hz beat")
    for y in (39.4, 37.0, 34.6):
        ax.add_patch(FancyBboxPatch((56.4, y - 0.45), 0.9, 0.9, boxstyle="round,pad=0,rounding_size=0.45", facecolor=INK2, edgecolor="none"))
    # the helper clock, common to every channel
    box(4, 6, 19, H, "25 MHz TCXO", "on the board")
    box(27, 6, 22, H, "synthesizer", "10.0012344 MHz")
    arrow((23, 6 + H / 2), (27, 6 + H / 2), AQUA, lw=1.6)
    ax.plot([49, 57, 57], [6 + H / 2, 6 + H / 2, 23.2], color=AQUA, lw=1.6, solid_capstyle="round", zorder=3)
    arrow((57, 6 + H / 2), (57, 27.5 - H / 2), AQUA, lw=1.6)
    ax.plot([57, 70, 70], [18, 18, 18], color=AQUA, lw=1.6, solid_capstyle="round", zorder=3)
    arrow((70, 18), (92, 18), AQUA, lw=1.6)
    note(59.0, 8.4, "the helper clock: one for every flip-flop, and for the counter", ha="left")
    # the FPGA
    ax.add_patch(FancyBboxPatch((92, 12), 26, 52, boxstyle="round,pad=0,rounding_size=1.1", facecolor="#f3f2ee", edgecolor=AXIS, linewidth=0.9))
    ax.text(105, 60.2, "FPGA", ha="center", va="center", fontsize=12.5, color=INK, fontweight="bold")
    note(105, 57.4, "Zynq-7020, PYNQ-Z2")
    for k, s in enumerate(("a counter runs", "on the helper clock", "and is read at", "every beat edge")):
        note(105, 48.0 - 2.9 * k, s)
    note(105, 32.0, "one count is", bold=True); note(105, 29.0, "12.34 ps", bold=True); note(105, 26.0, "of input phase", bold=True)
    arrow((118, 38), (124, 38), INK2, lw=1.4)
    ax.text(125.2, 38, "Python:\nevery input\nagainst\nevery other", ha="left", va="center", fontsize=FS, color=INK, fontweight="bold", linespacing=1.4)
    # legend
    x = 2.5
    for c, s, w in ((ORANGE, "10 MHz", 19), (BLUE, "the same phase, 8101 times slower", 51), (AQUA, "helper clock: its own noise is in every channel alike, and cancels", 0)):
        ax.plot([x, x + 4], [67.0, 67.0], color=c, lw=2.4, solid_capstyle="round")
        ax.text(x + 5.2, 67.0, s, ha="left", va="center", fontsize=FS, color=INK2)
        x += w
    plt.rcParams["svg.hashsalt"] = "readme_ddmtd"
    fig.savefig(os.path.join(OUT, "readme_ddmtd.svg"), format="svg", bbox_inches="tight", pad_inches=0.12, facecolor=SURFACE, metadata={"Date": None})
    if PNG_DIR:
        fig.savefig(os.path.join(PNG_DIR, "readme_ddmtd.png"), dpi=110, bbox_inches="tight", pad_inches=0.12, facecolor=SURFACE)
    plt.close(fig)
    print("wrote docs/images/readme_ddmtd.svg")


def sampling():
    """docs/images/readme_sampling.svg: why sampling with a slightly faster clock measures picoseconds.
    Jason, 2026-12-15: "Come up with a simple sampling visualization ... without much text."

    1. The helper samples each input (exaggerated: 9 helper ticks to 8 input cycles, not 8101 to 8100),
       so each input comes out as a slow beat, and a small shift between two inputs comes out as a large
       shift between their beats.
    2. Near a beat edge the input's edge and the helper's are within the noise of each other, so the
       samples flicker: each edge's reading is uncertain by a tick or so (one tick: 12.34 ps).
    3. Each edge gives one reading of the difference, on the 12.34 ps grid; averaging the 1234 edges in
       a second finds a difference between the grid's steps.  The noise is the board's floor: about
       9 ps rms per edge for a pair (analysis/floor_compare_revb), so 0.26 ps in 1 s.
    """
    import numpy as np
    from matplotlib.gridspec import GridSpec
    from math import erf, sqrt
    FT, FS = 12.5, 11.0
    fig = plt.figure(figsize=(11.6, 8.4), facecolor=SURFACE)
    gs = GridSpec(2, 2, figure=fig, height_ratios=[1.0, 1.0], width_ratios=[1.0, 1.15],
                  hspace=0.24, wspace=0.16, left=0.02, right=0.985, top=0.955, bottom=0.085)

    def title(ax, n, s):
        ax.text(0.0, 1.02, n + "   " + s, transform=ax.transAxes, ha="left", va="bottom", fontsize=FT,
                fontweight="bold", color=INK)

    # --- 1: sample ------------------------------------------------------------------------------------
    ax = fig.add_subplot(gs[0, :]); ax.axis("off")
    title(ax, "1", "A slightly faster clock samples each input, and a slow beat comes out")
    Np = 8                                   # input cycles per beat here (8100 on the board)
    Th = Np / (Np + 1.0)                     # helper period, input periods
    dt = 1.0 / (Np + 1.0)                    # input B lags A by one helper step: its beat moves a whole tick
    dt *= 2                                  # two ticks, to be seen
    c0 = 0.30                                # where in A's cycle the first tick lands
    T0, T1 = 0.0, 17.0
    xl = -3.2                                # labels
    sq = lambda tt, lag: (np.mod(tt - lag, 1.0) < 0.5).astype(float)
    rows = {"A": 8.45, "B": 6.75, "bA": 3.25, "bB": 1.7}
    hgt = 0.95
    ticks = np.arange(T0 + c0 * 0 + 0.05, T1, Th)
    for x in ticks:                          # the helper's ticks run through every row: one clock for all
        ax.plot([x, x], [1.45, 9.65], color=AQUA, lw=1.0, alpha=0.55, zorder=1)
    ax.text(xl, 9.95, "helper ticks", ha="left", va="center", fontsize=FS, color=AQUA, fontweight="bold")
    ax.text(T1 + 0.15, 9.95, "one clock for every input", ha="right", va="center", fontsize=FS, color=INK2)
    for key, lag, name in (("A", 0.0, "input A, 10 MHz"), ("B", dt, "input B")):
        y0 = rows[key]
        e = np.sort(np.r_[np.arange(np.floor(T0) + lag, T1, 0.5)])        # its transitions, exactly
        e = e[(e > T0) & (e < T1)]
        tx = np.r_[T0, np.repeat(e, 2), T1]
        v0 = sq(np.r_[T0, e + 1e-9], lag)
        ax.plot(tx, y0 + hgt * np.repeat(v0, 2), color=ORANGE, lw=1.8, zorder=2, solid_joinstyle="miter")
        s = sq(ticks, lag)
        ax.scatter(ticks, y0 + hgt * s, s=30, color=AQUA, edgecolor=SURFACE, linewidth=1.2, zorder=4)
        ax.text(xl, y0 + hgt / 2, name, ha="left", va="center", fontsize=FS, color=INK)
        # beat: each sample held until the next tick
        yb = rows["b" + key]
        bx = np.repeat(ticks, 2)[1:]; by = np.repeat(s, 2)[:-1]
        ax.plot(np.r_[bx, T1], yb + hgt * np.r_[by, by[-1]], color=BLUE, lw=2.4, zorder=2,
                solid_joinstyle="miter")
        ax.text(xl, yb + hgt / 2, "beat " + key, ha="left", va="center", fontsize=FS, color=INK)
    # the shift: tiny between the inputs, large between the beats (shade both)
    for k in range(int(T0), int(T1)):
        ax.fill_between([k, k + dt], rows["B"] - 0.12, rows["A"] + hgt + 0.12, color=ORANGE, alpha=0.18,
                        lw=0, zorder=0)
    sA = sq(ticks, 0.0); sB = sq(ticks, dt)
    eA = [ticks[i] for i in range(1, len(ticks)) if sA[i] != sA[i - 1]]
    eB = [ticks[i] for i in range(1, len(ticks)) if sB[i] != sB[i - 1]]
    for a, b in zip(eA, eB):
        lo, hi = min(a, b), max(a, b)
        ax.fill_between([lo, hi], rows["bB"] - 0.12, rows["bA"] + hgt + 0.12, color=BLUE, alpha=0.13, lw=0,
                        zorder=0)
    k = 2
    ax.annotate("Δt", xy=(k + dt / 2, rows["A"] + hgt + 0.15), xytext=(k + dt / 2, rows["A"] + hgt + 0.62),
                ha="center", va="bottom", fontsize=FS + 1, color=INK, fontweight="bold",
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.0, mutation_scale=9))
    a, b = eA[1], eB[1]
    ym = rows["bA"] + hgt + 0.45
    ax.annotate("", xy=(min(a, b), ym), xytext=(max(a, b), ym),
                arrowprops=dict(arrowstyle="<|-|>", color=INK, lw=1.2, mutation_scale=10), zorder=5)
    ax.text(max(a, b) + 0.25, ym, "the same Δt, ×%d here (×8101 on the board)" % Np, ha="left",
            va="center", fontsize=FS, color=INK, fontweight="bold", zorder=6)
    ax.set_xlim(xl - 0.1, T1 + 0.2); ax.set_ylim(1.3, 10.3)

    # --- 2: the flicker at a beat edge ---------------------------------------------------------------
    ax = fig.add_subplot(gs[1, 0]); ax.axis("off")
    title(ax, "2", "Noise makes every beat edge flicker")
    rng = np.random.default_rng(30)          # a draw in which every edge flickers
    K = np.arange(-9, 10)
    sig = 1.6                                # ticks
    p1 = np.array([0.5 * (1 - erf(k / (sig * sqrt(2)))) for k in K])
    # the chance of reading 1, as the helper's tick slides through the input's edge
    yc = 5.15
    kk = np.linspace(K[0] - 0.5, K[-1] + 0.5, 300)
    ax.plot(kk, yc + 1.25 * np.array([0.5 * (1 - erf(k / (sig * sqrt(2)))) for k in kk]), color=INK2, lw=1.6)
    ax.text(K[0] - 0.6, yc + 1.25, "1", ha="right", va="center", fontsize=FS - 1, color=INK2)
    ax.text(K[0] - 0.6, yc, "0", ha="right", va="center", fontsize=FS - 1, color=INK2)
    ax.text(3.2, yc + 0.75, "chance of reading 1", ha="left", va="center", fontsize=FS, color=INK2)
    est = []
    for r in range(4):
        y = 3.65 - r * 0.95
        bits = (rng.random(len(K)) < p1).astype(int)
        for k, bit in zip(K, bits):
            ax.add_patch(Rectangle((k - 0.42, y - 0.36), 0.84, 0.72, facecolor=BLUE if bit else SURFACE,
                                   edgecolor=BLUE, linewidth=1.0))
        e = K[0] - 0.5 + bits.sum()          # where a clean 1 -> 0 edge with this many 1s would be
        est.append(e)
        ax.plot([e, e], [y - 0.5, y + 0.5], color=ORANGE, lw=2.4, solid_capstyle="butt", zorder=5)
        ax.text(K[-1] + 0.9, y, "edge %d" % (r + 1), ha="left", va="center", fontsize=FS, color=INK2)
    yb = 3.65 - 3 * 0.95 - 0.85
    ax.text(K[0] - 0.55, yb, "one box = one helper tick = 12.34 ps of input phase",
            ha="left", va="center", fontsize=FS, color=INK2)
    ax.plot([K[0] - 0.4, K[0] - 0.4], [yb - 0.82, yb - 0.38], color=ORANGE, lw=2.4, solid_capstyle="butt")
    ax.text(K[0] + 0.1, yb - 0.6, "each edge's reading: a tick or two apart", ha="left", va="center",
            fontsize=FS, color=INK2)
    ax.set_xlim(K[0] - 1.2, K[-1] + 3.4); ax.set_ylim(-1.2, 6.7)

    # --- 3: average ----------------------------------------------------------------------------------
    ax = fig.add_subplot(gs[1, 1])
    title(ax, "3", "Average many edges")
    STEP, SIG, TRUE, NMAX = 12.34, 9.0, 5.0, 12340
    rng = np.random.default_rng(3)
    read = STEP * np.round((TRUE + SIG * rng.standard_normal(NMAX)) / STEP)
    n = np.arange(1, NMAX + 1)
    mean = np.cumsum(read) / n
    for k in range(-3, 5):
        ax.axhline(k * STEP, color=AXIS, lw=0.9, zorder=0)
    ax.scatter(n, read + 0.0, s=5, color=INK2, alpha=0.25, lw=0, rasterized=True, zorder=1,
               label="one edge's reading: always a whole step")
    j = np.unique(np.round(np.logspace(0, np.log10(NMAX), 800)).astype(int)) - 1   # log-spaced: same curves, small SVG
    ax.fill_between(n[j], TRUE - SIG / np.sqrt(n[j]), TRUE + SIG / np.sqrt(n[j]), color=BLUE, alpha=0.15, lw=0,
                    zorder=2)
    ax.plot(n[j], mean[j], color=BLUE, lw=2.2, zorder=3, label="the average of all edges so far")
    ax.axhline(TRUE, color=ORANGE, lw=1.4, ls=(0, (4, 3)), zorder=2, label="the true difference, %.1f ps" % TRUE)
    ax.set_xscale("log"); ax.set_xlim(0.8, NMAX * 1.25); ax.set_ylim(-32, 46)
    ax.set_xticks([1, 10, 100, 1234, 12340])
    ax.set_xticklabels(["1", "10", "100", "1234\n(1 s)", "12340\n(10 s)"])
    ax.set_yticks([k * STEP for k in range(-2, 4)])
    ax.set_yticklabels(["%.2f" % (k * STEP) if k else "0" for k in range(-2, 4)])
    ax.set_xlabel("edges averaged", fontsize=FS, color=INK)
    ax.set_ylabel("phase difference, A - B (ps)", fontsize=FS, color=INK)
    ax.tick_params(colors=INK2, labelsize=FS - 1)
    for s in ax.spines.values():
        s.set_color(AXIS)
    ax.set_facecolor(SURFACE)
    ax.text(1.25, -26.0, "1 edge: ±%.0f ps" % SIG, ha="left", va="center", fontsize=FS, color=INK, fontweight="bold")
    ax.annotate("1 s: ±%.2f ps" % (SIG / np.sqrt(1234)), xy=(1234, TRUE - 0.5), xytext=(260, -18.0),
                ha="center", va="center", fontsize=FS, color=INK, fontweight="bold",
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.0, mutation_scale=9))
    ax.legend(loc="upper right", fontsize=FS - 1, frameon=True, facecolor=SURFACE, edgecolor="none",
              framealpha=0.9, markerscale=2.5)
    plt.rcParams["svg.hashsalt"] = "readme_sampling"
    fig.savefig(os.path.join(OUT, "readme_sampling.svg"), format="svg", dpi=160, facecolor=SURFACE,
                metadata={"Date": None})
    if PNG_DIR:
        fig.savefig(os.path.join(PNG_DIR, "readme_sampling.png"), dpi=110, facecolor=SURFACE)
    plt.close(fig)
    print("wrote docs/images/readme_sampling.svg", "edge readings (ticks):", est)


if __name__ == "__main__":
    ddmtd()
    sampling()
