#!/usr/bin/env python3
"""Rev B's second night: gateware/board/night2_revb.sh, from 2026-11-24 21:40Z.

    python3 night2.py [NIGHT_DIR]     # -> night2.json and a summary; then plot_night2.py

NIGHT_DIR defaults to gateware/board/night2_20261124T2140Z, the PYNQ's ~/gpsdo-dmtd/night2
copied here.  The bench (2026-11-24, after the rewiring):

    1, 2, 10, 11   the 8-way splitter, ports 1, 2, 6, 5 (10 and 11 swapped from night 1).
                   One polarity: these are the board's floor.
    6              the splitter's port 8, from the other half of its ports, which are inverted:
                   it times the source's falling edge, through the splitter's inverting stage.
    4, 9           the top and bottom 33120A, locked to splitter ports 3 and 4
    13             HO, the board's own 10 MHz (from its TCXO)

The schedule: every 5 min, 20 s of every transition on all eight units; once an hour,
300 s on 1, 2, 10, 11 instead.  The heater fully on from +6 h to +8 h and from +10 h to
+12 h (events.txt has the times it really switched).

Per recording, with floor_compare's estimators (as revb_night.py): each pair's rms per
transition, its mean phase, OADEV in 10 ms bins and TDEV.  Over the night: the means on a
300 s grid for long tau (before the first heater step, after the last, and the whole night
less the fitted ps/K), each pair's phase against the board's mean temperature across each
heater step, the TCXO against the splitter, unit 6's
beat count, and the bench log (night2_host.csv).
"""
import calendar, csv, glob, json, os, re, sys, time
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "revb_night1"))
import revb_night as RN             # noqa: E402  (floor_compare, xcheck, at(), temps())
FC, X = RN.FC, RN.X
BOARD = os.path.join(HERE, "..", "..", "gateware", "board")
NIGHT = os.path.join(BOARD, "night2_20261124T2140Z")
HOST = os.path.join(BOARD, "night2_host.csv")

SAME = ((2, 1), (11, 10), (10, 1), (11, 1), (10, 2), (11, 2))     # one polarity: the floor
CROSS = ((6, 1), (6, 2), (6, 10), (6, 11))                         # unit 6: the inverted half
GEN = ((4, 1), (9, 1))                                             # the 33120As
# The long run from 2026-11-28 ~15:20Z: port 8 moved from unit 6 to unit 8, and the bottom
# 33120A from unit 9 to unit 7 (longrun.py).  Night 2's recordings have neither unit.
CROSS += ((8, 1), (8, 2), (8, 10), (8, 11))
GEN += ((7, 1),)
# From 2026-11-30 18:44Z (longrun.py): the splitter's ports 6, 5, 2, 1 on units 3, 5, 7, 9,
# port 8 on unit 12, the top 33120A on 6, the bottom one on 8.  SAME2 pairs the same PORTS as
# SAME did (2-1 was ports 2-6, now 7-3; 11-10 ports 5-1, now 5-9; ...), on other channels.
SAME2 = ((7, 3), (5, 9), (9, 3), (5, 3), (9, 7), (5, 7))   # only one() uses it: night 2 has none
CROSS += ((12, 3), (12, 5), (12, 7), (12, 9))
GEN += ((6, 3), (8, 3))
LONG_SETS = ([1, 2, 10, 11], [3, 5, 7, 9])         # the hourly continuous 300 s recordings
SHORT_TAUS = (0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 4.0)
LONG_TAUS = (0.01, 0.1, 1.0, 2.0, 5.0, 10.0, 20.0, 50.0, 100.0)
FULL = 0.95        # a unit with fewer updates than this share of the most is not driven


def key(a, b):
    return "%d-%d" % (a, b)


def pair(U, a, b, taus, tmax=None, curves=False):
    x_ps, host = X.pair_series(U[a], U[b])
    rate = 1.0 / np.median(np.diff(host) / 1e9)
    x = x_ps * 1e-12
    n = np.arange(len(x))
    xd = x - np.polyval(np.polyfit(n, x, 1), n)
    xb, rb = FC.binned(xd, rate)
    ta, da = FC.adev(xb, rb, tmax=tmax, kind="oadev")
    tt, dt_ = FC.adev(xd, rate, tmax=tmax, kind="tdev")
    out = dict(mean_ps=float(np.mean(x_ps)), rms_ps=float(np.std(xd) * 1e12), n=len(x),
               adev={str(s): RN.at(ta, da, s) for s in taus},
               tdev_ps={str(s): (lambda v: None if v is None else v * 1e12)(RN.at(tt, dt_, s))
                        for s in taus})
    if curves:
        out["adev_curve"] = [list(map(float, ta)), list(map(float, da))]
        out["tdev_curve"] = [list(map(float, tt)), list(map(float, dt_))]
    return out


def odd_share(rows):
    """The share of beat-to-beat timestamp steps that are an odd number of helper cycles.
    A source whose alternate cycles arrive early and late by more than ~6 ps locks every
    transition to one parity of input cycle, and the helper gains one cycle a beat: then
    every step is odd (1.00).  A clean source gives a share set by the beat period's
    fraction and the jitter, here 0.3-0.7."""
    d = np.diff(rows[:, 2].astype(np.int64))
    d = d[d > 4000]                  # one step a beat (a chattering unit has short ones)
    return float(np.mean(d % 2)) if len(d) else None


def one_night1(fn):
    """Night 1 (gateware/board/night_20261124T0711Z): the same-polarity pairs' mean and rms."""
    z = np.load(fn)
    h = float(z["helper_hz"][0])
    U = {u: X.unit(z, "unit%d" % u, h, force=True) for u in (1, 2, 10, 11)}
    out = dict(t=RN.utc_of(fn), pairs={})
    for a, b in SAME:
        x_ps, _ = X.pair_series(U[a], U[b])
        n = np.arange(len(x_ps))
        xd = x_ps - np.polyval(np.polyfit(n, x_ps, 1), n)
        out["pairs"][key(a, b)] = dict(mean_ps=float(np.mean(x_ps)), rms_ps=float(np.std(xd)))
    out["odd"] = {u: odd_share(z["unit%d" % u]) for u in (1, 2, 4, 9, 10, 11, 13)
                  if "unit%d" % u in z.files}
    return out


def one(fn):
    z = np.load(fn)
    h = float(z["helper_hz"][0])
    units = [int(k[4:]) for k in z.files if re.fullmatch(r"unit\d+", k)]
    counts = {u: int(len(z["unit%d" % u])) for u in units}
    top = float(np.median(list(counts.values())))     # not max: unit 4 chatters (1.1-1.2/beat)
    out = dict(file=os.path.basename(fn), t=RN.utc_of(fn), long=sorted(units) in LONG_SETS,
               helper=h, counts=counts, pairs={},
               odd={u: odd_share(z["unit%d" % u]) for u in units if counts[u] > 1000})
    U = {}
    for u in units:
        if counts[u] >= FULL * top or (u == 4 and counts[u] > 1000):   # unit 4 chatters
            try:
                U[u] = X.unit(z, "unit%d" % u, h, force=True)
            except Exception as e:
                print(fn, u, e, file=sys.stderr)
    if 1 in U and 13 in U:            # splitter minus the board's TCXO, ppb
        out["splitter_minus_tcxo_ppb"] = (h / U[13]["P"] - h / U[1]["P"]) * 100.0
    taus, tmax = (LONG_TAUS, None) if out["long"] else (SHORT_TAUS, None)
    if out["long"]:
        tmax = 300.0 / 3.0
    for a, b in SAME + SAME2 + CROSS + GEN:
        if a in U and b in U:
            out["pairs"][key(a, b)] = pair(U, a, b, taus, tmax, curves=out["long"])
    return out


def events(night):
    on, off = [], []
    for line in open(os.path.join(night, "events.txt")):
        m = re.match(r"(\S+Z) heater (on|off)", line)
        if m:
            t = calendar.timegm(time.strptime(m.group(1), "%Y-%m-%dT%H:%M:%SZ"))
            (on if m.group(2) == "on" else off).append(t)
    spans = []
    for t in on:
        later = [u for u in off if u > t]
        spans.append((t, later[0] if later else None))
    return spans


def host_log():
    rows = []
    with open(HOST) as f:
        for r in csv.DictReader(f):
            try:
                rows.append([float(r["unix"]), float(r["pynq_A"]), float(r["heater_V"]),
                             float(r["heater_A"]), float(r["v3v3_a_mean_V"]),
                             float(r["v3v3_a_pkpk_V"])])
            except ValueError:
                pass
    return np.array(rows)


def heated(t, spans, settle=0.0):
    return any(a + settle <= t < (b if b else 1e12) for a, b in spans)


def med(rows, field, s):
    v = [r[field][s] for r in rows if r[field].get(s) is not None]
    return float(np.median(v)) if v else None


def main():
    night = sys.argv[1] if len(sys.argv) > 1 else NIGHT
    start = int(open(os.path.join(night, "start_epoch")).read())
    files = [f for f in sorted(glob.glob(os.path.join(night, "beats_*.npz")))
             if RN.utc_of(f) >= start]
    n1 = sorted(glob.glob(os.path.join(BOARD, "night_20261124T0711Z", "beats_*.npz")))
    with Pool(min(16, os.cpu_count() or 4)) as pool:
        rec = sorted(pool.map(one, files), key=lambda r: r["t"])
        night1 = sorted(pool.map(one_night1, n1), key=lambda r: r["t"]) if n1 else []
    spans = events(night)
    T = RN.temps(night)
    tboard = lambda t: np.interp(t, T[:, 0], T[:, 1:].mean(axis=1))
    first_on = spans[0][0] if spans else 1e12
    res = dict(night=os.path.basename(os.path.normpath(night)), start=start,
               last=rec[-1]["t"], heater_spans=spans, files=len(rec),
               temps=dict(t=T[:, 0].tolist(), mean=T[:, 1:].mean(axis=1).tolist(),
                          each=T[:, 1:].T.tolist()),
               records=[dict(t=r["t"], long=r["long"], counts=r["counts"], odd=r["odd"],
                             tcxo=r.get("splitter_minus_tcxo_ppb"),
                             heat=heated(r["t"], spans),
                             pairs={k: dict(mean_ps=p["mean_ps"], rms_ps=p["rms_ps"])
                                    for k, p in r["pairs"].items()}) for r in rec],
               night1=night1)
    # 300 s recordings' full curves, heater off: median over recordings, pair by pair
    res["long_curves"] = {}
    for a, b in SAME:
        kk = key(a, b)
        cs = [r["pairs"][kk] for r in rec if r["long"] and kk in r["pairs"]
              and not heated(r["t"], spans)]
        if cs:
            res["long_curves"][kk] = {
                kind: [cs[0][kind][0], np.median([c[kind][1] for c in cs
                                                  if len(c[kind][1]) == len(cs[0][kind][1])],
                                                 axis=0).tolist()]
                for kind in ("adev_curve", "tdev_curve")}

    # short tau (20 s recordings) and 1-100 s (300 s recordings), heater off and on apart
    res["short"], res["long_rec"] = {}, {}
    for kk in [key(*p) for p in SAME + CROSS + GEN]:
        for name, longrec, taus in (("short", False, SHORT_TAUS), ("long_rec", True, LONG_TAUS)):
            for state in ("off", "on"):
                rows = [r["pairs"][kk] for r in rec if r["long"] == longrec and kk in r["pairs"]
                        and heated(r["t"], spans) == (state == "on")]
                if not rows:
                    continue
                res[name].setdefault(kk, {})[state] = dict(
                    n=len(rows), rms_ps=float(np.median([q["rms_ps"] for q in rows])),
                    adev={str(s): med(rows, "adev", str(s)) for s in taus},
                    tdev_ps={str(s): med(rows, "tdev_ps", str(s)) for s in taus},
                    adev_each=[[q["adev"][str(s)] for s in taus] for q in rows])

    # long tau: every recording's mean phase on a 300 s grid, in three ways --
    #   long_tau        before the first heater step (6 h, nothing touched)
    #   long_tau_after  from 90 min after the last step to the end (the quiet tail)
    #   long_tau_tcorr  the whole night, less each pair's fitted ps/K times the board's mean
    #                   temperature: what the floor would be with the board's tempco removed
    last_off = max((b for a, b in spans if b), default=None)
    tail_from = last_off + 5400 if last_off else 1e12

    def tdev_grid(rows):
        t = np.array([q[0] for q in rows], float)
        m = np.array([q[1] for q in rows])
        grid = np.arange(t[0], t[-1], 300.0)
        x = np.interp(grid, t, m) * 1e-12
        ta, da = FC.adev(x, 1 / 300.0, tmax=len(x) * 300.0 / 3.0)
        tq, dq = FC.adev(x, 1 / 300.0, tmax=len(x) * 300.0 / 3.0, kind="tdev")
        return dict(hours=(t[-1] - t[0]) / 3600, adev=[ta.tolist(), da.tolist()],
                    tdev=[tq.tolist(), dq.tolist()])
    res["long_tau"], res["long_tau_after"], res["long_tau_tcorr"] = {}, {}, {}
    for a, b in SAME:
        kk = key(a, b)
        allr = [(r["t"], r["pairs"][kk]["mean_ps"]) for r in rec if kk in r["pairs"]]
        res["long_tau"][kk] = tdev_grid([q for q in allr if q[0] < first_on])
        tail = [q for q in allr if q[0] >= tail_from]
        if len(tail) > 12:
            res["long_tau_after"][kk] = tdev_grid(tail)
        t = np.array([q[0] for q in allr]); m = np.array([q[1] for q in allr])
        Tb = tboard(t)
        k, c = np.polyfit(Tb, m, 1)
        res["long_tau_tcorr"][kk] = dict(tdev_grid(list(zip(t, m - k * (Tb - Tb.mean())))),
                                         ps_per_K=float(k))

    # each heater step: phase against the board's mean temperature, 20 s recordings.
    # before: the 45 min before switching on; hot: the last 45 min on; after: 30-90 min after.
    res["steps"] = []
    for a0, b0 in spans:
        b0 = b0 or rec[-1]["t"]
        win = lambda lo, hi: [r for r in rec if lo <= r["t"] < hi and not r["long"]]
        before, hot = win(a0 - 2700, a0), win(b0 - 2700, b0)
        after = win(b0 + 1800, b0 + 5400)
        st = {}
        for a, b in SAME + CROSS + GEN:
            kk = key(a, b)
            def mean_of(rs):
                v = [(r["pairs"][kk]["mean_ps"], tboard(r["t"])) for r in rs if kk in r["pairs"]]
                return (np.mean([q[0] for q in v]), np.mean([q[1] for q in v]), len(v)) if v else None
            s0, s1, s2 = mean_of(before), mean_of(hot), mean_of(after)
            if s0 and s1:
                st[kk] = dict(
                    on_dphase_ps=float(s1[0] - s0[0]), on_dT=float(s1[1] - s0[1]),
                    on_ps_per_K=float((s1[0] - s0[0]) / (s1[1] - s0[1])),
                    off_dphase_ps=None if not s2 else float(s2[0] - s1[0]),
                    off_dT=None if not s2 else float(s2[1] - s1[1]),
                    off_ps_per_K=None if not s2 else float((s2[0] - s1[0]) / (s2[1] - s1[1])))
        res["steps"].append(dict(on=a0, off=b0, pairs=st))
    res["step"] = res["steps"][0]["pairs"] if res["steps"] else {}

    H = host_log()
    if len(H):
        hon = np.array([heated(t, spans, settle=600) for t in H[:, 0]])
        hoff = np.array([not heated(t, spans) for t in H[:, 0]])
        res["host"] = dict(
            t=H[:, 0].tolist(), pynq_A=H[:, 1].tolist(), heater_A=H[:, 3].tolist(),
            v3v3=H[:, 4].tolist(),
            heater_on=dict(A=float(np.median(H[hon, 3])), V=float(np.median(H[hon, 2])),
                           v3v3=float(np.median(H[hon, 4])), pynq_A=float(np.median(H[hon, 1]))),
            heater_off=dict(A=float(np.median(H[hoff, 3])), v3v3=float(np.median(H[hoff, 4])),
                            pynq_A=float(np.median(H[hoff, 1]))))
    json.dump(res, open(os.path.join(HERE, "night2.json"), "w"))

    # summary
    print("%s: %d recordings, %.1f h; heater %s" % (res["night"], len(rec), (rec[-1]["t"] - start) / 3600,
          ", ".join("%s-%s" % (time.strftime("%H:%MZ", time.gmtime(a)),
                               time.strftime("%H:%MZ", time.gmtime(b)) if b else "now") for a, b in spans)))
    print("\nper pair, 20 s recordings (heater off | on): rms/edge ps, TDEV 1 s ps, ADEV 1 s")
    for kk, d in res["short"].items():
        print("  %-5s " % kk + " | ".join("%5.2f %5.3f %.2e (n=%d)" % (
            s["rms_ps"], s["tdev_ps"]["1.0"] or np.nan, s["adev"]["1.0"] or np.nan, s["n"])
            for s in d.values()))
    print("\n300 s recordings, ADEV at " + " ".join("%g" % s for s in LONG_TAUS) + " s (heater off)")
    for kk, d in res["long_rec"].items():
        s = d.get("off") or d.get("on")
        print("  %-5s n=%d " % (kk, s["n"]) + " ".join("%.1e" % (s["adev"][str(t)] or np.nan) for t in LONG_TAUS))
    print("\nlong tau, before the heater (%.1f h): TDEV ps / ADEV" % next(iter(res["long_tau"].values()))["hours"])
    for kk, d in res["long_tau"].items():
        print("  %-5s " % kk + " ".join("%g:%.3f/%.1e" % (t, q * 1e12, a) for t, q, a in
                                       zip(d["tdev"][0], d["tdev"][1], d["adev"][1])))
    for i, stp in enumerate(res["steps"]):
        print("\nheater step %d (board mean): on dT, dphase, ps/K | off dT, dphase, ps/K" % (i + 1))
        for kk, d in stp["pairs"].items():
            print("  %-5s %+5.2f K %+7.2f ps %+6.2f | %s" % (kk, d["on_dT"], d["on_dphase_ps"], d["on_ps_per_K"],
                  "%+5.2f K %+7.2f ps %+6.2f" % (d["off_dT"], d["off_dphase_ps"], d["off_ps_per_K"])
                  if d["off_dT"] is not None else "-"))
    for name in ("long_tau_after", "long_tau_tcorr"):
        if res[name]:
            print("\n%s (%.1f h): TDEV ps" % (name, next(iter(res[name].values()))["hours"]))
            for kk, d in res[name].items():
                print("  %-5s " % kk + " ".join("%g:%.3f" % (t, q * 1e12) for t, q in zip(*d["tdev"]))
                      + ("  (%.2f ps/K removed)" % d["ps_per_K"] if "ps_per_K" in d else ""))
    tc = [(r["t"], r["tcxo"]) for r in res["records"] if r["tcxo"] is not None]
    print("\nsplitter - TCXO ppb: first %.2f, min %.2f, max %.2f, last %.2f"
          % (tc[0][1], min(q[1] for q in tc), max(q[1] for q in tc), tc[-1][1]))
    if "host" in res:
        print("bench: heater on %s ; off %s" % (res["host"]["heater_on"], res["host"]["heater_off"]))


if __name__ == "__main__":
    main()
