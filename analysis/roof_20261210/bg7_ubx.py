#!/usr/bin/env python3
"""The BG7TBL green+silver's u-blox 7, from its UBX (on since 2026-12-11 07:34Z, SETTINGS_TESTS.md).

The u-blox puts its 1 PPS on an edge of its own ~48 MHz clock, so each pulse is early or late by
up to half a tick (about 10 ns).  TIM-TP's qErr says by how much, a second ahead.  The BG7TBL's
processor steers its OCXO to that pulse, so this sawtooth is in the BG7's reference.  How fast the
sawtooth runs depends on the u-blox's own crystal (NAV-CLOCK clkD): when clkD is close to a whole
number of ticks per second, the sawtooth slows to minutes or hours (a "hanging bridge") and the
error no longer averages out within the loop.

    python3 bg7_ubx.py        # -> fig11_bg7_timtp.png, bg7_ubx.txt
"""
import calendar
import glob
import os
import struct
import sys
import time

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates                       # noqa: E402
import matplotlib.pyplot as plt                         # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import roof                                             # noqa: E402
import sky                                              # noqa: E402
import ubx_log                                          # noqa: E402


def load():
    S = glob.glob(os.path.join(roof.RUN, "serial_*"))[0]
    hours = sorted({os.path.basename(f).split("_")[-1][:11] for f in glob.glob(os.path.join(S, "bg7tbl_green_silver_2026*T*"))})
    hours = [h for h in hours if h >= "20261211T07"]          # UBX on from 07:34Z Dec 11
    tp, ck, hw, sv = [], [], [], []
    lost = 0
    for h in hours:
        fs = sorted(glob.glob(os.path.join(S, "bg7tbl_green_silver_%s.log*" % h)), key=lambda f: not f.endswith(".bz2"))
        buf, marks = ubx_log.stream(ubx_log.read_log(fs[0]))
        for f in ubx_log.frames(buf, marks):
            if f[0] == "lost":
                lost += f[1]
                continue
            ts, c, i, p = f
            t = sky.stamp(ts)
            if (c, i) == (0x0D, 0x01):
                tow, sub, q, wk, fl = struct.unpack_from("<IIiHB", p)
                tp.append((t, tow / 1e3, q / 1e3))                   # qErr in ns
            elif (c, i) == (0x01, 0x22):
                itow, b, d, ta, fa = struct.unpack_from("<IiiII", p)
                ck.append((t, b, d, ta, fa))
            elif (c, i) == (0x0A, 0x09):
                noise, agc = struct.unpack_from("<HH", p, 16)
                hw.append((t, noise, p[45]))
            elif (c, i) == (0x01, 0x30):
                n = p[4]
                used = [p[8 + 12 * j + 4] for j in range(n) if p[8 + 12 * j + 2] & 1]
                sv.append((t, len(used), np.mean(sorted(used)[-4:]) if len(used) >= 4 else np.nan))
    te = calendar.timegm(time.strptime(roof.RUN_END, "%Y-%m-%dT%H:%MZ"))        # the takedown after it is not the run
    return [np.array([r for r in x if r[0] < te], float) for x in (tp, ck, hw, sv)], lost


def main():
    (tp, ck, hw, sv), lost = load()
    span = np.ptp(tp[:, 2])                                       # ns: the sawtooth's measured span
    tick = 1e9 / 48e6                                             # the u-blox 7's 48 MHz clock
    # the sawtooth's speed: qErr's change per second, wrapped into +-tick/2
    dq = np.diff(tp[:, 2]); dt = np.diff(tp[:, 1])
    ok = (dt > 0.5) & (dt < 1.5)
    rate = (dq[ok] + tick / 2) % tick - tick / 2                    # ns per second
    trate = tp[1:, 0][ok]
    # from clkD: the expected rate is clkD modulo one tick, wrapped the same way
    pred = (ck[:, 2] + tick / 2) % tick - tick / 2
    # minute medians, and the sawtooth's period in each minute
    mins = np.floor(trate / 60) * 60
    um = np.unique(mins)
    mr = np.array([np.median(rate[mins == m]) for m in um])
    period = tick / np.maximum(np.abs(mr), 1e-3)
    out = ["BG7TBL green+silver UBX, %s to %s: %d TIM-TP, %d NAV-CLOCK, %d MON-HW, %d NAV-SVINFO; %d frames failed the checksum" % (
        time.strftime("%m-%d %H:%MZ", time.gmtime(tp[0, 0])), time.strftime("%m-%d %H:%MZ", time.gmtime(tp[-1, 0])),
        len(tp), len(ck), len(hw), len(sv), lost),
        "qErr span %.2f ns (a 48 MHz tick is %.2f ns)" % (span, tick),
        "clkD (the u-blox crystal) %.0f to %.0f ns/s; tAcc median %.0f ns" % (ck[:, 2].min(), ck[:, 2].max(), np.median(ck[:, 3])),
        "sawtooth period per minute: median %.0f s; longest %.0f s at %s; minutes with a period over 60 s: %d of %d" % (
            np.median(period), period.max(), time.strftime("%m-%d %H:%MZ", time.gmtime(um[np.argmax(period)])), int((period > 60).sum()), len(um)),
        "MON-HW: noise %d-%d, jamInd %d-%d" % (hw[:, 1].min(), hw[:, 1].max(), hw[:, 2].min(), hw[:, 2].max())]
    txt = "\n".join(out)
    print(txt)
    fn = os.path.join(HERE, "bg7_ubx.txt")
    old = open(fn).read() if os.path.exists(fn) else ""
    keep = old[old.find("\nDid the hanging bridges"):] if "\nDid the hanging bridges" in old else ""
    open(fn, "w").write(txt + "\n" + keep)                     # the by-hand check below is kept

    fig, axs = plt.subplots(4, 1, figsize=(11, 10.5), gridspec_kw=dict(height_ratios=[1.0, 1, 1, 0.8]))
    for a in axs[2:]:
        a.sharex(axs[1])
    for a in axs[1:3]:
        a.tick_params(labelbottom=False)
    W = sky.when
    ax = axs[0]
    # twenty minutes around the longest bridge: over the whole run the sawtooth is a solid band
    c = um[np.argmax(period)] + 30
    k = np.abs(tp[:, 0] - c) < 600
    ax.plot(W(tp[k, 0]), tp[k, 2], ".", ms=3, color=sky.SLOT[0])
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %-d %H:%M", tz=sky.PST))
    ax.set_ylabel("TIM-TP qErr (ns)")
    ax.set_title("The BG7TBL green+silver's u-blox 7: its 1 PPS error (TIM-TP qErr), a ±%.1f ns sawtooth from its 48 MHz clock, "
                 "a point a second.\nHere 20 minutes around the longest \"hanging bridge\" of the run" % (tick / 2), fontsize=9.5)
    ax = axs[1]
    ax.plot(W(um), period, "-", color=sky.SLOT[0], lw=1)
    ax.set_yscale("log")
    ax.axhline(60, color=sky.MUTED, lw=0.8, ls="--")
    ax.set_ylabel("sawtooth period (s)")
    ax.set_title("How long each sawtooth cycle takes, per minute.  Long periods: the PPS error crawls and does not average out", fontsize=9.5)
    ax = axs[2]
    ax.plot(W(ck[:, 0]), ck[:, 2], "-", color=sky.SLOT[1], lw=1)
    for k in range(int(ck[:, 2].min() // tick), int(ck[:, 2].max() // tick) + 2):
        if ck[:, 2].min() - 3 < k * tick < ck[:, 2].max() + 3:
            ax.axhline(k * tick, color=sky.MUTED, lw=0.6, ls="--")
            if k % 5 == 0:                                  # every line labelled crowds a long run
                ax.text(1.005, k * tick, "%d ticks/s" % k, transform=ax.get_yaxis_transform(), fontsize=7.5,
                        color=sky.MUTED, va="center")
    ax.set_ylabel("clkD (ns/s = ppb)")
    ax.set_title("NAV-CLOCK: the u-blox's own crystal against GPS (not the OCXO).  Dashed: a whole number of 48 MHz ticks a second, where the PPS error stands still", fontsize=9.5)
    ax = axs[3]
    ax.plot(W(hw[:, 0]), hw[:, 2], ".", ms=2, color=sky.SLOT[2], label="jamming indicator (MON-HW)")
    ax.plot(W(sv[:, 0]), sv[:, 1], ".", ms=2, color=sky.SLOT[3], label="satellites used (NAV-SVINFO)")
    ax.set_ylim(0, 1.3 * hw[:, 2].max())
    ax.legend(fontsize=8, loc="upper right", frameon=False, ncol=2, markerscale=3)
    ax.set_ylabel("count")
    for a in axs:
        sky.grid(a)
    axs[-1].xaxis.set_major_formatter(mdates.DateFormatter("%b %d %H:%M", tz=sky.PST))
    axs[-1].set_xlabel("PST, %s to %s" % (time.strftime("%b %d %H:%M", time.gmtime(tp[0, 0] - 8 * 3600)),
                                          time.strftime("%b %d %H:%M", time.gmtime(tp[-1, 0] - 8 * 3600))))
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "fig11_bg7_timtp.png"), dpi=130, bbox_inches="tight")


if __name__ == "__main__":
    main()
