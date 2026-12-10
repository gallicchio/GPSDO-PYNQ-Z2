#!/usr/bin/env python3
"""Rev B's long run as one record: night 2 (gateware/board/night2_revb.sh, from 2026-11-24
21:40Z, two heater steps) and the open-ended run that took over from it
(night3_revb.sh, from 2026-11-25 16:06Z, heater off), on the same bench.

    python3 longrun.py       # -> longrun.json (and longrun_cache.json); then plot_longrun.py

Each recording is analysed once, by night2.py's one() (rms per transition, mean phase, ADEV
and TDEV per pair, each unit's parity share, the TCXO against the splitter), and kept in
longrun_cache.json, so a rerun only reads what bell's night3_sync.sh has added since.

Over the whole run, from each recording's mean phase on a 300 s grid (gaps of a test or a
restart are bridged by interpolation, up to 20 min; longer gaps split the record):
    quiet      from 90 min after night 2's last heater step: the longest stretch with nothing
               touched (TOUCHED lists the times hands were at the bench)
    tcorr      the whole run, less each pair's fitted ps/K times the board's mean temperature
and per day: each pair's median rms per transition and ADEV(1 s), the parity shares, and,
for every unit recorded, how often it received every beat (channel reliability).

The cabling changed three times (night3_revb.sh's header): 2026-11-28 15:20Z (6, 9 -> 8, 7),
2026-11-30 16:36Z (back), and 2026-11-30 18:16-18:44Z (the splitter onto 3, 5, 7, 9, 12;
the 33120As onto 6, 8).  From then on the floor pairs are SAME2.
"""
import glob, json, os, re, sys, time
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "revb_night2"))
import night2 as N2                 # noqa: E402  (one(), events(), RN, FC, X)
RN, FC = N2.RN, N2.FC
BOARD = os.path.join(HERE, "..", "..", "gateware", "board")
DIRS = [os.path.join(BOARD, "night2_20261124T2140Z"), os.path.join(BOARD, "night3_20261125T1606Z")]
CACHE = os.path.join(HERE, "longrun_cache.json")
# The floor pairs: the splitter's same-polarity units, on 1, 2, 10, 11 until 2026-11-30 18:16Z,
# then on 3, 5, 7, 9 (SAME2 pairs the same splitter ports as SAME, on the new channels).
SAME, KEY = N2.SAME + N2.SAME2, N2.key
RECABLED = 1796064240               # 2026-11-30 18:44Z: the new cabling's first recording
# Hands at the bench end a quiet stretch.  2026-11-28 15:16Z: Jason moved units 6 and 9's
# cables to 8 and 7, and unit 2 stepped ~2 ps (README, "At 4.1 days").  2026-11-30 16:36Z:
# he moved them back, to 6 and 9.  2026-11-30 18:16Z: recabling to try the unmeasured
# channels (the long run paused through it).
TOUCHED = (1795878960, 1796056560, 1796062560)
GAP = 1200.0                      # s: a longer gap in the 300 s grid splits the record


def slim(r):
    """What the long record keeps of one recording (the 300 s ones keep their curves)."""
    out = {k: r[k] for k in ("file", "t", "long", "counts", "odd") if k in r}
    out["tcxo"] = r.get("splitter_minus_tcxo_ppb")
    out["pairs"] = {}
    for k, p in r["pairs"].items():
        q = dict(mean_ps=p["mean_ps"], rms_ps=p["rms_ps"], adev=p["adev"], tdev_ps=p["tdev_ps"])
        if r["long"] and "adev_curve" in p:
            q["adev_curve"], q["tdev_curve"] = p["adev_curve"], p["tdev_curve"]
        out["pairs"][k] = q
    return out


def work(fn):
    try:
        return os.path.basename(fn), slim(N2.one(fn))
    except Exception as e:                       # a damaged or empty recording
        return os.path.basename(fn), dict(error=str(e), t=RN.utc_of(fn))


def segments(t, m):
    """Split (t, m) where the gap exceeds GAP; return [(t, m), ...] of 12 points or more."""
    cut = np.flatnonzero(np.diff(t) > GAP) + 1
    return [(a, b) for a, b in zip(np.split(t, cut), np.split(m, cut)) if len(a) >= 12]


def stab(t, m):
    """TDEV and OADEV from mean phases (ps) on a 300 s grid; the longest segment, and, when
    there are several, a pooled estimate is not attempted: the longest one is reported."""
    segs = segments(np.asarray(t, float), np.asarray(m, float))
    if not segs:
        return None
    ts, ms = max(segs, key=lambda s: s[0][-1] - s[0][0])
    grid = np.arange(ts[0], ts[-1], 300.0)
    x = np.interp(grid, ts, ms) * 1e-12
    ta, da = FC.adev(x, 1 / 300.0, tmax=len(x) * 300.0 / 3.0)
    tq, dq = FC.adev(x, 1 / 300.0, tmax=len(x) * 300.0 / 3.0, kind="tdev")
    return dict(hours=(ts[-1] - ts[0]) / 3600, start=float(ts[0]), end=float(ts[-1]),
                segments=len(segs), adev=[ta.tolist(), da.tolist()], tdev=[tq.tolist(), dq.tolist()])


def main():
    cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    files = []
    for d in DIRS:
        start = int(open(os.path.join(d, "start_epoch")).read()) if os.path.exists(
            os.path.join(d, "start_epoch")) else 0
        files += [f for f in sorted(glob.glob(os.path.join(d, "beats_*.npz")))
                  if re.search(r"beats_(1_2_10_11|1_2_4_6_9_10_11_13|1_2_4_7_8_10_11_13"
                               r"|3_5_7_9|3_5_6_7_8_9_12_13)_\d{8}T\d{6}\.npz$", f)
                  and RN.utc_of(f) >= start]
    new = [f for f in files if os.path.basename(f) not in cache]
    if new:
        with Pool(min(16, os.cpu_count() or 4)) as pool:
            for name, r in pool.imap_unordered(work, new, chunksize=2):
                cache[name] = r
        json.dump(cache, open(CACHE, "w"))
        cache = json.load(open(CACHE))           # the same string keys as a cached rerun
    rec = sorted((cache[os.path.basename(f)] for f in files
                  if "error" not in cache[os.path.basename(f)]), key=lambda r: r["t"])
    bad = [n for n, r in cache.items() if "error" in r]

    spans = N2.events(DIRS[0])
    T = np.vstack([RN.temps(d) for d in DIRS if os.path.exists(os.path.join(d, "temps.txt"))])
    T = T[np.argsort(T[:, 0])]
    tboard = lambda t: np.interp(t, T[:, 0], T[:, 1:].mean(axis=1))
    last_off = max(b for a, b in spans if b)
    quiet_from = last_off + 5400
    heated = lambda t: N2.heated(t, spans)

    res = dict(start=rec[0]["t"], last=rec[-1]["t"], files=len(rec), errors=bad,
               heater_spans=spans, quiet_from=quiet_from,
               temps=dict(t=T[:, 0].tolist(), mean=T[:, 1:].mean(axis=1).tolist()),
               records=[dict(t=r["t"], long=r["long"], counts=r["counts"], odd=r["odd"],
                             tcxo=r["tcxo"], heat=heated(r["t"]),
                             pairs={k: dict(mean_ps=p["mean_ps"], rms_ps=p["rms_ps"],
                                            adev1=p["adev"].get("1.0"))
                                    for k, p in r["pairs"].items()}) for r in rec])
    res["quiet"], res["tcorr"] = {}, {}
    for a, b in SAME + N2.GEN:
        kk = KEY(a, b)
        allr = [(r["t"], r["pairs"][kk]["mean_ps"]) for r in rec if kk in r["pairs"]]
        if len(allr) < 12:
            continue
        t = np.array([q[0] for q in allr]); m = np.array([q[1] for q in allr])
        edges = [quiet_from] + [x for x in TOUCHED if x > quiet_from] + [np.inf]
        spans_q = [stab(t[(t >= lo) & (t < hi)], m[(t >= lo) & (t < hi)])
                   for lo, hi in zip(edges[:-1], edges[1:])]
        spans_q = [s for s in spans_q if s]
        res["quiet"][kk] = max(spans_q, key=lambda s: s["hours"]) if spans_q else None
        if (a, b) in SAME:
            Tb = tboard(t)
            k, c = np.polyfit(Tb, m, 1)
            res["tcorr"][kk] = dict(stab(t, m - k * (Tb - Tb.mean())) or {}, ps_per_K=float(k))
    # the 300 s recordings' ADEV curves, quiet ones only: median per pair
    res["long_curves"] = {}
    for a, b in SAME:
        kk = KEY(a, b)
        cs = [r["pairs"][kk] for r in rec if r["long"] and kk in r["pairs"] and r["t"] >= quiet_from
              and "adev_curve" in r["pairs"][kk]]
        if cs:
            res["long_curves"][kk] = dict(n=len(cs))
            for kind in ("adev_curve", "tdev_curve"):
                n = len(cs[0][kind][1])
                res["long_curves"][kk][kind] = [cs[0][kind][0], np.median(
                    [c[kind][1] for c in cs if len(c[kind][1]) == n], axis=0).tolist()]
    # per day (PST): medians, so a slow change in the floor would show
    PST = -8 * 3600
    days = {}
    for r in rec:
        days.setdefault(time.strftime("%Y-%m-%d", time.gmtime(r["t"] + PST)), []).append(r)
    res["days"] = {}
    for d, rs in sorted(days.items()):
        short = [r for r in rs if not r["long"] and not heated(r["t"])]
        dd = dict(n=len(rs), pairs={}, odd={})
        for a, b in SAME:
            kk = KEY(a, b)
            v = [r["pairs"][kk] for r in short if kk in r["pairs"]]
            if v:
                dd["pairs"][kk] = dict(rms_ps=float(np.median([p["rms_ps"] for p in v])),
                                       adev1=float(np.median([p["adev"]["1.0"] for p in v
                                                              if p["adev"].get("1.0")])))
        for u in ("1", "2", "4", "6", "7", "8", "9", "10", "11", "13"):
            v = [r["odd"][u] for r in short if r["odd"].get(u) is not None]
            if v:
                dd["odd"][u] = float(np.median(v))
        # channel reliability: for every unit recorded that day, the share of its 20 s
        # recordings with every beat (>= 95 % of the recording's median count; the top
        # 33120A's extra edges read over 100 %)
        dd["full_pct"] = {}
        for u in sorted({u for r in short for u in r["counts"]}, key=int):
            v = [100.0 * r["counts"][u] / np.median(list(r["counts"].values()))
                 for r in short if u in r["counts"]]
            dd["full_pct"][u] = float(np.mean(np.array(v) > 95)) * 100
        res["days"][d] = dd
    json.dump(res, open(os.path.join(HERE, "longrun.json"), "w"))

    print("long run: %d recordings (%d new), %.1f h, %s to %s; %d unreadable"
          % (len(rec), len(new), (rec[-1]["t"] - rec[0]["t"]) / 3600,
             time.strftime("%m-%d %H:%MZ", time.gmtime(rec[0]["t"])),
             time.strftime("%m-%d %H:%MZ", time.gmtime(rec[-1]["t"])), len(bad)))
    for name in ("quiet", "tcorr"):
        d0 = res[name].get("2-1")
        if not d0:
            continue
        print("\n%s (%.1f h, longest stretch; %d segments): TDEV ps at tau" % (name, d0["hours"], d0["segments"]))
        for kk, d in res[name].items():
            if d and "tdev" in d:
                print("  %-5s " % kk + " ".join("%.0f:%.3f" % (t, q * 1e12) for t, q in zip(*d["tdev"])
                                               if t in (300, 900, 3000, 9600, 30000, 99900) or t == d["tdev"][0][-1])
                      + ("  (%.2f ps/K out)" % d["ps_per_K"] if "ps_per_K" in d else ""))
    print("\nper day (PST): median rms/edge ps | ADEV(1 s)")
    for d, dd in res["days"].items():
        print("  %s n=%3d " % (d, dd["n"]) + " ".join("%s %.1f/%.1e" % (k, p["rms_ps"], p["adev1"])
                                                     for k, p in dd["pairs"].items()))
    print("\nchannel reliability per day (PST): % of 20 s recordings with every beat, per unit")
    for d, dd in res["days"].items():
        print("  %s " % d + " ".join("u%s %3.0f" % kv for kv in dd["full_pct"].items()))


if __name__ == "__main__":
    main()
