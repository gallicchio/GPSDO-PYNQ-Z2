"""The TM4313 (1) across its three Dec 11 loop jumps (10:00Z, 10:43Z, 11:02Z): did its 10 MHz come back
whole cycles late, as after the Dec 12 one?  Its phase against the TF (11) and the ZYT-Samsung (12), and the ZYT-Samsung
against the TF as a control, from roof.py's cached chunks: 1 s means joined chunk to chunk (each chunk's
whole-cycle offset continues the last 10 s line), then 4-minute means at fixed times, and the worst joins.

    python3 tm4313_cycles.py     # 2026-12-12; the result is in GPSDO_QUIRKS.md, unit 1
"""
import sys, glob, os, calendar, time, multiprocessing
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import roof as R
T0 = calendar.timegm(time.strptime("2026-12-11T09:00Z", "%Y-%m-%dT%H:%MZ"))
T1 = calendar.timegm(time.strptime("2026-12-11T12:30Z", "%Y-%m-%dT%H:%MZ"))
KS = [("1-11", 1), ("1-12", 1), ("12-11", 1)]
def one(fn):
    g = R.chunk(fn)
    if "error" in g or not g["pairs"]:
        return None
    tm = min(p["t_mid"] for p in g["pairs"].values())
    if tm < T0 or tm > T1:
        return None
    out = dict(n=g["n"], p={})
    for k, s in KS:
        if k in g["pairs"]:
            d = g["pairs"][k]
            t, x = np.asarray(d["t100"]), np.asarray(d["x100"])
            m = len(x) // 10 * 10
            out["p"][k] = (g["off"] + t[:m].reshape(-1, 10).mean(1), x[:m].reshape(-1, 10).mean(1))
    return out
sess = max((d for d in glob.glob(os.path.join(R.RUN, "cont_*")) if os.path.isdir(d)), key=lambda d: len(glob.glob(os.path.join(d, "chunk_*.npz.bz2"))))
files = sorted(glob.glob(os.path.join(sess, "chunk_*.npz.bz2")))
with multiprocessing.get_context("fork").Pool(24) as pool:
    got = sorted([g for g in pool.map(one, files, chunksize=4) if g], key=lambda g: g["n"])
for k, _ in KS:
    T, X, mis = [], [], []
    for g in got:
        if k not in g["p"]: continue
        t, x = g["p"][k]
        if T:
            pt, px = T[-1][-10:], X[-1][-10:]
            c = np.polyfit(pt - pt[-1], px, 1)
            pred = np.polyval(c, t[:10] - pt[-1])
            kk = np.round(np.median(pred - x[:10]) / R.CYCLE)
            x = x + kk * R.CYCLE
            mis.append((g["n"], float(np.median(pred - x[:10]))))
        T.append(t); X.append(x)
    t = np.concatenate(T); x = np.concatenate(X) / 1000.0
    big = [m for m in mis if abs(m[1]) > 20000]
    print(k, "worst joins (chunk, ns):", sorted(mis, key=lambda m: -abs(m[1]))[:5] and [(n, round(v/1000, 1)) for n, v in sorted(mis, key=lambda m: -abs(m[1]))[:5]])
    # 5-min means at chosen times
    for hhmm in ["09:30", "09:50", "09:58", "10:10", "10:20", "10:35", "10:41", "10:55", "11:00", "11:15", "11:30", "11:45", "12:00", "12:20"]:
        tc = calendar.timegm(time.strptime("2026-12-11T%sZ" % hhmm, "%Y-%m-%dT%H:%MZ"))
        m = (t >= tc - 120) & (t < tc + 120)
        print("   %s  %9.1f ns" % (hhmm, x[m].mean() if m.any() else np.nan))
