#!/usr/bin/env python3
"""roof.py's roof.json as the roof run's summary figures (the basement's plot_baseline.py,
adapted: the TF (unit 11) is the reference, and the stability figures start at START, after
every unit locked).

    python3 plot_roof.py     # -> fig0_lock_in.png  fig1_freq_wander.png  fig2_adev.png
                             #    fig3_tdev.png  fig4_psd.png  fig5_time_error.png

fig0  the lock-in: each unit's |frequency offset| from the TF, one point per 60 s chunk,
      from power-on (22:35:50Z) to START, log scale.
fig1  each unit's fractional frequency against the TF (unit 11), one point per 60 s chunk,
      from START, in its own panel and scale, about its median (in the title).  The TF's
      panel shows the ZYT-Samsung (12) and the TM-4 (8) against it.  Yellow: someone at the board.
      Bottom: the thermometers, the outside air (KPOC, Brackett) and the sun on a flat surface
      (Open-Meteo shortwave).
fig2  overlapping ADEV of each unit alone (three-cornered hat with the quietest pair of
      references at each tau), by group.  Below 1 s: 10 ms bins, 60 s chunks averaged; from
      1 s: the session from START joined into one record, 100 ms means.  Grey: the board's
      floor, one channel.  The locked units share GPS: at long tau the hat can underestimate.
fig3  TDEV, the same.
fig4  S_y(f) of each unit alone, the same data (the long record below 0.1 Hz).
fig5  the time error from START, each unit against the TF, 10 s means.  Locked units: only
      the starting phase removed (a locked unit should not wander off).  The free-running HP
      and Rb: mean frequency and linear drift removed as well.
"""
import datetime as dt
import json
import os
import sys
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import matplotlib.transforms as mtransforms
from matplotlib.patches import Patch
import numpy as np

import devplot

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import roof                                             # noqa: E402  (roof.load undoes roof.trim)
# ROOF_JSON=roof_b.json plots a later stretch (roof.py's OUT); its figures get that name's tag
JSON = os.environ.get("ROOF_JSON", "roof.json")
TAG = JSON[len("roof"):-len(".json")]                # "" or "_b"
R = roof.load(os.path.join(HERE, JSON))               # undoes roof.trim()
FLOOR = json.load(open(os.path.join(HERE, "..", "revb_longrun", "cont_20261126T063133Z.json")))
NAMES = {int(k): v for k, v in R["names"].items()}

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
SUNC = "#eda100"
PST = dt.timezone(dt.timedelta(hours=-8), "PST")
when = lambda t: [dt.datetime.fromtimestamp(float(x), PST) for x in np.atleast_1d(t)]
PROBES = {"1C28": "ambient (table)", "3A28": "ZYT-Samsung top", "0E28": "Vectron cans (2, 4)",
          "3928": "LBE-1421s (3, 5)", "6B28": "Rb case (13)"}
MAIN = next(s for s in R["sessions"] if s["name"] == R["main_session"])
START = R["start"]
POWER_ON = dt.datetime(2026, 12, 10, 22, 35, 50, tzinfo=dt.timezone.utc).timestamp()
REF = 11
FREE = (10, 13)                                     # free-running: the HP and the Rb


def span_text(t0, t1):
    a, b = when(t0)[0], when(t1)[0]
    if a.date() == b.date():
        return "%s to %s PST" % (a.strftime("%b %-d %H:%M"), b.strftime("%H:%M"))
    return "%s to %s PST" % (a.strftime("%b %-d %H:%M"), b.strftime("%b %-d %H:%M"))


def time_axis(ax, t0, t1):
    """PST time ticks: every 2 h up to 12 h, else every 6 h (12 h past two days, midnight only past four),
    midnight as the date."""
    h = (t1 - t0) / 3600
    loc = mdates.HourLocator(byhour=range(0, 24, 2 if h <= 12 else 6 if h <= 48 else 12 if h <= 96 else 24), tz=PST)
    fmt = mdates.ConciseDateFormatter(loc, tz=PST, formats=["%Y", "%b", "%b %-d", "%H:%M", "%H:%M", "%S.%f"],
                                      offset_formats=["", "", "", "", "", ""])
    ax.xaxis.set_major_locator(loc)
    ax.xaxis.set_major_formatter(fmt)


SPAN = span_text(R["sessions"][0]["first"], R["sessions"][-1]["last"])
END = R.get("end")                                  # the stability analysis stops here
MSPAN = span_text(max(MAIN["first"], START), min(MAIN["last"], END or MAIN["last"]))


def label(u):
    return "%d  %s" % (u, NAMES[u])


# the figures the paper will want also go to ../paper_figs/ as PDFs: stretch e's, the longest
PAPER_FIGS = {"fig1_freq_wander_e", "fig2_adev_all_e", "fig3_tdev_all_e", "fig4_psd_all_e", "fig5_time_error_e",
              "fig12_hat_adev_e", "fig15_mdev_all_e", "fig17_coherence_e", "fig18_free_vs_locked_e",
              "fig0_lock_in", "fig_headline_adev", "fig20_temps", "fig21_holdover"}


def save(fig, stem, tag=None):
    """The figure as <stem><tag>.png, and as a PDF for the paper if it is on the list."""
    name = stem + (TAG if tag is None else tag)
    devplot.save(fig, os.path.join(HERE, name + ".png"), name if name in PAPER_FIGS else None)


def grid(ax):
    ax.grid(True, which="major", color=GRID, lw=0.7)
    ax.set_axisbelow(True)


def arr(v):
    return np.array([np.nan if q is None else q for q in v], dtype=float)


SQ3 = np.sqrt(3.0)
BASE = {"mdev": "tdev"}             # a plotted statistic -> the one roof.py stores (MDEV = sqrt(3) TDEV / tau)
WHAT = {"adev": "Overlapping ADEV", "tdev": "TDEV", "mdev": "Modified ADEV", "hdev": "Overlapping Hadamard deviation"}
YLAB = {"adev": "overlapping ADEV", "tdev": "TDEV (ps)", "mdev": "modified ADEV (MDEV)",
        "hdev": "overlapping Hadamard deviation (HDEV)"}
YLIM = {"adev": (1e-14, 1e-7), "tdev": (1e-1, 1e6), "mdev": (1e-15, 1e-7), "hdev": (1e-13, 5e-9)}


def kscale(kind, t):
    """From the stored statistic to the plotted one: TDEV in ps, MDEV = sqrt(3) TDEV / tau."""
    t = np.asarray(t, float)
    return {"tdev": np.full(len(t), 1e12), "mdev": SQ3 / t}.get(kind, np.ones(len(t)))


def stat(part, kind, u):
    """(taus, unit u's hat value of the plotted statistic), nan where absent (HDEV: long part only)."""
    H = R["hat"][part]
    t = np.array(H["taus"], float)
    v = arr(H.get(BASE.get(kind, kind), {}).get(str(u), [None] * len(t)))
    v = np.r_[v, np.full(max(0, len(t) - len(v)), np.nan)][:len(t)]
    return t, v * kscale(kind, t)


def pair_y(u, r):
    """(t, y) of unit u minus unit r, from whichever way round the pair was recorded."""
    k, s = ("%d-%d" % (u, r), 1.0) if "%d-%d" % (u, r) in R["y"] else ("%d-%d" % (r, u), -1.0)
    d = R["y"].get(k)
    if not d or not d["t"]:
        return None
    return np.array(d["t"]), s * np.array(d["y"])


# Times someone was at the board (UTC, from notes.txt): the cover opened, unit 9's cable
# jiggled, the boxes over the antennas, unit 9's cable tightened.
_u = lambda h, m: dt.datetime(2026, 12, 10 + (h < 12), h, m, tzinfo=dt.timezone.utc).timestamp()
VISITS = [(_u(23, 12), _u(23, 22)), (_u(23, 27), _u(23, 36)), (_u(0, 0), _u(0, 8))]
VISITC = "#e4dcf2"                       # lilac, so that it is not taken for the sun


def visits_in(t0, t1):
    return any(b > t0 and a < t1 for a, b in VISITS)


# Settings changes (SETTINGS_TESTS.md): a dashed line at each; no stability figure crosses one.
CHANGES = [(dt.datetime(2026, 12, 11, 6, 52, 57, tzinfo=dt.timezone.utc).timestamp(),
            "TM-4 to Auto Survey"),
           (dt.datetime(2026, 12, 11, 7, 15, 38, tzinfo=dt.timezone.utc).timestamp(), "extra NMEA (1, 7)"),
           (dt.datetime(2026, 12, 11, 7, 34, 1, tzinfo=dt.timezone.utc).timestamp(), "UBX on 7"),
           (dt.datetime(2026, 12, 11, 9, 39, 39, tzinfo=dt.timezone.utc).timestamp(), "TM-4 Static (survey done)"),
           (dt.datetime(2026, 12, 11, 10, 14, 35, tzinfo=dt.timezone.utc).timestamp(), "TM4313 messages put back")]


def shade_visits(ax):
    for a, b in VISITS:
        ax.axvspan(when(a)[0], when(b)[0], color=VISITC, lw=0, zorder=0)
    for t, what in CHANGES:
        x = when(t)[0]
        ax.axvline(x, color=MUTED, lw=0.8, ls="--", zorder=1)


def shade_gaps(ax):
    shade_visits(ax)
    ss = sorted(R["sessions"], key=lambda s: s["first"])
    for a, b in zip(ss[:-1], ss[1:]):
        if b["first"] - a["last"] > 90:
            ax.axvspan(when(a["last"])[0], when(b["first"])[0], color=SHADE, lw=0, zorder=0)



def weather():
    """From the run's weather/: KPOC's (Brackett) air temperature, each report at its own time
    (obs_KPOC.json's history and live.jsonl, merged), and Open-Meteo's 15-min model air
    temperature and shortwave sun, at their own times.  Each as (t, value) arrays."""
    import calendar
    W = os.path.join(R["run"], "weather")
    ts = lambda v: calendar.timegm(time.strptime(v[:16], "%Y-%m-%dT%H:%M"))
    obs, mT, mS = {}, {}, {}
    fn = os.path.join(W, "obs_KPOC.json")
    if os.path.exists(fn):
        for k, p in json.load(open(fn)).items():
            if p.get("temperature") is not None:
                obs[ts(k)] = p["temperature"]
    fn = os.path.join(W, "live.jsonl")
    for line in open(fn) if os.path.exists(fn) else []:
        try:
            d = json.loads(line)
        except ValueError:
            continue
        p, m = d.get("KPOC") or {}, d.get("model") or {}
        if p.get("timestamp") and p.get("temperature") is not None:
            obs[ts(p["timestamp"])] = p["temperature"]
        if m.get("time"):
            # Open-Meteo's 15-min values are means over the interval ending at "time"
            t = ts(m["time"]) - m.get("interval", 900) / 2
            if m.get("temperature_2m") is not None:
                mT[t] = m["temperature_2m"]
            if m.get("shortwave_radiation") is not None:
                mS[t] = m["shortwave_radiation"]
    arr2 = lambda d: (np.array(sorted(d)), np.array([d[k] for k in sorted(d)], dtype=float))
    return arr2(obs), arr2(mT), arr2(mS)


# ---------------------------------------------------------------------------
def bad_chunk_times():
    """Chunks where something upset the whole recording (all pairs jump together): the Rb
    against the TF, more than 0.05 ppb off its running median.  Their times; every unit's
    point there is left out of fig1."""
    t, y = pair_y(13, REF)
    from scipy.ndimage import median_filter
    r = y - median_filter(y, 9, mode="nearest")
    return t[np.abs(r) > 0.05e-9]


def fig_wander():
    bad = bad_chunk_times()
    # the minute means run to the last chunk; keep only the stretch's (as roof.py picks its chunks),
    # or a later change leaks into the median, p-p and scale: the drone's FLL step did, Dec 14
    keep = lambda t: np.array([t0 - 30 >= START and (END is None or t0 + 30 <= END)
                               and not np.any(np.abs(bad - t0) < 30) for t0 in t], dtype=bool)
    fig = plt.figure(figsize=(17, 11.5), dpi=130)
    gs = fig.add_gridspec(4, 5, height_ratios=[1, 1, 1, 1.05], hspace=0.6, wspace=0.24, top=0.9, bottom=0.075)
    axs = []
    for row, (gname, us) in enumerate(GROUPS):
        for col, u in enumerate(us):
            ax = fig.add_subplot(gs[row, col], sharex=axs[0] if axs else None)
            axs.append(ax)
            shade_gaps(ax)
            if u == REF:
                for r in (12, 8):
                    t, y = pair_y(r, REF)
                    k = keep(t)
                    ax.plot(when(t[k]), -(y[k] - np.median(y[k])) * 1e9, ".", ms=1.6, color=COLOR[r],
                            rasterized=True)
                ax.set_title("11  %s\nvs the ZYT-Samsung (green), TM-4 (blue)" % NAMES[11], fontsize=8)
            else:
                t, y = pair_y(u, REF)
                k = keep(t)
                t, y = t[k], y[k]
                r = devplot.freq_panel(ax, when(t), y * 1e9, COLOR[u])
                ax.set_title(devplot.freq_title(label(u) + ("  (free-running)" if u in FREE else ""), r),
                             fontsize=8)
            grid(ax)
            ax.tick_params(labelsize=7)
            if col == 0:
                ax.set_ylabel("%s\ny - median (ppb)" % gname, fontsize=7.5)
            time_axis(ax, max(MAIN["first"], START), min(MAIN["last"], END or MAIN["last"]))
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
    (ot, oT), (mt, mT), (st, sS) = weather()
    t_lo = min(min(np.array(T.get("board", [[np.inf]]))[:, 0]), START)
    ko, km, ks = ot >= t_lo - 900, mt >= t_lo - 900, st >= t_lo - 900
    if ko.any():
        axT.plot(when(ot[ko]), oT[ko], "o--", ms=3, color=INK, lw=0.8, label="outside air, KPOC (hourly)")
    if km.any():
        axT.plot(when(mt[km]), mT[km], color=INK, lw=0.8, ls=":", label="outside air, Open-Meteo")
    if ks.any():
        axS = axT.twinx()
        axS.fill_between(when(st[ks]), 0, sS[ks], color=SUNC, alpha=0.2, lw=0)
        axS.set_ylim(0, 1000)
        axS.set_ylabel("sun (W/m\u00b2)", fontsize=7, color=MUTED, labelpad=2)
        axS.spines["right"].set_visible(True)
        axS.tick_params(labelsize=7)
    axT.set_ylabel("deg C")
    hh, ll = axT.get_legend_handles_labels()
    # the legend in the traces' own order, top to bottom (Jason, 2026-12-14): each line's mean
    k = sorted(range(len(hh)), key=lambda i: -np.nanmean(np.asarray(hh[i].get_ydata(), dtype=float)))
    hh, ll = [hh[i] for i in k], [ll[i] for i in k]
    if ks.any():
        hh.append(Patch(color=SUNC, alpha=0.2)); ll.append("sun on a flat surface\n(right scale)")
    hh.append(Patch(color=SHADE)); ll.append("not recorded")
    if visits_in(max(MAIN["first"], START), min(MAIN["last"], END or MAIN["last"])):
        hh.append(Patch(color=VISITC)); ll.append("someone at the board")
    axT.legend(hh, ll, loc="center left", bbox_to_anchor=(1.065, 0.5), fontsize=7)
    axT.set_title("Thermometers")
    time_axis(axT, max(MAIN["first"], START), min(MAIN["last"], END or MAIN["last"]))
    axT.set_xlabel("PST, from %s" % when(max(MAIN["first"], START))[0].strftime("%Y-%m-%d"))
    grid(axT)
    fig.suptitle("Each unit's frequency against the TF-GNSSDO-10 (11), one point a minute, each panel on its "
                 "own scale, on the roof: %s" % MSPAN, x=0.125, y=0.965, ha="left", fontsize=11, color=INK)
    # count only the stretch's own: bad_chunk_times() covers the whole run (it said 48 for stretch e, Dec 16)
    nbad = int(sum(1 for t0 in bad if t0 - 30 >= START and (END is None or t0 + 30 <= END)))
    fig.text(0.125, 0.018, "Each panel is about its median; triangles at an edge: minutes off its scale.  Left out: "
             "%d minutes in which the whole recording jumped.  1 ppb = 1e-9." % nbad,
             fontsize=7.5, color=MUTED, ha="left", va="bottom")
    # every stretch shows its own span only (stretch a's ran on to its JSON's last chunk, Dec 12, under
    # a title that said 15:40 to 22:52 PST, and crowded its tick labels)
    lo, hi = when(START - 600)[0], when((END or MAIN["last"]) + 600)[0]
    for a in fig.axes:
        a.set_xlim(lo, hi)
    save(fig, "fig1_freq_wander")
    plt.close(fig)


# ---------------------------------------------------------------------------
def floor_curve(kind):
    if kind == "hdev":                # the floor run has no HDEV
        return np.array([]), np.array([])
    b = BASE.get(kind, kind)
    P = FLOOR["pairs"]
    ks = [k for k in ("2-1", "11-10", "10-1", "11-1", "10-2", "11-2") if k in P]
    t = np.array(P[ks[0]]["bins10ms"][b][0])
    d = np.median([np.interp(t, P[k]["bins10ms"][b][0], P[k]["bins10ms"][b][1]) for k in ks], axis=0)
    k = t <= 300                      # the floor run's longest taus rest on too few samples
    t, d = t[k], d[k] / np.sqrt(2)
    if kind == "mdev":                # its TDEV is in ps
        d = d * 1e-12 * SQ3 / t
    return t, d


JOIN_OK = 20e3          # ps: a chunk join this far off the line might hide a 100 ns cycle (as roof.py)


def long_ok(u):
    """Is unit u's phase followed across the main session's chunk joins (against the TF)?"""
    k = "%d-%d" % (u, REF) if u != REF else "12-%d" % REF
    return R["long"].get(k, {}).get("worst_join_ps", 1e9) < JOIN_OK


def dev_curve(u, kind):
    ts, vs = stat("short", kind, u)
    tl, vl = stat("long", kind, u)
    (t1, v1), _, (t2, v2) = devplot.split(ts, vs, tl, vl, long_ok(u))
    return np.r_[t1, np.nan, t2], np.r_[v1, np.nan, v2]


def faint_curve(u, kind):
    """The 10 ms-bin estimate from 1 to 10 s (devplot): drawn thin and faint."""
    ts, vs = stat("short", kind, u)
    if not long_ok(u):                   # only to 1 s: nothing on the right to carry it to
        return np.array([]), np.array([])
    return devplot.split(ts, vs, [], [], False)[1]


def full_series(u, kind):
    """Unit u's curve with the hat's gaps filled from hat2 ("own": the two quietest references at
    each tau, the HP among the candidates): (t, y, what), what = 0 the hat's value, 1 hat2's
    value, 2 hat2's upper bound; nan where neither has anything, and between the parts."""
    T, Y, W = [], [], []
    for part in ("short", "long"):
        ts, old = stat(part, kind, u)
        if "hat2" in R:
            t2, est, lo, hi, ub = hat2_series(u, kind, "own", part)
        else:
            est = ub = np.full(len(ts), np.nan)
        for j, t in enumerate(ts):
            keep = t <= 1.0 if part == "short" else (t >= 1.0 and long_ok(u))
            if not keep:
                continue
            if np.isfinite(old[j]):
                y, w = old[j], 0
            elif j < len(est) and np.isfinite(est[j]):
                y, w = est[j], 1
            elif j < len(ub) and np.isfinite(ub[j]):
                y, w = ub[j], 2
            else:
                y, w = np.nan, -1
            T.append(t); Y.append(y); W.append(w)
        T.append(np.nan); Y.append(np.nan); W.append(-1)
    return np.array(T), np.array(Y), np.array(W)


def draw_gap_marks(ax, u, kind, ms=5.5):
    """hat2's values (open circles) and upper bounds (open triangles) in the hat's gaps, joined to
    each other and to the hat's curve by a thin dotted line.  Returns the filled series."""
    t, y, w = full_series(u, kind)
    for j in range(len(t) - 1):
        if np.isfinite(y[j]) and np.isfinite(y[j + 1]) and (w[j] > 0 or w[j + 1] > 0):
            ax.plot(t[j:j + 2], y[j:j + 2], color=COLOR[u], lw=1.0, ls=(0, (1.2, 1.6)), zorder=2)
    ax.plot(t[w == 2], y[w == 2], "v", ms=ms, mfc="#fcfcfb", mec=COLOR[u], mew=1.2, zorder=3)
    ax.plot(t[w == 1], y[w == 1], "o", ms=ms - 1, mfc="#fcfcfb", mec=COLOR[u], mew=1.2, zorder=3)
    return t, y


FAINT_NOTE = {"mdev": "faint: the 10 ms bins carried on;\nMDEV averages white phase noise,\nso the two agree",
              "adev": "faint: the 10 ms bins carried on;\nabove the bold line = white phase noise",
              "tdev": "faint: the 10 ms bins carried on;\nTDEV averages white phase noise,\nso the two agree"}
HAT2_NOTE = "where the hat cannot separate the unit,\nthe second hat's: \u25bd upper bound, \u25cb value"


SHORT = {1: "TM4313", 2: "PLL-GPSDO tape", 3: "LBE-1421 drone", 4: "PLL-GPSDO no tape",
         5: "LBE-1421 cart", 6: "Amazon", 7: "BG7TBL green+silver", 8: "TM-4", 9: "PLL-GPSDO black box",
         10: "HP 10811B", 11: "TF-GNSSDO-10", 12: "ZYT-Samsung", 13: "FE-5680A Rb"}
HDEV_NOTE = ("dotted: the HP's ADEV.  HDEV ignores a linear\nfrequency drift, so the gap is its aging;"
             "\nfor the GPSDOs the two agree within ~30 %")
# slope guides, (exponent, label): MDEV separates white PM (tau^-3/2) from flicker PM (tau^-1)
SLOPES = {"mdev": ((-1.5, "white PM"), (-1.0, "flicker PM"), (-0.5, "white FM"), (0.0, "flicker FM"))}


def slope_key(ax, kind, small=False):
    """Slope guides in the empty upper right, each labelled.  Returns the artists."""
    t0, y0 = (300.0, 2e-8) if not small else (120.0, 1e-13)     # small: the empty lower right
    t = np.array([t0, t0 * 10 ** 0.8])
    out = [ax.text(t0, y0 * 2.2, "MDEV slopes" if kind == "mdev" else "slopes", fontsize=6.8 if small else 7.5,
                   color=MUTED, ha="left", va="bottom")]
    for a, lab in SLOPES[kind]:
        g = y0 * (t / t0) ** a
        out += ax.plot(t, g, color=MUTED, lw=0.9, zorder=1)
        out.append(ax.text(t[1] * 1.12, g[1], "tau^%g  %s" % (a, lab), fontsize=6.3 if small else 7, color=MUTED,
                           ha="left", va="center"))
    return out


GROUP_LS = ("-", (0, (5, 2.2)), (0, (6, 2, 1.2, 2)))    # drone candidates, lab, the others
# labels pinned by hand where the automatic placement is not good enough:
# (kind, TAG) -> {unit: (tau of the anchor, dx px, dy px)}
FIX = {                 # labels pinned by hand where the placer's choice was poor
    ("tdev", ""): {7: (3.0, 31, -166)},       # not straight up the 1 s line
    ("tdev", "_b"): {4: (1.5, 20, -213)},
}


def draw_dev(ax, t, v, color, ls="-", lw=1.6, ms=2.2, label=None, zorder=3):
    """A deviation curve, thinner where tau > T/8 (T the stretch): few averages left, as SimpleClock
    (arXiv:2611.16023) marks T/tau < 8 with hollow markers.  Ours are taken by hat2's values."""
    t8 = R["long"]["12-11"]["hours"] * 3600 / 8
    k = np.where(np.nan_to_num(t) > t8)[0]
    j = k[0] if len(k) else len(t)
    ax.plot(t[:j], v[:j], color=color, lw=lw, ls=ls, marker="o", ms=ms, zorder=zorder, label=label)
    if j < len(t):
        ax.plot(t[j - 1:], v[j - 1:], color=color, lw=lw * 0.45, ls=ls, marker="o", ms=ms * 0.55, zorder=zorder)


THIN_KEY = ("thinner: tau > T/8 (few averages)", dict(color="#555555", lw=0.7))


def tau_right(lo_hdev=False):
    """The right end of a deviation plot: past the stretch's longest tau (a third of it), and at
    least 2e4 s.  (It was fixed at 2e4 s, set for stretch a's 7 h, and hid stretch b's taus from
    2e4 to 5.6e4 s.)"""
    t = R["long"]["12-11"]["taus"]
    return max(3e4 if lo_hdev else 2e4, 1.4 * max(t))


def fig_dev_all(kind, fn, extra=None, title=None):
    """Every unit on one axes, each labelled by a box with a line to its trace (labels.py).  What
    applies to a place on the plot is written there: the change of method at 1 s, the faint
    continuation, hat2's marks, the floor; the line styles get a small key."""
    import labels
    fig, ax = plt.subplots(figsize=(13, 8.4), dpi=130)
    ft, fd = floor_curve(kind)
    ax.plot(ft, fd, color=FLOORC, lw=2.2, zorder=1)
    curves, texts, colors, ranges = {"floor": (ft, fd)}, {"floor": "board floor, one channel"}, \
        {"floor": FLOORC}, {"floor": (None, None)}
    tm4 = " (Dynamic)" if TAG == "" else " (Static)"
    faint, marks = {}, {}
    for gi, (gname, us) in enumerate(GROUPS):
        for u in us:
            t, v = dev_curve(u, kind)
            if not np.isfinite(v).any():          # HDEV: units with no long record
                continue
            draw_dev(ax, t, v, COLOR[u], ls=GROUP_LS[gi])
            tf, vf = faint[u] = faint_curve(u, kind)
            devplot.draw_faint(ax, tf, vf, COLOR[u])
            tg, vg = draw_gap_marks(ax, u, kind)
            ft2, fy2, fw2 = full_series(u, kind)
            marks[u] = (ft2[fw2 > 0], fy2[fw2 > 0])
            curves[u] = (np.r_[tg, np.nan, tf], np.r_[vg, np.nan, vf])   # the labels see every part
            texts[u] = "%d  %s%s%s" % (u, SHORT[u], tm4 if u == 8 else "",
                                       "" if long_ok(u) else " (to 1 s)")
            colors[u] = COLOR[u]
            ranges[u] = (1.0, None) if long_ok(u) else (None, 1.0)   # the long part, where they part
    # notes that point at what they explain: the faint line where it stands furthest above the
    # bold one, and hat2's marks (the Rb's if it has any)
    l1 = {u: stat("long", kind, u)[1][0] for u in faint}                      # the long part at 1 s
    step = {u: faint[u][1][0] / l1[u] for u in faint if len(faint[u][1]) and long_ok(u)}
    step = {u: r for u, r in step.items() if np.isfinite(r)}
    if step:
        u = max(step, key=step.get) if kind == "adev" else (13 if 13 in step else min(step, key=step.get))
        curves["faint"], texts["faint"], colors["faint"] = faint[u], FAINT_NOTE[kind], MUTED
        ranges["faint"] = (1.6, 7.0)
    mk = [u for u in marks if len(marks[u][0])]
    if mk:
        u = 13 if 13 in mk else max(mk, key=lambda q: len(marks[q][0]))
        curves["hat2"], texts["hat2"], colors["hat2"] = marks[u], HAT2_NOTE, MUTED
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlim(*((0.7, tau_right(True)) if kind == "hdev" else (0.008, tau_right())))
    ax.set_ylim(*YLIM[kind])
    grid(ax); ax.grid(True, which="minor", color=GRID, lw=0.3)
    ax.set_xlabel("tau (s)")
    ax.set_ylabel(YLAB[kind])
    avoid = [] if kind == "hdev" else devplot.mark_1s(ax, INK, MUTED)
    if kind in SLOPES:
        avoid += slope_key(ax, kind)
    avoid.append(devplot.style_key(ax, [("drone candidates", "-"), ("lab GPSDOs and the Rb", "--"),
                                        ("the others", "-.")],
                                   "lower right" if kind == "tdev" else "lower left", INK, extra=[THIN_KEY]))
    if kind == "hdev":                    # the two free-running units' ADEV, for comparison
        for u, note in ((10, HDEV_NOTE), (13, "13's ADEV, dotted")):
            t, v = stat("long", "adev", u)
            ax.plot(t, v, color=COLOR[u], lw=1.1, ls=":", zorder=2)
            m = t >= 100
            curves["a%d" % u], texts["a%d" % u], colors["a%d" % u] = (t[m], v[m]), note, COLOR[u]
    ax.set_title(title or "%s of each unit alone (three-cornered hat), GPS-locked on the roof: %s, %.1f h"
                 % (WHAT[kind], MSPAN, R["long"]["12-11"]["hours"]), loc="left", fontsize=10.5, color=INK)
    if extra:                             # more curves and notes (e.g. another paper's), labelled with the rest
        extra(ax, kind, curves, texts, colors, ranges, avoid)
    fig.tight_layout()
    labels.place(ax, curves, texts, colors, ranges=ranges, fix=FIX.get((kind, TAG)), avoid=avoid)
    save(fig, fn[:-4], "")
    plt.close(fig)


def fig_dev(kind, fn):
    fig, axs = plt.subplots(1, 3, figsize=(15, 5.6), dpi=130, sharey=True)
    ft, fd = floor_curve(kind)
    for col, (gname, us) in enumerate(GROUPS):
        ax = axs[col]
        ax.plot(ft, fd, color=FLOORC, lw=2.2, zorder=1,          # the floor's TDEV is in ps already
                label="board floor, one channel")
        for u in us:
            t, v = dev_curve(u, kind)
            draw_dev(ax, t, v, COLOR[u], ms=2.5, label=label(u) + ("" if long_ok(u) else "  (to 1 s)"))
            devplot.draw_faint(ax, *faint_curve(u, kind), COLOR[u])
            draw_gap_marks(ax, u, kind, ms=5)
        ax.set_xscale("log"); ax.set_yscale("log")
        ax.set_xlim(*((0.7, tau_right(True)) if kind == "hdev" else (0.008, tau_right())))
        ax.set_ylim(*YLIM[kind])
        grid(ax); ax.grid(True, which="minor", color=GRID, lw=0.3)
        if kind != "hdev":
            devplot.mark_1s(ax, INK, MUTED, fontsize=7, small=True)
        ax.set_title(gname)
        ax.set_xlabel("tau (s)")
        where = dict(loc="upper right") if kind != "tdev" else \
            dict(loc="lower right") if col == 2 else dict(loc="center left", bbox_to_anchor=(0.0, 0.74))
        lg = devplot.ordered_legend(ax, fontsize=6.8, **where)
        ax.add_artist(lg)
        if col == 0 and kind != "hdev":
            devplot.style_key(ax, [], "lower right" if kind == "tdev" else "lower left", INK, fontsize=6.8,
                              extra=[devplot.faint_key(INK), THIN_KEY,
                                     ("second hat's upper bound", dict(color=INK, ls="none", marker="v", mfc="none", ms=5)),
                                     ("second hat's value", dict(color=INK, ls="none", marker="o", mfc="none", ms=4.5))])
        if col == 0 and kind in SLOPES:
            slope_key(ax, kind, small=True)
    tr = axs[1].transAxes
    right = kind == "tdev"                         # where the panel is empty
    axs[1].text(0.98 if right else 0.02, 0.03, "locked units share GPS,\nso at long tau the hat can\n"
                "underestimate them (fig. 12)", transform=tr, ha="right" if right else "left", va="bottom",
                fontsize=6.8, color=MUTED)
    axs[0].set_ylabel(YLAB[kind])
    fig.suptitle("%s of each unit alone (three-cornered hat), GPS-locked on the roof: %s, %.1f h"
                 % (WHAT[kind], MSPAN, R["long"]["12-11"]["hours"]), x=0.06, y=0.99, ha="left", fontsize=10.5, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    save(fig, fn[:-4], "")
    plt.close(fig)


# ---------------------------------------------------------------------------
PSD_JOIN = 0.1          # Hz: below, the whole stretch as one record of 100 ms means; above, 10 ms bins


def pair_psd(a, b, fl):
    """S_y(f) of the pair a-b over the whole stretch, on the grid fl; None if the pair is missing
    or its phase was not followed across the chunk joins."""
    for k in ("%d-%d" % (a, b), "%d-%d" % (b, a)):
        c = R["long"].get(k)
        if c and c.get("psd") and c.get("worst_join_ps", 1e9) < JOIN_OK:
            f, v = (np.asarray(q, float) for q in c["psd"])
            return np.exp(np.interp(np.log(fl), np.log(f), np.log(v)))
    return None


def psd_bound(u):
    """Where the hat cannot separate unit u (its estimate comes out negative), an upper bound:
    its quietest pair with a unit whose noise is independent of its own, S_u <= S_(u-b) =
    S_u + S_b.  For the HP and the Rb every partner qualifies; for a GPSDO only the two
    free-running units do (in a pair of GPSDOs the GPS part they share cancels)."""
    fl = np.array(R["hat"]["long"]["f"])
    S = [v for v in (pair_psd(u, b, fl) for b in ([b for b in NAMES if b != u] if u in FREE else FREE))
         if v is not None]
    return np.nanmin(np.vstack(S), axis=0) if S else np.full(len(fl), np.nan)


def psd_series(u):
    """Unit u's spectrum: the long record below PSD_JOIN (the hat's value, else the bound), then
    the 10 ms bins.  (f, S, what): what 0 = the hat, 2 = an upper bound, -1 nothing; a nan
    between the two parts."""
    H = R["hat"]
    fs, fl = np.array(H["short"]["f"]), np.array(H["long"]["f"])
    F, S, W = [], [], []
    if long_ok(u):
        pl = arr(H["long"]["psd"].get(str(u), [None] * len(fl))) ** 2     # the hat keeps sqrt(S_y)
        ub = psd_bound(u)
        for f, a, b in zip(fl, pl, ub):
            if f < PSD_JOIN:
                F.append(f)
                S.append(a if np.isfinite(a) else b)
                W.append(0 if np.isfinite(a) else (2 if np.isfinite(b) else -1))
    F.append(np.nan); S.append(np.nan); W.append(-1)
    ps = arr(H["short"]["psd"].get(str(u), [None] * len(fs))) ** 2
    for f, a in zip(fs, ps):
        if f >= PSD_JOIN:
            F.append(f); S.append(a); W.append(0 if np.isfinite(a) else -1)
    return np.array(F), np.array(S), np.array(W)


def draw_psd(ax, u, ls="-", lw=1.3, ms=5, label=None):
    """The hat's values as a line; upper bounds as open triangles, joined to each other and to the
    line by a dotted line; and a dotted line from the long record's last point to the 10 ms bins'
    first.  Returns (f, S, what)."""
    f, v, w = psd_series(u)
    y = np.where(w == 0, v, np.nan)
    ax.plot(f, y, color=COLOR[u], lw=lw, ls=ls, zorder=3, label=label)
    lone = [j for j in range(len(f)) if w[j] == 0 and (j == 0 or w[j - 1] != 0) and (j == len(f) - 1 or w[j + 1] != 0)]
    ax.plot(f[lone], v[lone], "o", ms=2.5, color=COLOR[u], zorder=3)          # a hat value between two bounds
    dot = dict(color=COLOR[u], lw=1.0, ls=(0, (1.2, 1.6)), zorder=2)
    fin = np.isfinite(v)
    for j in range(len(f) - 1):
        if fin[j] and fin[j + 1] and (w[j] == 2 or w[j + 1] == 2):
            ax.plot(f[j:j + 2], v[j:j + 2], **dot)
    k = int(np.where(np.isnan(f))[0][0])
    a = [j for j in range(k) if fin[j]]
    b = [j for j in range(k + 1, len(f)) if fin[j]]
    if a and b:
        ax.plot([f[a[-1]], f[b[0]]], [v[a[-1]], v[b[0]]], **dot)
    ax.plot(f[w == 2], v[w == 2], "v", ms=ms, mfc="#fcfcfb", mec=COLOR[u], mew=1.2, zorder=3)
    return f, v, w


def slope_guides(ax):
    """Three-quarters of a decade long, in the empty lower left, so that neither they nor their
    labels touch a curve or an axis.  Returns the artists."""
    fk = np.array([1.2e-4, 1.2e-4 * 10 ** 0.75])
    out = []
    for alpha, txt in ((2, "f^2  white PM"), (0, "f^0  white FM"), (-1, "f^-1  flicker FM"),
                       (-2, "f^-2  random-walk FM")):
        g = 1.6e-25 * (fk / fk[0]) ** alpha
        out += ax.plot(fk, g, color=MUTED, lw=0.9, zorder=0)
        out.append(ax.text(fk[1] * 1.15, g[1], txt, fontsize=6.5, color=MUTED, ha="left", va="center"))
    return out


PSD_KEY = [("dotted: the two methods joined", dict(color="#0b0b0b", lw=1.0, ls=(0, (1.2, 1.6)))),
           ("upper bound where the hat cannot separate\nthe unit: its quietest pair with a free-running unit",
            dict(color="#0b0b0b", ls="none", marker="v", mfc="none", ms=5))]


def fig_psd():
    fig, axs = plt.subplots(1, 3, figsize=(15, 5.6), dpi=130, sharey=True)
    for col, (gname, us) in enumerate(GROUPS):
        ax = axs[col]
        for u in us:
            draw_psd(ax, u, label=label(u) + ("" if long_ok(u) else "  (above 0.1 Hz only)"))
        if col == 1:                       # once: the legend and the key are there in the others
            slope_guides(ax)
        ax.set_xscale("log"); ax.set_yscale("log")
        ax.set_xlim(3e-5, 60); ax.set_ylim(1e-27, 1e-12)
        devplot.mark_split(ax, PSD_JOIN, "the whole stretch\n(100 ms means)", "10 ms bins,\neach minute",
                           INK, MUTED, fontsize=7, y=0.955, span=2.6)
        grid(ax); ax.grid(True, which="minor", color=GRID, lw=0.3)
        ax.set_title(gname)
        ax.set_xlabel("Fourier frequency f (Hz)")
        ax.add_artist(devplot.ordered_legend(ax, 0, fontsize=7, **(
            dict(loc="lower right") if col == 2 else dict(loc="upper right", bbox_to_anchor=(1.0, 0.83)))))
        if col == 0:
            devplot.style_key(ax, [], "lower right", INK, fontsize=6.5, extra=PSD_KEY)
    axs[0].set_ylabel("S_y(f), fractional frequency PSD (1/Hz)\n"
                      "at 10 MHz, S_phi(f) = (2 pi 10^7)^2 S_y(f) / (2 pi f)^2", fontsize=8.5)
    fig.suptitle("The spectrum of each unit's frequency wander, alone (three-cornered hat), linear drift removed, "
                 "on the roof: %s" % MSPAN, x=0.06, y=0.99, ha="left", fontsize=10.5, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    save(fig, "fig4_psd")
    plt.close(fig)


def fig_psd_all():
    """Every unit's spectrum on one axes, labelled on its trace (labels.py), as fig_dev_all."""
    import labels
    fig, ax = plt.subplots(figsize=(13, 8.4), dpi=130)
    curves, texts, colors, ranges, marks = {}, {}, {}, {}, {}
    tm4 = " (Dynamic)" if TAG == "" else " (Static)"
    for gi, (gname, us) in enumerate(GROUPS):
        for u in us:
            f, v, w = draw_psd(ax, u, ls=GROUP_LS[gi], lw=1.5)
            curves[u] = (f, v)
            texts[u] = "%d  %s%s%s" % (u, SHORT[u], tm4 if u == 8 else "", "" if long_ok(u) else " (above 0.1 Hz)")
            colors[u] = COLOR[u]
            ranges[u] = (None, None) if long_ok(u) else (PSD_JOIN, None)
            if (w == 2).any():
                marks[u] = (f[w == 2], v[w == 2])
    avoid = slope_guides(ax)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlim(3e-5, 60); ax.set_ylim(1e-27, 1e-12)
    grid(ax); ax.grid(True, which="minor", color=GRID, lw=0.3)
    ax.set_xlabel("Fourier frequency f (Hz)")
    ax.set_ylabel("S_y(f), fractional frequency PSD (1/Hz)\n"
                  "at 10 MHz, S_phi(f) = (2 pi 10^7)^2 S_y(f) / (2 pi f)^2")
    avoid += devplot.mark_split(ax, PSD_JOIN, "the whole stretch as one\nrecord (100 ms means)",
                                "10 ms bins, each\nminute alone", INK, MUTED, fontsize=8, y=0.955, span=3.2)
    avoid.append(devplot.style_key(ax, [("drone candidates", "-"), ("lab GPSDOs and the Rb", "--"),
                                        ("the others", "-.")], "lower right", INK, extra=PSD_KEY))
    if marks:
        u = 13 if 13 in marks else max(marks, key=lambda q: len(marks[q][0]))
        curves["ub"], texts["ub"], colors["ub"] = marks[u], "upper bounds", MUTED
    ax.set_title("The spectrum of each unit's frequency wander, alone (three-cornered hat), linear drift removed, "
                 "on the roof: %s" % MSPAN, loc="left", fontsize=10.5, color=INK)
    fig.tight_layout()
    labels.place(ax, curves, texts, colors, ranges=ranges, avoid=avoid)
    save(fig, "fig4_psd_all")
    plt.close(fig)


# ---------------------------------------------------------------------------
def cut_jumps(t, x, thr=300.0):
    """Steps of more than thr ns between neighbouring 10 s means (the TM4313's lost cycles): the
    minutes around each are cut out and everything after it is moved back by the step, so that
    the rest of the trace stays on the same scale as the other units.  -> x, [(time, step ns)]."""
    t, x = np.asarray(t, float), np.array(x, float)
    ev = []
    for i in np.where(np.abs(np.diff(x)) > thr)[0]:
        if ev and t[i] - ev[-1][1] < 600:
            ev[-1][1] = t[i + 1]
        else:
            ev.append([t[i], t[i + 1]])
    out = []
    for ta, tb in ev:
        before = (t >= ta - 780) & (t < ta - 180)
        after = (t > tb + 300) & (t <= tb + 900)
        if before.sum() < 5 or after.sum() < 5:
            continue
        step = np.nanmedian(x[after]) - np.nanmedian(x[before])
        x[(t >= ta - 180) & (t <= tb + 300)] = np.nan
        x[t > tb + 300] -= step
        out.append((ta, step))
    return x, out


def fig_time_error():
    fig, axs = plt.subplots(1, 3, figsize=(15, 6.0), dpi=130)
    for col, (gname, us) in enumerate(GROUPS):
        ax = axs[col]
        rows = []
        for u in us:
            c = R["long"].get("%d-%d" % (u, REF))
            if u == REF or not c or not long_ok(u):        # the TF itself is the zero line
                continue
            lab = label(u)
            if u in FREE:
                x = np.array(c["x10_resid_ps"]) / 1e3
                lab += ", mean frequency and drift removed"
            else:
                x = np.array(c["x10_ps"]) / 1e3
                x, jumps = cut_jumps(c["t10"], x - x[0])
                for ta, step in jumps:
                    ax.axvline(when(ta)[0], color=COLOR[u], lw=0.9, ls=(0, (2, 2)), zorder=1)
                if jumps:
                    lab += ", %s cut out at the dotted line%s\n(%s ns: %s cycles)" % (
                        "its jump" if len(jumps) == 1 else "its %d jumps" % len(jumps), "s" if len(jumps) > 1 else "",
                        ", ".join("%+.0f" % s_ for _, s_ in jumps), ", ".join("%+.0f" % (s_ / 100) for _, s_ in jumps))
            rows.append((u, lab, c["t10"], x))
        big = max((np.nanmax(np.abs(x)) for *_, x in rows), default=0) > 3000        # this panel in us
        sc, unit = (1e-3, "\u00b5s") if big else (1.0, "ns")
        # the legend under the panel, in the traces' order at the right end, clear of the data
        rows.sort(key=lambda r: -np.nanmean(r[3][-len(r[3]) // 20:]))
        for u, lab, t, x in rows:
            pp = sc * (np.nanmax(x) - np.nanmin(x))
            ax.plot(when(t), sc * x, color=COLOR[u], lw=1.0,
                    label="%s: %s %s peak to peak" % (lab, "%.0f" % pp if pp >= 100 else "%.3g" % pp, unit))
        ax.axhline(0, color=MUTED, lw=0.7, zorder=1)
        grid(ax)
        shade_visits(ax)
        ax.set_title(gname)
        ax.set_ylabel("time error against the TF (%s)%s" % (
            unit, "\n1 ns is 108 deg at 300 MHz, 540 deg at 1.5 GHz" if col == 0 else ""), fontsize=8.5)
        time_axis(ax, max(MAIN["first"], START), min(MAIN["last"], END or MAIN["last"]))
        ax.set_xlabel("PST")
        hh, ll = ax.get_legend_handles_labels()
        if col == 0 and visits_in(START, END or MAIN["last"]):
            hh.append(Patch(color=VISITC)); ll.append("someone at the board")
        ax.legend(hh, ll, loc="upper left", fontsize=7.5, bbox_to_anchor=(-0.01, -0.13), borderaxespad=0)
        lo, hi = when(START - 600)[0], when((END or MAIN["last"]) + 600)[0]      # the stretch's own span only
        ax.set_xlim(lo, hi)
    fig.suptitle("Each unit's time error against the TF-GNSSDO-10 (11), 10 s means, from zero at the start, "
                 "on the roof: %s" % MSPAN, x=0.01, y=0.985, ha="left", fontsize=11, color=INK)
    fig.subplots_adjust(left=0.05, right=0.99, top=0.89, bottom=0.27, wspace=0.17)
    save(fig, "fig5_time_error")
    plt.close(fig)


# ---------------------------------------------------------------------------
def fig_lock_in():
    fig, axs = plt.subplots(1, 3, figsize=(15, 5.4), dpi=130, sharey=True)
    for col, (gname, us) in enumerate(GROUPS):
        ax = axs[col]
        for u in us:
            if u == REF:
                continue
            d = pair_y(u, REF)
            if d is None:
                continue
            t, y = d
            k = t <= START + 600
            ax.plot((t[k] - POWER_ON) / 60, np.abs(y[k]) * 1e9, ".-", ms=3, lw=0.6, color=COLOR[u],
                    label=label(u))
        ax.axhline(0.2, color=MUTED, lw=0.6, ls=":")
        ax.axvline((START - POWER_ON) / 60, color=MUTED, lw=0.6, ls="--")
        tr = mtransforms.blended_transform_factory(ax.transData, ax.transAxes)
        ax.text((START - POWER_ON) / 60, 1.01, "stability figures start", transform=tr, fontsize=6.8,
                color=MUTED, ha="center", va="bottom")
        if col == 2:
            tr = mtransforms.blended_transform_factory(ax.transAxes, ax.transData)
            ax.text(1.01, 0.2, "0.2 ppb: locked\nonce 3 minutes\nin a row are\nwithin it", transform=tr,
                    fontsize=6.8, color=MUTED, ha="left", va="center")
        ax.set_yscale("log")
        ax.set_ylim(1e-3, 1e4)
        grid(ax)
        ax.set_title(gname)
        ax.set_xlabel("minutes since power-on (14:35:50 PST Dec 10)")
        ax.legend(loc="upper left", fontsize=7.5, bbox_to_anchor=(-0.01, -0.15), borderaxespad=0, ncol=2)
    axs[0].set_ylabel("|frequency offset from the TF| (ppb)")
    fig.suptitle("The lock-in after a cold start (all switched on together): each unit's frequency against "
                 "the TF-GNSSDO-10, one point a minute.  The TF is still settling early on.",
                 x=0.045, y=0.99, ha="left", fontsize=11, color=INK)
    fig.subplots_adjust(left=0.045, right=0.94, top=0.87, bottom=0.24, wspace=0.05)
    save(fig, "fig0_lock_in")
    plt.close(fig)


# ---------------------------------------------------------------------------
def hat2_series(u, kind, rule, part):
    """(taus, est, lo, hi, ub) of hat2's estimate for unit u, as arrays (nan where absent)."""
    H = R["hat2"][part]
    d = H.get("%s_%s" % (rule, BASE.get(kind, kind)), {}).get(str(u))
    t = np.array(H["taus"], float)
    if not d:
        z = np.full(len(t), np.nan)
        return t, z, z, z, z
    n = len(d["est"])
    sc = kscale(kind, t[:n])
    return (t[:n],) + tuple(arr(d[k]) * sc for k in ("est", "lo", "hi", "ub"))


def fig_hat_methods(kind, fn):
    """Old hat (top) against hat2 (bottom), the same three groups as fig2/fig3."""
    fig, axs = plt.subplots(2, 3, figsize=(15, 10.2), dpi=130, sharey=True, sharex=True)
    ft, fd = floor_curve(kind)
    sc = 1e12 if kind == "tdev" else 1.0
    C = R["hat2"]["long"]["common"].get(kind, {})
    ct = np.array(R["hat2"]["long"]["taus"], float)
    for col, (gname, us) in enumerate(GROUPS):
        for row in (0, 1):
            ax = axs[row, col]
            ax.plot(ft, fd, color=FLOORC, lw=2.2, zorder=1, label=None if row else "board floor, one channel")
            ax.axvline(1.0, color=MUTED, lw=0.6, ls=":")
        devplot.mark_1s(axs[0, col], INK, MUTED, fontsize=7, small=True)
        ax = axs[0, col]
        for u in us:
            t, v = dev_curve(u, kind)
            ax.plot(t, v, color=COLOR[u], lw=1.6, marker="o", ms=2.5, zorder=3, label=label(u))
            devplot.draw_faint(ax, *faint_curve(u, kind), COLOR[u])
        ax.set_title("%s: against the quietest references" % gname)
        ax = axs[1, col]
        if C:
            ce, cl, ch, cu = (arr(C[k]) * sc for k in ("est", "lo", "hi", "ub"))
            n = len(ce)
            ax.fill_between(ct[:n], cl, ch, color=INK, alpha=0.12, lw=0, zorder=2)
            ax.plot(ct[:n], ce, color=INK, lw=1.4, zorder=4, label="GPS part the GPSDOs share, cov(u-Rb, b-HP)")
            ax.plot(ct[:n], cu, ls="none", marker="v", ms=4, mfc="none", mec=INK, mew=0.7, zorder=4)
        for u in us:
            ok = long_ok(u)
            ts, se, _, _, _ = hat2_series(u, kind, "own", "short")
            tl, le, _, _, _ = hat2_series(u, kind, "own", "long")
            s, l = ts < 1.0, (tl >= 1.0) & ok
            ax.plot(np.r_[ts[s], np.nan, tl[l]], np.r_[se[s], np.nan, le[l]], color=COLOR[u], lw=1.0,
                    ls="--", zorder=3)
            if not ok:
                ax.plot(ts[s], se[s], color=COLOR[u], lw=1.0, ls="--", label=label(u) + "  (to 1 s)")
                continue
            tl2, e, lo, hi, ub = hat2_series(u, kind, "total", "long")
            m = tl2 >= 1.0
            ax.errorbar(tl2[m], e[m], yerr=[np.nan_to_num(e[m] - lo[m]), np.nan_to_num(hi[m] - e[m])],
                        color=COLOR[u], marker="o", ms=3, lw=1.4, elinewidth=0.8, capsize=1.5, zorder=4,
                        label=label(u))
            ax.plot(tl2[m], ub[m], ls="none", marker="v", ms=4, mfc="none", mec=COLOR[u], mew=0.8, zorder=4)
        ax.set_title("%s: against true time" % gname)
        for row in (0, 1):
            ax = axs[row, col]
            ax.set_xscale("log"); ax.set_yscale("log")
            ax.set_xlim(0.008, tau_right())
            if kind == "adev":
                ax.set_ylim(1e-14, 1e-7)
            else:
                ax.set_ylim(1e-1, 1e6)
            grid(ax); ax.grid(True, which="minor", color=GRID, lw=0.3)
            if kind == "tdev":                  # under the 1 s marker
                devplot.ordered_legend(ax, loc="upper left", fontsize=6.5, bbox_to_anchor=(0.0, 0.86 if row == 0 else 1.0))
            else:
                devplot.ordered_legend(ax, loc="upper right", fontsize=6.5)
        axs[1, col].set_xlabel("tau (s)")
    for row in (0, 1):
        axs[row, 0].set_ylabel("overlapping ADEV" if kind == "adev" else "TDEV (ps)")
    what = "Overlapping ADEV" if kind == "adev" else "TDEV"
    dr = R["hat2"]["long"]["drift_per_day"]
    # what each row is, in its first panel, where the plot is empty
    corner = dict(x=0.03, y=0.03, ha="left", va="bottom") if kind == "adev" else dict(x=0.97, y=0.03, ha="right",
                                                                                         va="bottom")
    axs[0, 0].text(s=("Top row, as in fig. %s: the quietest pair of references at\neach tau, GPSDOs allowed.  "
                      "With two GPSDO references\nthe GPS part every GPSDO shares cancels, so a GPSDO\n"
                      "looks quieter than it is against true time." % ("2" if kind == "adev" else "3")),
                   transform=axs[0, 0].transAxes, fontsize=6.8, color=INK, linespacing=1.2,
                   bbox=dict(boxstyle="round,pad=0.4", fc="#fcfcfb", ec="#d9d9d4", lw=0.8), **corner)
    ex = [("dots, 1-sigma bars: against true time (references: the HP and the Rb,\n"
           "their drift of %+.1e and %+.1e a day removed)" % (dr["10"], dr["13"]),
           dict(color=INK, marker="o", ms=3, lw=1.2)),
          ("open triangle: an upper bound, where the hat cannot separate the unit",
           dict(color=INK, ls="none", marker="v", mfc="none", ms=4.5)),
          ("dashed: its own part (the quietest references, GPSDOs allowed);\nbelow 1 s only this: "
           "the HP's and the Rb's channels have extra edges there", dict(color=INK, ls="--", lw=1.0)),
          ("black: the GPS part the GPSDOs share (cov(u-Rb, b-HP)); a line\nwhere it is resolved, triangles where "
           "it is only bounded", dict(color=INK, lw=1.4))]
    from matplotlib.lines import Line2D
    fig.legend([Line2D([], [], **kw) for _, kw in ex], [t for t, _ in ex], loc="lower center", ncol=2,
               fontsize=7.2, title="Bottom row: against true time (the second hat)", title_fontsize=7.5, frameon=True, framealpha=0.95,
               edgecolor="#d9d9d4", bbox_to_anchor=(0.5, 0.0), handlelength=2.6)
    fig.suptitle("%s of each unit alone, the three-cornered hat two ways, on the roof: %s, %.1f h"
                 % (what, MSPAN, R["long"]["12-11"]["hours"]), x=0.04, y=0.995, ha="left", fontsize=10.5, color=INK)
    fig.tight_layout(rect=(0, 0.075, 1, 0.975))
    save(fig, fn[:-4], "")
    plt.close(fig)


COH_NAMES = (("3e+08", "300 MHz"), ("5e+08", "500 MHz"), ("1.6e+09", "1.6 GHz (the drone's band)"))


def t99(T, C):
    """The longest integration keeping >= 99 % mean coherence (log interpolation); 0 if even 1 s fails."""
    T, C = np.array(T, float), arr(C)
    ok = np.isfinite(C)
    T, C = T[ok], C[ok]
    j = np.where(C < 0.99)[0]
    if not len(j):
        return np.inf
    if j[0] == 0:
        return 0.0
    j = j[0]
    return float(np.exp(np.interp(0.99, [C[j], C[j - 1]], [np.log(T[j]), np.log(T[j - 1])])))


LIKE_PAIRS = (("3-5", "3-5 LBE drone - cart", "-"), ("2-4", "2-4 PLL tape - no tape", "-."))


def fig_coherence(fn):
    """Coherence as Lau, Pollarolo & Mena-Parra (2026, arXiv:2611.16023) define it in their Eq. 4: for a
    pair's unscaled phase x, |(1/T) integral exp(i 2 pi nu x) dt|, averaged over every window start, from
    100 ms samples (theirs are 1 s), no trend removed.  Each unit against the ZYT-Samsung, the quietest locked unit."""
    import labels
    fig, axs = plt.subplots(1, 3, figsize=(16, 6.0), dpi=130, sharey=True)
    pairs = []
    for u in [1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 13]:
        k = "%d-12" % u if "%d-12" % u in R["long"] else "12-%d" % u
        if k in R["long"] and "coh" in R["long"][k]:
            pairs.append((u, k))
    rows = []
    for ax, (nu, nname) in zip(axs, COH_NAMES):
        curves, texts, colors = {}, {}, {}
        for gi, (gname, us) in enumerate(GROUPS):
            for u, k in pairs:
                if u not in us:
                    continue
                c = R["long"][k]["coh"]
                T, C = np.array(c["T"], float), arr(c["C"][nu])
                L = np.clip(1 - C, 1e-5, 1)                      # the amplitude lost
                ax.plot(T, L, color=COLOR[u], lw=1.5, ls=GROUP_LS[gi], marker="o", ms=2.4, zorder=3)
                curves[u], texts[u], colors[u] = (T, L), "%d %s" % (u, SHORT[u]), COLOR[u]
        for kk, lab, ls in LIKE_PAIRS:                           # like units against each other (B - C)
            if kk in R.get("like", {}):
                c = R["like"][kk]["coh"]
                T, C = np.array(c["T"], float), arr(c["C"][nu])
                L = np.clip(1 - C, 1e-5, 1)
                ax.plot(T, L, color=INK, lw=1.4, ls=ls, marker="s", ms=2.4, zorder=4)
                curves[kk], texts[kk], colors[kk] = (T, L), lab, INK
        ax.axhline(0.01, color=INK, lw=0.9, ls="--", zorder=1)
        ax.text(4500, 0.0115, "1 % lost (99 % coherence)", fontsize=7.5, color=INK, va="bottom", ha="right")
        ax.set_xscale("log"); ax.set_yscale("log")
        ax.set_xlim(0.1, 5000)
        ax.set_ylim(1e-4, 2.5)
        grid(ax)
        ax.set_xlabel("integration time T (s)")
        ax.set_title(nname, loc="left", fontsize=10, color=INK)
        fig.subplots_adjust(left=0.045, right=0.995, top=0.86, bottom=0.09, wspace=0.05)   # before the labels are placed
        labels.place(ax, curves, texts, colors, ranges={u: (0.2, 50.0) for u in curves})
    axs[0].set_ylabel("amplitude lost against the ZYT-Samsung, 1 - mean |<exp(i 2 pi nu x)>| over T")
    fig.suptitle("How long each unit stays coherent with the ZYT-Samsung, and like units with each other (black), on the "
                 "roof: %s, %.1f h\n(Eq. 4 of Lau et al. 2026: the pair's phase, 100 ms samples, no trend removed)"
                 % (MSPAN, R["long"]["12-11"]["hours"]), x=0.045, y=0.985, ha="left", fontsize=11, color=INK)
    fig.subplots_adjust(left=0.045, right=0.995, top=0.86, bottom=0.09, wspace=0.05)
    save(fig, fn[:-4], "")
    plt.close(fig)
    out = ["longest integration with >= 99 %% mean coherence against the ZYT-Samsung (s), %s, %.1f h"
           % (MSPAN, R["long"]["12-11"]["hours"]),
           "%-26s %8s %8s %8s" % ("unit", "300 MHz", "500 MHz", "1.6 GHz")]
    for u, k in pairs:
        c = R["long"][k]["coh"]
        out.append("%-26s %8.1f %8.1f %8.1f" % (("%d %s" % (u, SHORT[u]),) + tuple(t99(c["T"], c["C"][nu])
                                                                                for nu, _ in COH_NAMES)))
    for kk, lab, _ in LIKE_PAIRS:
        if kk in R.get("like", {}):
            c = R["like"][kk]["coh"]
            out.append("%-26s %8.1f %8.1f %8.1f" % ((lab[:26],) + tuple(t99(c["T"], c["C"][nu]) for nu, _ in COH_NAMES)))
    out += ["", "SimpleClock (Lau, Pollarolo & Mena-Parra 2026, arXiv:2611.16023, sec. 6.1), B - C of two like units, "
            "1 s samples, 200 000 s:", "%-26s %8s %8s" % ("PPP/HAS, unmasked", "156", "41"),
            "%-26s %8s %8s" % ("standalone static, masked", "33", "17")]
    open(os.path.join(HERE, "coherence%s.txt" % TAG), "w").write("\n".join(out) + "\n")


BASE_JSON = os.path.join(HERE, "..", "baseline_20261210", "baseline.json")


def fig_free_vs_locked(fn):
    """Each unit free-running in the basement (no GPS, 13.7 h, the hat there) against GPS-locked on the
    roof (this stretch's hat), ADEV: where the two part is where the receiver's steering takes over."""
    B = json.load(open(BASE_JSON))
    fig, axs = plt.subplots(4, 4, figsize=(16, 13), dpi=110, sharex=True, sharey=True)
    order = [u for _, us in GROUPS for u in us]
    hb = B["long"][next(iter(B["long"]))]["hours"]
    for i, ax in enumerate(axs.flat):
        if i >= len(order):
            ax.axis("off")
            continue
        u = order[i]
        bs = (np.array(B["hat"]["short"]["taus"], float), arr(B["hat"]["short"]["adev"].get(str(u), [])))
        bl = (np.array(B["hat"]["long"]["taus"], float), arr(B["hat"]["long"]["adev"].get(str(u), [])))
        parts = ((bs, lambda t: t <= 1.0),) + (() if u == 9 else ((bl, lambda t: t >= 1.0),))   # 9: chatter breaks its joins
        for (t, v), keep in parts:
            n = min(len(t), len(v))
            t, v = t[:n], v[:n]
            m = keep(t)
            ax.plot(t[m], v[m], color=MUTED, lw=1.4, ls="--", marker="o", ms=1.8, zorder=2)
        T, Y, W = full_series(u, "adev")
        ax.plot(T, Y, color=COLOR[u], lw=1.6, marker="o", ms=2.0, zorder=3)
        ax.set_xscale("log"); ax.set_yscale("log")
        ax.set_xlim(0.008, tau_right(True))
        ax.set_ylim(1e-14, 1e-7)
        grid(ax)
        ax.set_title("%d  %s" % (u, SHORT[u]),
                     loc="left", fontsize=9, color=INK)
        if u in FREE:
            ax.text(0.97, 0.95, "free-running in both", transform=ax.transAxes, ha="right", va="top",
                    fontsize=7.5, color=MUTED)
    for i in range(len(order) - 4, len(order)):            # the lowest panel of each column
        axs.flat[i].tick_params(labelbottom=True)
        axs.flat[i].set_xlabel("tau (s)")
    for ax in axs[:, 0]:
        ax.set_ylabel("overlapping ADEV")
    key = axs.flat[len(order)]
    key.axis("off")
    key.legend([plt.Line2D([], [], color=INK, lw=1.6, marker="o", ms=2.5),
                plt.Line2D([], [], color=MUTED, lw=1.4, ls="--", marker="o", ms=2.0)],
               ["GPS-locked on the roof, %s, %.1f h" % (MSPAN, R["long"]["12-11"]["hours"]),
                "free-running in the basement (no GPS), %.1f h" % hb],
               loc="upper left", fontsize=8.5, frameon=False)
    key.text(0.03, 0.72, "Where the solid line leaves the dashed one\nis where the receiver's steering takes "
             "over:\nbelow it, GPS helps; above it, the loop\nadds noise the oscillator alone does not have.\n"
             "Both: each unit alone by the three-cornered\nhat; 10 ms bins to 1 s, 100 ms means after.",
             transform=key.transAxes, fontsize=8.5, color=INK, va="top")
    fig.suptitle("Each unit free-running (basement, no GPS) and GPS-locked (roof): overlapping ADEV",
                 x=0.05, y=0.985, ha="left", fontsize=12, color=INK)
    fig.subplots_adjust(left=0.05, right=0.99, top=0.94, bottom=0.045, hspace=0.2, wspace=0.06)
    save(fig, fn[:-4], "")
    plt.close(fig)


def figures():
    """Every figure of the stretch, as (function, its arguments)."""
    F = [] if TAG else [(fig_lock_in,)]
    F += [(fig_wander,), (fig_psd,), (fig_psd_all,), (fig_time_error,)]
    F += [(fig_dev, k, f) for k, f in (("adev", "fig2_adev%s.png"), ("tdev", "fig3_tdev%s.png"),
                                       ("mdev", "fig15_mdev%s.png"))]
    F += [(fig_dev_all, k, f) for k, f in (("adev", "fig2_adev_all%s.png"), ("tdev", "fig3_tdev_all%s.png"),
                                           ("mdev", "fig15_mdev_all%s.png"), ("hdev", "fig16_hdev_all%s.png"))
          if k != "hdev" or "hdev" in R["hat"]["long"]]
    if any("coh" in v for v in R["long"].values()):
        F.append((fig_coherence, "fig17_coherence%s.png"))
    if os.path.exists(BASE_JSON):
        F.append((fig_free_vs_locked, "fig18_free_vs_locked%s.png"))
    if "hat2" in R:
        F += [(fig_hat_methods, "adev", "fig12_hat_adev%s.png"), (fig_hat_methods, "tdev", "fig13_hat_tdev%s.png")]
    return [(f[0],) + tuple(a % TAG if "%s" in a else a for a in f[1:]) for f in F]


if __name__ == "__main__":
    # one forked worker a figure: placing the labels (labels.py) is what takes the time.
    # python3 plot_roof.py wander time_error: only the figures with these words in their function's name
    import multiprocessing
    F = [f for f in figures() if len(sys.argv) < 2 or any(w in f[0].__name__ for w in sys.argv[1:])]
    with multiprocessing.get_context("fork").Pool(int(os.environ.get("PLOT_WORKERS", 8)), maxtasksperchild=1) as pool:
        for r in [pool.apply_async(f[0], f[1:]) for f in F]:
            r.get()
    print("%s: %d figures" % (JSON, len(F)))
