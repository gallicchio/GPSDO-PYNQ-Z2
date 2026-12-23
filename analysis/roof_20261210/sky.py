#!/usr/bin/env python3
"""The roof's antennas and sky, from the receivers' own serial logs (serial_log.py).

    python3 sky.py [RUN_DIR]   # -> fig6_positions.png, fig7_sky.png, fig8_sky_residual.png,
                               #    fig9_gnss_time.png, and a summary

Positions: GGA from the TM4313, the BG7TBL green+silver and both LBE-1421s; the TM-4's #76; the
TF-GNSSDO's `gnss` answers (week_queries.sh); the ZYT-Samsung's GPS:POS? (its surveyed, fixed position).
Satellites (PRN, elevation, azimuth, C/N0): GSV from the four NMEA units, and the ZYT-Samsung's own
SYST:STAT? table (every ~4 s).  The PLL-GPSDO boards and the Amazon unit are not logged.

Heights are ellipsoidal where the receiver gives its geoid separation (GGA's MSL + separation).
The TF gives only MSL: the -32.1 m separation the u-blox units report here is added.  The
TM4313 reports a separation of 0, the ZYT-Samsung a "MSL" height and the TM-4 none: theirs are taken as
given (all three sit within metres of the ellipsoidal heights, so they are ellipsoidal).
"""
import bz2
import calendar
import collections
import datetime as dt
import glob
import math
import multiprocessing
import os
import re
import sys
import time

import devplot
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates                       # noqa: E402
import matplotlib.pyplot as plt                         # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm   # noqa: E402
from matplotlib.patches import Ellipse                  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(HERE, "..", "..", "gateware", "board", "gpsdo_units_20261209", "roof_20261210")
T0 = calendar.timegm((2026, 12, 10, 22, 36, 0, 0, 0, 0))   # power-on; earlier stamps predate NTP
TM4_CHANGE = calendar.timegm((2026, 12, 11, 6, 52, 57, 0, 0, 0))   # Auto Survey (SETTINGS_TESTS.md)
GEOID = -32.1                                   # the u-blox units' geoid separation here, m
KEEP_S = 30                                     # sky samples: one per satellite per 30 s

SLOT = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"]
INK, MUTED, GRID = "#0b0b0b", "#898781", "#e1e0d9"
# (log name, channel, label, colour); the ZYT-Samsung's position is fixed, drawn as a black cross
UNITS = [("tm4313", 1, "TM4313", SLOT[0]),
         ("lbe1421_drone", 3, "LBE-1421 drone", SLOT[1]),
         ("lbe1421_cart", 5, "LBE-1421 cart", SLOT[2]),
         ("bg7tbl_green_silver", 7, "BG7TBL green+silver", SLOT[3]),
         ("tm4", 8, "TM-4", SLOT[4]),
         ("tf_gnssdo", 11, "TF-GNSSDO-10", SLOT[5]),
         ("zyt_samsung_bnc", 12, "ZYT-Samsung (its fixed survey)", INK),
         ("lbmini", 0, "LB Mini (no channel; from 23:37 PST Dec 10)", "#5b5a55")]
SKY_UNITS = ["zyt_samsung_bnc", "tm4313", "bg7tbl_green_silver", "lbe1421_drone", "lbe1421_cart", "lbmini"]
SKY_COL = [INK, SLOT[0], SLOT[3], SLOT[1], SLOT[2], "#5b5a55"]
UBX_SYS = {0: "GP", 1: "SB", 2: "GA", 3: "BD", 5: "QZ", 6: "GL"}
# Receivers (read from the units 2026-12-11, or the manual) and antennas (Jason, 2026-12-11)
RECEIVER = {"zyt_samsung_bnc": "Samsung UCCM-LPK", "tm4313": "ATGM332D (CASIC)",
            "bg7tbl_green_silver": "u-blox 7", "lbe1421_drone": "u-blox (inferred)",
            "lbe1421_cart": "u-blox (inferred)", "tm4": "12-channel GPS", "tf_gnssdo": "not named",
            "lbmini": "u-blox M8 (SPG 3.01)"}
ANTENNA = {"zyt_samsung_bnc": "white UFO antenna", "tm4313": "small magnetic antenna",
           "bg7tbl_green_silver": "small magnetic antenna", "lbe1421_drone": "u-blox puck antenna",
           "lbe1421_cart": "u-blox puck antenna", "tm4": "large white cone antenna",
           "tf_gnssdo": "small magnetic antenna", "lbmini": "its own small antenna"}
PST = dt.timezone(dt.timedelta(hours=-8), "PST")
PST_OFFSET = -8 * 3600                  # s: PST minus UTC
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#c3c2b7", "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.titlesize": 9, "axes.titlelocation": "left",
                     "axes.titlecolor": INK, "legend.frameon": False, "legend.fontsize": 7.5,
                     "figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb",
                     "savefig.facecolor": "#fcfcfb"})


def files(run, name):
    """The unit's hourly logs, each hour once: the .bz2 if it exists, else the live .log."""
    by = {}
    for f in glob.glob(os.path.join(run, "serial_*", name + "_*.log*")):
        m = re.search(r"_(\d{8}T\d{2})\.log(\.bz2)?$", f)
        if m and (m.group(1) not in by or f.endswith(".bz2")):
            by[m.group(1)] = f
    return [by[k] for k in sorted(by)]


_hour = {}


def stamp(s):
    k = s[:13]
    if k not in _hour:
        _hour[k] = calendar.timegm((int(s[0:4]), int(s[5:7]), int(s[8:10]), int(s[11:13]), 0, 0, 0, 0, 0))
    return _hour[k] + int(s[14:16]) * 60 + float(s[17:23])


def dm(v, deg_digits):
    return float(v[:deg_digits]) + float(v[deg_digits:]) / 60.0


def mini_files(run):
    """The LB Mini's hourly UBX logs (lbmini_ubx_log.py), each hour once, the .bz2 if it exists."""
    by = {}
    for f in glob.glob(os.path.join(run, "lbmini", "lbmini_ubx_*.log*")):
        m = re.search(r"_(\d{8}T\d{2})\.log(\.bz2)?$", f)
        if m and (m.group(1) not in by or f.endswith(".bz2")):
            by[m.group(1)] = f
    return [by[k] for k in sorted(by)]


def run_end():
    """UTC seconds at which the undisturbed run ends (roof.RUN_END), for the roof run; else None.  The
    antennas' boxes came off and the antennas moved in the takedown after it."""
    import roof
    return (calendar.timegm(time.strptime(roof.RUN_END, "%Y-%m-%dT%H:%MZ"))
            if os.path.abspath(RUN) == os.path.abspath(roof.RUN) else None)


def parse_mini():
    """The LB Mini from its UBX: NAV-PVT (position, satellites used, pDOP), NAV-SAT (the sky)."""
    import struct
    import ubx_log
    pos, nsat, sky, top4 = [], [], [], []
    last = {}
    for fn in mini_files(RUN):
        for ts, c, i, p in ubx_log.mini_frames(fn):
            t = stamp(ts)
            if (c, i) == (0x01, 0x07) and len(p) >= 92:
                lon, lat, h = struct.unpack_from("<iii", p, 24)
                if p[20] >= 3 and p[21] & 1:                       # a 3-D fix, gnssFixOK
                    pos.append((t, lat * 1e-7, lon * 1e-7, h / 1e3))
                    nsat.append((t, p[23]))
            elif (c, i) == (0x01, 0x35) and len(p) >= 8:
                cn = []
                for j in range(p[5]):
                    g, svid, cno, el, az = struct.unpack_from("<BBBbh", p, 8 + 12 * j)
                    if cno == 0 or el < 0 or az < 0:
                        continue
                    cn.append(cno)
                    key = (UBX_SYS.get(g, str(g)), svid)
                    if t - last.get(key, -1e9) >= KEEP_S:
                        last[key] = t
                        sky.append((t, key[0], svid, el, az, cno))
                if len(cn) >= 4:
                    top4.append((t, float(np.mean(sorted(cn)[-4:]))))
    return dict(pos=pos, nsat=nsat, hdop=[], sky=sky, top4=top4)


def parse(name):
    """-> dict(pos=[(t, lat, lon, h)], nsat=[(t, n)], hdop=[(t, h)], sky=[(t, sys, prn, el, az, cno)],
    top4=[(t, mean C/N0 of the 4 strongest)])"""
    if name == "lbmini":
        return parse_mini()
    pos, nsat, hdop, sky = [], [], [], []
    persec = collections.defaultdict(list)
    last = {}
    tf = {}
    in_table = False
    want_pos = False
    for fn in files(RUN, name):
        op = bz2.open if fn.endswith(".bz2") else open
        with op(fn, "rt", errors="replace") as fh:
            for line in fh:
                ts, _, body = line.rstrip("\n").partition("\t")
                if len(ts) < 23 or not body:
                    continue
                t = stamp(ts)
                if t < T0:
                    continue
                if body.startswith("\\x0d"):
                    body = body[4:]
                try:
                    if body.startswith("$") and body[3:6] == "GGA":
                        f = body.split("*")[0].split(",")
                        if f[6] and f[6] != "0" and f[2] and f[4]:
                            lat = dm(f[2], 2) * (1 if f[3] == "N" else -1)
                            lon = dm(f[4], 3) * (1 if f[5] == "E" else -1)
                            h = float(f[9]) + (float(f[11]) if f[11] else 0.0)
                            pos.append((t, lat, lon, h))
                            nsat.append((t, int(f[7])))
                            hdop.append((t, float(f[8])))
                    elif body.startswith("$") and body[3:6] == "GSV":
                        f = body.split("*")[0].split(",")
                        sysid = body[1:3]
                        for i in range(4, len(f) - 3, 4):
                            prn, el, az, cno = f[i:i + 4]
                            if not (prn and el and az and cno):
                                continue
                            cno = int(cno)
                            persec[int(t)].append(cno)
                            key = (sysid, int(prn))
                            if t - last.get(key, -1e9) >= KEEP_S:
                                last[key] = t
                                sky.append((t, sysid, int(prn), int(el), int(az), cno))
                    elif body.startswith("#76,"):                       # the TM-4
                        f = body.split(",")
                        if f[7] == "1":
                            lat = dm(f[1], 2) * (1 if f[2] == "N" else -1)
                            lon = dm(f[3], 3) * (1 if f[4] == "E" else -1)
                            pos.append((t, lat, lon, float(f[5])))
                            nsat.append((t, int(f[8])))
                            hdop.append((t, float(f[9])))
                    elif name == "tf_gnssdo":
                        m = re.match(r"latitude of position ([NS]), *([\d.]+)", body)
                        if m:
                            tf["lat"] = dm(m.group(2), 2) * (1 if m.group(1) == "N" else -1)
                        m = re.match(r"Longitude of position ([EW]), *([\d.]+)", body)
                        if m:
                            tf["lon"] = dm(m.group(2), 3) * (1 if m.group(1) == "E" else -1)
                        m = re.match(r"Number of satellites in use (\d+)", body)
                        if m:
                            nsat.append((t, int(m.group(1))))
                        m = re.match(r"Antenna altitude above/below mean sea level (-?[\d.]+) m", body)
                        if m and "lat" in tf and "lon" in tf:
                            pos.append((t, tf.pop("lat"), tf.pop("lon"), float(m.group(1)) + GEOID))
                    elif name == "zyt_samsung_bnc":
                        if re.search(r"PRN\s+El\s+AZ\s+CNO", body):
                            in_table, n_tr, t_tab = True, 0, t
                        elif "ELEV MASK" in body or "Command Complete" in body:
                            if in_table:
                                nsat.append((t_tab, n_tr))
                            in_table = False
                        elif in_table:
                            m = re.match(r"^\s*(\d+)\s+(\d+)\s+(\d+)\s+(\d+)(?=\s|$)", body)
                            if m and m.end() <= 20:
                                prn, el, az, cno = (int(v) for v in m.groups())
                                n_tr += 1
                                persec[int(t)].append(cno)
                                key = ("GP", prn)
                                if t - last.get(key, -1e9) >= KEEP_S:
                                    last[key] = t
                                    sky.append((t, "GP", prn, el, az, cno))
                        if "GPS:POS?" in body:
                            want_pos = True
                        elif want_pos and re.match(r"[NS],", body):
                            f = body.split(",")
                            lat = (float(f[1]) + float(f[2]) / 60 + float(f[3]) / 3600) * (1 if f[0] == "N" else -1)
                            lon = (float(f[5]) + float(f[6]) / 60 + float(f[7]) / 3600) * (1 if f[4] == "E" else -1)
                            pos.append((t, lat, lon, float(f[8])))
                            want_pos = False
                except (ValueError, IndexError):
                    continue
    top4 = sorted((s, float(np.mean(sorted(v)[-4:]))) for s, v in persec.items() if len(v) >= 4)
    return dict(pos=pos, nsat=nsat, hdop=hdop, sky=sky, top4=top4)


def when(t):
    return [dt.datetime.fromtimestamp(float(x), PST) for x in np.atleast_1d(t)]


def minute_means(pairs, step=60):
    """Means over step seconds (a minute by default), at each step's middle."""
    if not pairs:
        return np.array([]), np.array([])
    a = np.array(pairs, dtype=float)
    k = np.floor(a[:, 0] / step)
    u, inv = np.unique(k, return_inverse=True)
    return u * step + step / 2, np.bincount(inv, a[:, 1]) / np.bincount(inv)


def shade_nights(ax, t0, t1):
    """Grey bands from sunset to sunrise at Claremont in December (16:45-06:50 PST), roughly."""
    day = 86400
    d0 = math.floor((t0 + PST_OFFSET) / day) - 1
    for d in range(d0, d0 + int((t1 - t0) / day) + 3):
        a = d * day - PST_OFFSET + (16 * 3600 + 45 * 60)          # 16:45 PST
        b = a + (14 * 3600 + 5 * 60)                               # to 06:50 PST
        if b > t0 and a < t1:
            ax.axvspan(when([max(a, t0)])[0], when([min(b, t1)])[0], color="#efeee9", lw=0, zorder=0)


def enu(lat, lon, lat0, lon0):
    phi = math.radians(lat0)
    mlat = 111132.92 - 559.82 * math.cos(2 * phi) + 1.175 * math.cos(4 * phi)
    mlon = 111412.84 * math.cos(phi) - 93.5 * math.cos(3 * phi)
    return (np.asarray(lon) - lon0) * mlon, (np.asarray(lat) - lat0) * mlat


def grid(ax):
    ax.grid(True, color=GRID, lw=0.7)
    ax.set_axisbelow(True)


def hourly(t, cols):
    """Means of each clock hour with at least half the receiver's usual fixes an hour (the TF's
    come every ~40 s, the others' every second): (n_hours, len(cols))."""
    hk = np.floor(np.asarray(t) / 3600)
    u, cnt = np.unique(hk, return_counts=True)
    min_fixes = max(5, 0.5 * np.median(cnt))
    out = []
    for hh in u:
        s = hk == hh
        if s.sum() >= min_fixes:
            out.append([float(np.mean(c[s])) for c in cols])
    return np.array(out).reshape(-1, len(cols))


def fig_positions(D):
    """Each receiver's mean antenna position, with the standard error of that mean.

    Fixes come once a second, but their errors wander over minutes to hours (multipath, the
    satellites' geometry), so they are far from independent: sigma/sqrt(N) over ~10^5 fixes would
    give millimetres and mean nothing.  The standard error here comes from the scatter of the
    hourly means: cov(hourly means) / n_hours.  Consecutive hours are still somewhat alike, so
    even this is, if anything, on the small side."""
    z = np.array(D["zyt_samsung_bnc"]["pos"])
    lat0, lon0, h0 = np.median(z[:, 1]), np.median(z[:, 2]), np.median(z[:, 3])
    fig, (ax, axh) = plt.subplots(1, 2, figsize=(13.5, 7.6), gridspec_kw=dict(width_ratios=[1.1, 1]))
    rows, H, lim, allh = [], [], 1.0, []
    for name, ch, lab, col in UNITS:
        p = np.array(D[name]["pos"])
        if len(p) == 0:
            continue
        e, n = enu(p[:, 1], p[:, 2], lat0, lon0)
        h = p[:, 3]
        if name == "zyt_samsung_bnc":
            ax.plot([0], [0], "+", color=INK, ms=13, mew=1.8, zorder=5, label="12  ZYT-Samsung: its fixed survey (origin)")
            rows.append((ch, lab, col, 0.0, 0.0, 0.0, 0.0, float(np.median(h)), 0.0, len(p), 0, 0.0))
            H.append((ch, lab, col, np.array([np.median(h)]), float(np.median(h)), 0.0))
            continue
        hm = hourly(p[:, 0], (e, n, h))
        nh = len(hm)
        me, mn, mh = (float(np.mean(hm[:, i])) for i in range(3))
        C = np.cov(hm[:, :2].T) / nh                              # the mean's covariance
        w, v = np.linalg.eigh(C)
        ang = math.degrees(math.atan2(v[1, 1], v[0, 1]))
        se_e, se_n = math.sqrt(C[0, 0]), math.sqrt(C[1, 1])
        se_h = float(np.std(hm[:, 2], ddof=1) / math.sqrt(nh))
        ax.plot(hm[:, 0], hm[:, 1], "o", ms=2.6, color=col, alpha=0.35, mew=0, zorder=2)
        ax.add_patch(Ellipse((me, mn), 2 * math.sqrt(w[1]), 2 * math.sqrt(w[0]), angle=ang,
                             fc=col, alpha=0.22, ec="none", zorder=3))
        ax.add_patch(Ellipse((me, mn), 2 * math.sqrt(w[1]), 2 * math.sqrt(w[0]), angle=ang,
                             fill=False, ec=col, lw=1.8, zorder=4))
        ax.plot(me, mn, "o", ms=4.5, color=col, mec="#fcfcfb", mew=1.0, zorder=5,
                label="%s  %+.2f E, %+.2f N  (±%.2f, ±%.2f m; %d h)" % (chlab(ch, lab), me, mn, se_e, se_n, nh))
        lim = max(lim, abs(me) + 2 * se_e, abs(mn) + 2 * se_n)
        allh.append(hm[:, :2])
        rows.append((ch, lab, col, me, mn, se_e, se_n, mh, se_h, len(p), nh,
                     float(np.sqrt(np.mean(np.var(np.c_[e, n], axis=0))))))
        H.append((ch, lab, col, hm[:, 2], mh, se_h))
    lim = max(2.0, math.ceil(lim * 2) / 2 + 0.5)          # the means and their errors, not every hour
    allh = np.vstack(allh)
    out = int((np.abs(allh) > lim).any(axis=1).sum())
    ax.set_aspect("equal")
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2, fontsize=7.3, handletextpad=0.3,
              columnspacing=1.2, frameon=False,
              title="mean position (± its standard error east, north; hours of fixes)", title_fontsize=7.5)
    ax.axhline(0, color=GRID, lw=0.8, zorder=0)
    ax.axvline(0, color=GRID, lw=0.8, zorder=0)
    grid(ax)
    ax.set_xlabel("east of the ZYT-Samsung's surveyed position (m)")
    ax.set_ylabel("north (m)")
    ax.set_title("Where each receiver puts its antenna.  Small dots: hourly means.  Ellipse: one standard error\n"
                 "of the mean position, from the scatter of the hourly means (not of the 1 s fixes, which are\n"
                 "correlated over hours).  The antennas are 10-60 cm apart on one 1.2 x 0.9 m sheet, so the spread\n"
                 "of the means is the receivers' own error.  The TM-4's fixes stop at 01:39 PST Dec 11 (Static).\n"
                 "%d of the %d hourly means fall outside this view." % (out, len(allh)),
                 loc="left", fontsize=9)
    # heights: hourly means (dots), the mean and its standard error
    for i, (ch, lab, col, hh, mh, se) in enumerate(H):
        if se > 0:
            jit = (np.arange(len(hh)) % 5 - 2) * 0.05
            axh.plot(i + 0.22 + jit, hh, "o", ms=2.6, color=col, alpha=0.5, mew=0)
            axh.errorbar([i], [mh], yerr=[[se], [se]], fmt="o", color=col, ms=6, capsize=4, lw=1.6)
        else:
            axh.plot([i], [mh], "+", color=INK, ms=13, mew=1.8)
    axh.set_xticks(range(len(H)))
    axh.set_xticklabels(["%s\n%.1f%s m" % (chlab(r[0], r[1].split(" (")[0]), r[4],
                                             (" ± %.2f" if r[5] < 0.1 else " ± %.1f") % r[5] if r[5] > 0 else "")
                         for r in H],
                        rotation=40, ha="right", fontsize=7.3)
    axh.set_xlim(-0.9, len(H) - 0.4)
    grid(axh)
    axh.set_ylabel("height above the WGS84 ellipsoid (m)")
    axh.set_title("Height: mean ± its standard error (from the hourly means),\nand the hourly means (dots).  "
                  "TF: MSL with the u-blox units'\n-32.1 m geoid separation added; TM4313, TM-4, ZYT-Samsung and the\n"
                  "LB Mini as reported.", loc="left", fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "fig6_positions.png"), dpi=130, bbox_inches="tight")
    plt.close(fig)
    return rows, (lat0, lon0, h0)


CNO = LinearSegmentedColormap.from_list("cno", ["#dbe8f7", "#8fb6e6", "#2a78d6", "#123e78"])
RESID = LinearSegmentedColormap.from_list("resid", ["#eb6834", "#f3c3a8", "#ecebe6", "#a9c6ec", "#2a78d6"])


def polar(ax):
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    ax.set_rlim(0, 90)
    ax.set_rticks([30, 60, 90])
    ax.set_yticklabels(["60°", "30°", "0°"], fontsize=6.5, color=MUTED)
    ax.set_xticks(np.radians([0, 90, 180, 270]))
    ax.set_xticklabels(["N", "E", "S", "W"], fontsize=8)
    ax.grid(True, color=GRID, lw=0.6)


def chlab(ch, lab):
    return lab if ch == 0 else "%d  %s" % (ch, lab)


def label_of(name):
    return next(chlab(ch, lab) for n, ch, lab, _ in UNITS if n == name).replace(" (its fixed survey)", "").replace(
        " (no channel; from 23:37 PST Dec 10)", "")


def fig_sky(D):
    fig, axs = plt.subplots(2, 4, figsize=(17, 9.4), subplot_kw=dict(projection="polar"),
                            gridspec_kw=dict(wspace=0.45, hspace=0.42))
    axs = axs.ravel()
    sc = None
    for ax, name in zip(axs, SKY_UNITS):
        s = D[name]["sky"]
        polar(ax)
        if not s:
            continue
        a = np.array([(r[3], r[4], r[5]) for r in s], dtype=float)
        o = np.argsort(a[:, 2])
        sc = ax.scatter(np.radians(a[o, 1]), 90 - a[o, 0], c=a[o, 2], s=2.2, cmap=CNO, vmin=15, vmax=50,
                        lw=0)
        systems = sorted({r[1] for r in s})
        ax.set_title("%s: %s,\n%s%s;\n%s, %d satellites" % (label_of(name), RECEIVER[name], ANTENNA[name],
                     " (from 23:37 PST)" if name == "lbmini" else "", "+".join(
            {"GP": "GPS", "BD": "BeiDou", "GB": "BeiDou", "GL": "GLONASS", "GA": "Galileo", "SB": "SBAS",
             "QZ": "QZSS"}.get(x, x)
            for x in systems), len({(r[1], r[2]) for r in s})), fontsize=8.5, pad=12)
    # the last panel: elevation against C/N0, each receiver's median
    axs[6].remove()
    axs[7].remove()
    ax = fig.add_subplot(2, 4, 7)
    for name, col in zip(SKY_UNITS, SKY_COL):
        s = D[name]["sky"]
        if not s:
            continue
        a = np.array([(r[3], r[5]) for r in s], dtype=float)
        e = np.arange(0, 91, 5)
        med = [np.median(a[(a[:, 0] >= lo) & (a[:, 0] < lo + 5), 1]) if np.sum((a[:, 0] >= lo) & (a[:, 0] < lo + 5)) > 20
               else np.nan for lo in e]
        ax.plot(e + 2.5, med, color=col, lw=2, label=label_of(name))
    grid(ax)
    ax.set_xlabel("elevation (°)")
    ax.set_ylabel("median C/N0 (dB-Hz)")
    ax.set_xlim(0, 90)
    devplot.ordered_legend(ax, 20, loc="lower right", fontsize=7)
    ax.set_title("C/N0 against elevation, each receiver\n(antennas differ, and each receiver reports C/N0 its own way)")
    if sc is not None:
        cax = fig.add_axes([0.14, 0.045, 0.36, 0.013])
        cb = fig.colorbar(sc, cax=cax, orientation="horizontal")
        cb.set_label("C/N0 (dB-Hz)")
    t0 = min(r[0] for n in SKY_UNITS for r in D[n]["sky"])
    t1 = max(r[0] for n in SKY_UNITS for r in D[n]["sky"])
    fig.suptitle("The sky over the Parsons roof, %s to %s PST: every tracked satellite's track, "
                 "one point per 30 s, coloured by C/N0.\nCentre = overhead; rings at 60° and 30° "
                 "elevation.  Each receiver has its own antenna (named above each panel), under a cardboard box.\nThe empty region to the north is "
                 "normal at 34° N: GPS orbits are inclined 55°, so no GPS satellite passes there." % (
                     when(t0)[0].strftime("%b %d %H:%M"), when(t1)[0].strftime("%b %d %H:%M")),
                 x=0.02, y=0.995, ha="left", fontsize=9.5)
    fig.subplots_adjust(top=0.86, bottom=0.11)
    fig.savefig(os.path.join(HERE, "fig7_sky.png"), dpi=130, bbox_inches="tight")
    plt.close(fig)


def fig_residual(D):
    """C/N0 minus each receiver's own C/N0-against-elevation curve, pooled and binned on the sky:
    where a satellite is weaker than its elevation predicts, something is in the way."""
    AZ, EL = 15, 10
    tot = np.zeros((90 // EL, 360 // AZ))
    cnt = np.zeros_like(tot)
    per = {}
    for name in SKY_UNITS:
        s = D[name]["sky"]
        if not s:
            continue
        a = np.array([(r[3], r[4], r[5]) for r in s], dtype=float)
        e = np.arange(0, 91, 5)
        med = np.array([np.median(a[(a[:, 0] >= lo) & (a[:, 0] < lo + 5), 2])
                        if np.sum((a[:, 0] >= lo) & (a[:, 0] < lo + 5)) > 20 else np.nan for lo in e])
        ok = ~np.isnan(med)
        fit = np.interp(a[:, 0], e[ok] + 2.5, med[ok])
        r = a[:, 2] - fit
        ie = np.clip((a[:, 0] // EL).astype(int), 0, tot.shape[0] - 1)
        ia = ((a[:, 1] % 360) // AZ).astype(int)
        np.add.at(tot, (ie, ia), r)
        np.add.at(cnt, (ie, ia), 1)
        per[name] = (a, r)
    mean = np.where(cnt >= 15, tot / np.maximum(cnt, 1), np.nan)
    fig = plt.figure(figsize=(12.4, 5.4))
    ax = fig.add_subplot(1, 2, 1, projection="polar")
    polar(ax)
    th = np.radians(np.arange(0, 361, AZ))
    rr = 90 - np.arange(0, 91, EL)
    pc = ax.pcolormesh(th, rr, np.ma.masked_invalid(mean), cmap=RESID, norm=TwoSlopeNorm(0, -6, 6),
                       shading="flat")
    cb = fig.colorbar(pc, ax=ax, shrink=0.7, pad=0.1)
    cb.set_label("C/N0 against the receiver's own curve (dB)")
    ax.set_title("Weaker (orange) or stronger (blue) than the elevation predicts,\nall %d receivers "
                 "pooled, in 15° x 10° cells (empty: no satellite went there)" % len(per), fontsize=8.5, pad=12)
    ax2 = fig.add_subplot(1, 2, 2)
    for name, col in zip(SKY_UNITS, SKY_COL):
        if name not in per:
            continue
        a, r = per[name]
        low = a[:, 0] < 30
        b = np.arange(0, 361, 30)
        m = [np.mean(r[low & (a[:, 1] >= lo) & (a[:, 1] < lo + 30)]) if np.sum(low & (a[:, 1] >= lo) & (a[:, 1] < lo + 30)) > 10
             else np.nan for lo in b[:-1]]
        ax2.plot(b[:-1] + 15, m, "o-", color=col, lw=1.4, ms=4, label=label_of(name))
    ax2.axhline(0, color=MUTED, lw=0.8)
    grid(ax2)
    ax2.set_xticks(range(0, 361, 45))
    ax2.set_xticklabels(["N", "NE", "E", "SE", "S", "SW", "W", "NW", "N"])
    ax2.set_xlabel("azimuth")
    ax2.set_ylabel("mean C/N0 against its curve (dB)")
    ax2.set_title("Below 30° elevation, by azimuth, each receiver: an obstruction shows in every\n"
                  "receiver at the same azimuth; one receiver alone points at its own antenna")
    ax2.legend(fontsize=7.5, loc="center left", bbox_to_anchor=(1.01, 0.5))
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "fig8_sky_residual.png"), dpi=130, bbox_inches="tight")
    plt.close(fig)


def fig_time(D):
    fig, axs = plt.subplots(3, 1, figsize=(12, 8.4), sharex=True)
    span = [np.inf, -np.inf]
    for name, ch, lab, col in UNITS:
        d = D[name]
        lw = 1.1
        t, v = minute_means(d["nsat"], 600)
        if len(t):
            axs[0].plot(when(t), v, color=col, lw=lw, label=chlab(ch, lab.replace(" (its fixed survey)", "")))
            span[0], span[1] = min(span[0], t[0]), max(span[1], t[-1])
        t, v = minute_means(d["hdop"], 600)
        if len(t):
            axs[1].plot(when(t), v, color=col, lw=lw)
        t, v = minute_means(d["top4"], 600)
        if len(t):
            axs[2].plot(when(t), v, color=col, lw=lw)
    axs[0].set_ylabel("satellites used\n(ZYT-Samsung: tracked)")
    axs[1].set_ylabel("HDOP")
    axs[1].set_yscale("log")
    axs[1].set_yticks([0.5, 0.7, 1, 2, 3, 5])
    axs[1].set_yticklabels(["0.5", "0.7", "1", "2", "3", "5"])
    axs[1].minorticks_off()
    axs[2].set_ylabel("mean C/N0 of the\n4 strongest (dB-Hz)")
    axs[0].legend(ncol=4, fontsize=7, loc="lower left", bbox_to_anchor=(0, 1.02))
    for ax in axs:
        grid(ax)
        shade_nights(ax, *span)
        ax.axvline(when(TM4_CHANGE)[0], color=MUTED, lw=0.8, ls="--")
    axs[2].xaxis.set_major_formatter(mdates.DateFormatter("%b %d %H:%M", tz=PST))
    axs[2].set_xlabel("PST.  Dashed: the TM-4 set to Auto Survey (22:53 PST Dec 10).  Its trace ends at 01:39 PST Dec 11:\n"
                      "survey done, Static by itself, its fix rows frozen from then.  Ten-minute means; "
                      "grey: night (16:45-06:50 PST).")
    fig.suptitle("What each receiver reports over the run (the TM-4: Dynamic mode until the dashed line)",
                 x=0.02, y=0.985, ha="left", fontsize=10.5)
    fig.tight_layout(rect=(0, 0, 1, 0.985))
    fig.savefig(os.path.join(HERE, "fig9_gnss_time.png"), dpi=130, bbox_inches="tight")
    plt.close(fig)


def main():
    global RUN
    if len(sys.argv) > 1:
        RUN = sys.argv[1]
    names = [u[0] for u in UNITS]
    with multiprocessing.get_context("fork").Pool(len(names)) as pool:
        D = dict(zip(names, pool.map(parse, names)))
    te = run_end()
    for n in names:
        d = D[n]
        if te is not None:
            for k in ("pos", "sky", "nsat", "hdop", "top4"):
                d[k] = [r for r in d[k] if r[0] < te]
        print("%-22s positions %6d  sky samples %6d  nsat %6d  top4 %6d" % (
            n, len(d["pos"]), len(d["sky"]), len(d["nsat"]), len(d["top4"])))
    rows, origin = fig_positions(D)
    print("\norigin (ZYT-Samsung fixed survey): %.7f %.7f h %.2f m" % origin)
    print("mean position (of the hourly means) and its standard error (sd of the hourly means / sqrt(hours));")
    print("rms: the 1 s fixes' horizontal scatter about their mean")
    print("%-3s %-24s %8s %8s %8s %8s %8s %6s %6s %6s" % ("ch", "unit", "E m", "N m", "se E", "se N", "h m", "se h",
                                                       "hours", "rms m"))
    for ch, lab, col, me, mn, a, b, hm, hs, npts, nh, rms in rows:
        print("%-3s %-24s %8.2f %8.2f %8.2f %8.2f %8.2f %6.2f %6d %6.2f" % (ch or "-", lab[:24], me, mn, a, b, hm, hs,
                                                                         nh, rms))
    fig_sky(D)
    fig_residual(D)
    fig_time(D)


if __name__ == "__main__":
    main()
