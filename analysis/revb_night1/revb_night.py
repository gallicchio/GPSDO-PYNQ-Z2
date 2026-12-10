#!/usr/bin/env python3
"""Rev B's first night, measured the way rev A's floor was (analysis/floor_compare).

    python3 revb_night.py [NIGHT_DIR]        # numbers -> revb_night.json, and a summary

NIGHT_DIR defaults to gateware/board/night_20261124T0711Z: what
gateware/board/night_revb.sh wrote on the PYNQ, copied here.  Every 5 minutes,
20 s of every beat transition on seven units:

    1, 2, 10, 11   the bench's 8-way 10 MHz splitter, ports 1, 2, 5, 6, each on 50R
    4, 9           HP 33120As locked to the same splitter (ports 3, 4), 1.47 Vpp, 50R
    13             HO, the board's own 10 MHz, by a short cable (the null channel)

Rev B's fan-out: LMK1C1108 U3004 feeds units 1-8, U3005 units 9-13.  So 2-1 and
11-10 share a buffer, as they did on rev A, and 10-1, 11-1 and 10-2 cross between
the two -- rev A's "across helper buffers" pairs, which rev B's one tree was meant
to make as good as the same-buffer ones.

Per recording, with floor_compare.py's own estimators: each pair's phase at every
transition (xcheck.pair_series), its rms per transition about a line, its 20 s mean,
and OADEV (in 10 ms bins, f_H ~ 50 Hz) and TDEV out to 4 s.  Over the night: the
20 s means on a 300 s grid, for OADEV and TDEV from 300 s up, and against the
board's mean temperature (the eight TMP1075s) for a ps/K coefficient.
"""
import glob, json, os, re, sys, calendar, time
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "floor_compare"))
import floor_compare as FC          # noqa: E402  (allantools, beats, xcheck)
B, X = FC.B, FC.X

NIGHT = os.path.join(HERE, "..", "..", "gateware", "board", "night_20261124T0711Z")
UNITS = (1, 2, 4, 9, 10, 11, 13)
PAIRS = ((2, 1), (11, 10), (10, 1), (11, 1), (10, 2), (4, 1), (9, 1))
WHAT = {"2-1": "same buffer (U3004)", "11-10": "same buffer (U3005)",
        "10-1": "across buffers", "11-1": "across buffers", "10-2": "across buffers",
        "4-1": "33120A (top) vs splitter", "9-1": "33120A (bottom) vs splitter"}
SHORT_TAUS = (0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 4.0)


def utc_of(fn):
    m = re.search(r"_(\d{8}T\d{6})\.npz$", fn)
    return calendar.timegm(time.strptime(m.group(1), "%Y%m%dT%H%M%S"))


def at(t, d, tau):
    """The curve's value at tau (log interpolation), None outside it."""
    t, d = np.asarray(t), np.asarray(d)
    if len(t) == 0 or tau < t[0] * 0.999 or tau > t[-1] * 1.001:
        return None
    return float(np.exp(np.interp(np.log(tau), np.log(t), np.log(d))))


def one(fn):
    z = np.load(fn)
    h = float(z["helper_hz"][0])
    U, P = {}, {}
    for u in UNITS:
        k = "unit%d" % u
        if k in z.files and len(z[k]) > 200:
            try:
                U[u] = X.unit(z, k, h, force=True)
                P[u] = U[u]["P"]
            except Exception:
                pass
    out = dict(file=os.path.basename(fn), t=utc_of(fn), helper=h, pairs={})
    if 1 in P and 13 in P:          # splitter minus the board's TCXO: Hz at 10 MHz x 100 = ppb
        out["splitter_minus_tcxo_ppb"] = (h / P[13] - h / P[1]) * 100.0
    for a, b in PAIRS:
        if a not in U or b not in U:
            continue
        x_ps, host = X.pair_series(U[a], U[b])
        dt = np.diff(host) / 1e9
        rate = 1.0 / np.median(dt)
        x = x_ps * 1e-12
        n = np.arange(len(x))
        xd = x - np.polyval(np.polyfit(n, x, 1), n)
        xb, rb = FC.binned(xd, rate)
        ta, da = FC.adev(xb, rb, kind="oadev")
        tt, dt_ = FC.adev(xd, rate, kind="tdev")
        out["pairs"]["%d-%d" % (a, b)] = dict(
            mean_ps=float(np.mean(x_ps)), rms_ps=float(np.std(xd) * 1e12), n=len(x),
            adev={str(s): at(ta, da, s) for s in SHORT_TAUS},
            tdev_ps={str(s): (lambda v: None if v is None else v * 1e12)(at(tt, dt_, s))
                     for s in SHORT_TAUS})
    return out


def temps(night):
    T = []
    for line in open(os.path.join(night, "temps.txt")):
        vals = re.findall(r"0x4[8-F]=([\d.]+)", line)
        if len(vals) == 8:
            t = calendar.timegm(time.strptime(line[:20], "%Y-%m-%dT%H:%M:%SZ"))
            T.append([t] + [float(v) for v in vals])
    return np.array(T)


def main():
    night = sys.argv[1] if len(sys.argv) > 1 else NIGHT
    files = sorted(glob.glob(os.path.join(night, "beats_*.npz")))
    with Pool(min(16, os.cpu_count() or 4)) as pool:
        rec = sorted(pool.map(one, files), key=lambda r: r["t"])
    T = temps(night)
    t0 = rec[0]["t"]
    res = dict(night=os.path.basename(os.path.normpath(night)), files=len(rec),
               hours=(rec[-1]["t"] - t0) / 3600.0, pairs={})
    tmean = np.interp([r["t"] for r in rec], T[:, 0], T[:, 1:].mean(axis=1))
    res["temperature_C"] = dict(min=float(T[:, 1:].mean(axis=1).min()),
                                max=float(T[:, 1:].mean(axis=1).max()))
    st = [r.get("splitter_minus_tcxo_ppb") for r in rec if "splitter_minus_tcxo_ppb" in r]
    res["splitter_minus_tcxo_ppb"] = dict(first=st[0], last=st[-1], min=min(st), max=max(st))
    for a, b in PAIRS:
        k = "%d-%d" % (a, b)
        rows = [(r["t"], r["pairs"][k], tm) for r, tm in zip(rec, tmean) if k in r["pairs"]]
        if len(rows) < 12:
            continue
        t = np.array([q[0] for q in rows], float)
        m = np.array([q[1]["mean_ps"] for q in rows])
        tk = np.array([q[2] for q in rows])
        # 20 s means onto a uniform grid (records are 300 s apart, a few late)
        step = float(np.median(np.diff(t)))
        grid = np.arange(t[0], t[-1], step)
        x = np.interp(grid, t, m) * 1e-12
        ta, da = FC.adev(x, 1.0 / step, tmax=len(x) * step / 3.0)
        tq, dq = FC.adev(x, 1.0 / step, tmax=len(x) * step / 3.0, kind="tdev")
        slope, icpt = np.polyfit(tk, m, 1)
        resid = m - (slope * tk + icpt)
        med = lambda key, s: float(np.median([q[1][key][s] for q in rows
                                              if q[1][key][s] is not None]))
        res["pairs"][k] = dict(
            what=WHAT[k], recordings=len(rows),
            rms_ps_per_transition=dict(median=float(np.median([q[1]["rms_ps"] for q in rows])),
                                       min=float(min(q[1]["rms_ps"] for q in rows)),
                                       max=float(max(q[1]["rms_ps"] for q in rows))),
            mean_ps=dict(first=float(m[0]), last=float(m[-1]), pp=float(np.ptp(m)),
                         std=float(np.std(m))),
            ps_per_K=float(slope), resid_std_ps=float(np.std(resid)),
            short=dict(adev={s: med("adev", str(s)) for s in SHORT_TAUS if s >= 0.01},
                       tdev_ps={s: med("tdev_ps", str(s)) for s in SHORT_TAUS}),
            long=dict(adev=[ta.tolist(), da.tolist()], tdev=[tq.tolist(), dq.tolist()]),
            series=dict(t=t.tolist(), mean_ps=m.tolist(), temp_C=tk.tolist()))
    json.dump(res, open(os.path.join(HERE, "revb_night.json"), "w"), indent=1)
    print("%s: %d recordings over %.2f h; board mean %.2f-%.2f C; splitter - TCXO %+.1f..%+.1f ppb"
          % (res["night"], res["files"], res["hours"], res["temperature_C"]["min"],
             res["temperature_C"]["max"], res["splitter_minus_tcxo_ppb"]["min"],
             res["splitter_minus_tcxo_ppb"]["max"]))
    hdr = ("pair   what                         rms/edge ps   TDEV ps 0.01/0.1/1 s   "
           "ADEV 1 s   night p-p ps  ps/K   TDEV ps 1000/3600 s  ADEV 1000/3600 s")
    print(hdr)
    for k, p in res["pairs"].items():
        lt, ld = p["long"]["tdev"], p["long"]["adev"]
        print("%-6s %-28s %5.1f (%4.1f-%4.1f)  %5.2f %5.2f %5.3f       %.1e   %6.1f      %+5.2f   %5.2f %5.2f        %.1e %.1e"
              % (k, p["what"], p["rms_ps_per_transition"]["median"],
                 p["rms_ps_per_transition"]["min"], p["rms_ps_per_transition"]["max"],
                 p["short"]["tdev_ps"][0.01], p["short"]["tdev_ps"][0.1],
                 p["short"]["tdev_ps"][1.0], p["short"]["adev"][1.0], p["mean_ps"]["pp"],
                 p["ps_per_K"], (at(*lt, 1000) or np.nan) * 1e12, (at(*lt, 3600) or np.nan) * 1e12,
                 at(*ld, 1000) or np.nan, at(*ld, 3600) or np.nan))


if __name__ == "__main__":
    main()
