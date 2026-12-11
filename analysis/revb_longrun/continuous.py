#!/usr/bin/env python3
"""One unbroken recording of hours (gateware/board/cont_record.py), as one ADEV/TDEV curve
from 10 ms to hours: the bridge between the long run's 300 s recordings and its 5-minute
points.

    python3 continuous.py ../../gateware/board/cont_<UTC>/ [--upto N]   # -> cont_<UTC>.json

Each 60 s chunk is read by xcheck's unit() and pair_series() (as night2.py does), and
each splitter pair's phase is averaged into 10 ms bins by host time.  The chunks share
one host clock and the core's one timestamp counter, so the bins line up across them.
Empty bins (the ~80 ms a chunk takes to save, once a minute) are filled by linear
interpolation; the json says how many.

Three views of the same phase record, per pair:
  bins10ms   OADEV and TDEV of the 10 ms bins, tau 10 ms to T/3: one bandwidth throughout,
             the same as the long run's 300 s recordings (longrun_stability.png, blue)
  like5min   a 20 s mean every 300 s taken out of it, as the long run samples: its
             OADEV and TDEV should land on the long run's 5-minute curves
  bins100ms  OADEV and TDEV of 100 ms means, tau 1 s to T/3: the binning the GPSDO campaign's
             long-tau curves use (analysis/baseline_20261210, roof_20261210), so the floor can
             be drawn under them at the same bandwidth
  bins1s     OADEV of 1 s means (for the record; between the two)
The difference between bins10ms and like5min ADEV at the same tau is the averaging (white
PM's ADEV goes as sqrt(bandwidth)/tau), not the board.  TDEV hardly depends on it.
"""
import contextlib, glob, io, json, os, re, sys
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "revb_night2"))
import night2 as N2                 # noqa: E402
FC, X, SAME, KEY = N2.FC, N2.X, N2.SAME, N2.key
BIN = 10_000_000                    # ns
UNITS = (1, 2, 10, 11)


def chunk(fn):
    """Per pair: (bin index, sum of phase ps, count) of one chunk; plus its rms per pair."""
    try:
        z = np.load(fn)
        h = float(z["helper_hz"][0])
        mono0 = int(z["mono0"][0])
        U = {}
        for u in UNITS:
            with contextlib.redirect_stdout(io.StringIO()):
                U[u] = X.unit(z, "unit%d" % u, h, force=True)
    except Exception as e:
        return fn, dict(error=str(e))
    out = dict(n=int(re.search(r"chunk_(\d+)", fn).group(1)), pairs={})
    for a, b in SAME:
        x, host = X.pair_series(U[a], U[b])
        k = (host - mono0) // BIN
        idx, inv = np.unique(k, return_inverse=True)
        n = len(x)
        xd = x - np.polyval(np.polyfit(np.arange(n), x, 1), np.arange(n))
        out["pairs"][KEY(a, b)] = (idx, np.bincount(inv, weights=x), np.bincount(inv),
                                   float(np.mean(x)), float(np.std(xd)))
    return fn, out


def curves(x_ps, rate, tmax):
    ta, da = FC.adev(x_ps * 1e-12, rate, tmax=tmax, kind="oadev")
    tt, dt = FC.adev(x_ps * 1e-12, rate, tmax=tmax, kind="tdev")
    return dict(adev=[ta.tolist(), da.tolist()], tdev=[tt.tolist(), (dt * 1e12).tolist()])


WIN_MIN = (1, 3, 10, 30, 60)


def windows(x1):
    """Flight-window wander (GPSDO_COMPARISON_PLAN.md section 1) from 1 s means (ps): for each
    window length T, slid in steps of T/4, the rms and peak-to-peak of the phase after removing
    the mean, and after removing mean and slope.  Median, 95th percentile and worst case."""
    out = {}
    for m in WIN_MIN:
        n = m * 60
        if len(x1) < n:
            continue
        t = np.arange(n) - (n - 1) / 2
        r = dict(mean_rms=[], mean_pp=[], slope_rms=[], slope_pp=[])
        for s in range(0, len(x1) - n + 1, max(1, n // 4)):
            w = x1[s:s + n] - x1[s:s + n].mean()
            r["mean_rms"].append(w.std()); r["mean_pp"].append(np.ptp(w))
            w2 = w - t * (t @ w) / (t @ t)
            r["slope_rms"].append(w2.std()); r["slope_pp"].append(np.ptp(w2))
        out[str(m)] = {k: dict(p50=float(np.median(v)), p95=float(np.percentile(v, 95)),
                               max=float(np.max(v)), n=len(v)) for k, v in r.items()}
    return out


def main(d, upto=None):
    files = sorted(glob.glob(os.path.join(d, "chunk_*.npz")))
    if upto is not None:
        files = files[:upto]
    meta = json.load(open(os.path.join(d, "meta.json")))
    with Pool(min(16, os.cpu_count() or 4)) as pool:
        got = dict(pool.imap_unordered(chunk, files, chunksize=2))
    bad = [os.path.basename(f) for f in files if "error" in got[f]]
    good = [got[f] for f in files if "error" not in got[f]]
    res = dict(dir=os.path.basename(os.path.normpath(d)), wall0=meta["wall0"], chunks=len(good),
               bad=bad, helper0=meta["helper0"], helper1=meta.get("helper1"), pairs={})
    for a, b in SAME:
        kk = KEY(a, b)
        idx = np.concatenate([g["pairs"][kk][0] for g in good])
        s = np.concatenate([g["pairs"][kk][1] for g in good])
        c = np.concatenate([g["pairs"][kk][2] for g in good])
        i0 = idx.min()
        N = int(idx.max() - i0 + 1)
        S, C = np.zeros(N), np.zeros(N)
        np.add.at(S, idx - i0, s)
        np.add.at(C, idx - i0, c)
        have = C > 0
        x = np.full(N, np.nan)
        x[have] = S[have] / C[have]
        t = np.arange(N)
        gaps = np.flatnonzero(np.diff(np.flatnonzero(have)) > 1)
        hv = np.flatnonzero(have)
        longest = int((np.diff(hv).max() - 1)) if len(hv) > 1 else 0
        x = np.interp(t, t[have], x[have])
        T = N * BIN / 1e9
        p = dict(hours=T / 3600, filled=float(1 - have.mean()), longest_gap_s=longest * BIN / 1e9,
                 mean_ps=[g["pairs"][kk][3] for g in good], rms_ps=[g["pairs"][kk][4] for g in good])
        p["bins10ms"] = curves(x, 100.0, T / 3)
        x01 = x[:len(x) // 10 * 10].reshape(-1, 10).mean(axis=1)
        p["bins100ms"] = curves(x01, 10.0, T / 3)
        x1 = x[:len(x) // 100 * 100].reshape(-1, 100).mean(axis=1)
        p["bins1s"] = dict(adev=curves(x1, 1.0, T / 3)["adev"])
        # as the long run samples: a 20 s mean every 300 s
        n5 = int(T // 300)
        x5 = np.array([x[i * 30000:i * 30000 + 2000].mean() for i in range(n5)])
        p["like5min"] = curves(x5, 1 / 300.0, n5 * 300.0 / 3) if n5 >= 12 else None
        p["windows"] = windows(x1)
        p["series_1s"] = (x1 - x1.mean()).round(4).tolist()
        res["pairs"][kk] = p
    out = os.path.join(HERE, "%s.json" % res["dir"])
    json.dump(res, open(out, "w"))
    print("%s: %d chunks (%.2f h), %s bad; bins filled %.2f %%, longest gap %.2f s" % (
        res["dir"], len(good), p["hours"], bad or "none", 100 * p["filled"], p["longest_gap_s"]))
    at = lambda c, s: N2.RN.at(np.array(c[0]), np.array(c[1]), s)
    show = (0.01, 0.1, 1, 10, 30, 100, 200, 300, 1000, 3000)
    for kind, scale, unit in (("tdev", 1, "ps"), ("adev", 1, "")):
        print("\n%s, 10 ms bins %s  [like the 5-min points at 300 / 1000 / 3000 s]" % (kind.upper(), unit))
        print("        " + " ".join("%8g" % s for s in show))
        for kk, p in res["pairs"].items():
            v = [at(p["bins10ms"][kind], s) for s in show]
            l5 = [at(p["like5min"][kind], s) if p["like5min"] else None for s in (300, 1000, 3000)]
            fmt = (lambda q: "%8.3f" % q) if kind == "tdev" else (lambda q: "%8.1e" % q)
            print("  %-5s " % kk + " ".join(fmt(q) if q is not None else "       -" for q in v)
                  + "   [" + " ".join(fmt(q) if q is not None else "-" for q in l5) + "]")
    print("\nflight-window wander, ps rms (median / 95th pct), mean removed | mean and slope removed")
    print("        " + "".join("%22s" % ("%d min" % m) for m in WIN_MIN))
    for kk, p in res["pairs"].items():
        w = p["windows"]
        print("  %-5s " % kk + "".join("%22s" % ("%.2f/%.2f | %.2f/%.2f" % (
            w[str(m)]["mean_rms"]["p50"], w[str(m)]["mean_rms"]["p95"],
            w[str(m)]["slope_rms"]["p50"], w[str(m)]["slope_rms"]["p95"])) if str(m) in w else "-"
            for m in WIN_MIN))
    return res


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    upto = int(a[a.index("--upto") + 1]) if "--upto" in a else None
    main(a[0], upto)
