#!/usr/bin/env python3
"""The roof run, from 2026-12-10: all 13 units on the rev B board on the roof of Parsons, with
GPS (antennas under cardboard boxes), recorded edge by edge by week_record.py.  The locked
counterpart of the basement baseline (../baseline_20261210/), and the same analysis.

    python3 roof.py [RUN_DIR] [MAIN_SESSION] [START] [END] [OUT]   # -> roof.json (or OUT) + a summary
    python3 plot_roof.py                               # -> the figures

RUN_DIR defaults to gateware/board/gpsdo_units_20261209/roof_20261210; MAIN_SESSION is the
longest unbroken session there.  START (UTC, default 2026-12-10T23:40Z, after the last unit
locked at 23:37Z) is where the stability analysis (short, long, the hats, the time error)
begins; the frequency against time (y) keeps every chunk, lock-in included.  END (UTC, same
format, default 2026-12-11T06:52Z) is where it stops: the TM-4, one of the references, was set
to Auto Survey at 06:52:57Z (SETTINGS_TESTS.md), so no data set crosses a settings change.
"-" for any argument keeps the default; END "none" runs to the last chunk.  OUT (default
roof.json) names the output, for a later stretch of the run: roof_b.json is 11:40Z on, after the
TM-4's survey and the TM4313's messages put back (plot it with ROOF_JSON=roof_b.json).

Changes from baseline.py: REFS starts with the TF (11), the analysis's reference on the roof,
then the ZYT-Samsung (12), the TM-4 (8) and the Rb (13, free-running).  CAUTION: the locked GPSDOs all
follow GPS, so at long tau their noise is not independent and the three-cornered hat, which
assumes it is, can underestimate it there.  The Rb is the one independent reference.

hat2 (2026-12-11, hat2.py): REFS gained the HP 10811B (10), the second free-running unit;
the first hat (hat_best) keeps the four references it was published with (OLD_REFS).  After
it, every pair goes onto one 100 ms grid, the HP's and the Rb's linear frequency drift is
removed (estimated against the TF, the ZYT-Samsung and the TM-4), and the hat is redone two ways with
Greenhall-edf error bars: "own" (the quietest references, GPSDOs allowed: what differs from
unit to unit) and "total" (a GPSDO against both free-running references: against true time).
cov(u - 13, b - 10) over GPSDO pairs gives the GPS part they all share.  Plotted as
fig12/fig13 (old against new); see hat2.py for why one free-running reference is not enough.

Every quantity is a PAIR, unit u minus reference r (night.py's pair(): input time, timed
by the core's timestamps, 10 ms bins with centroids), r in REFS.  Then the three-cornered hat
splits each pair's variance: at each tau (or frequency) the hat uses the two references, other
than the unit, whose own pair is the quietest there.

Per chunk (60 s), in parallel:
  y        each pair's mean frequency (slope of the 10 ms phase), every chunk of every session
  short    OADEV/TDEV at 10 ms - 10 s and the S_y PSD (0.03 - 50 Hz) of the 10 ms bins,
           averaged (as variances) over the main session's chunks from START
  x100     100 ms means of the phase, for the long series
Then the main session's chunks from START are joined (each chunk's whole-cycle offset
continues the previous chunk's last 10 s line; the misfit is kept): OADEV/TDEV from 1 s to a
third of its length, the S_y PSD down to 1/length, and the phase (time error), raw and with
each pair's mean frequency and linear drift removed.
"""
import calendar
import glob
import json
import multiprocessing
import os
import sys
import time

os.environ.setdefault("OMP_NUM_THREADS", "1")       # the pools below do the parallel work
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np                                      # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
NIGHTDIR = os.path.join(HERE, "..", "gpsdo_units_20261209")
BOARD = os.path.join(HERE, "..", "..", "gateware", "board")
sys.path.insert(0, NIGHTDIR)
sys.path.insert(0, BOARD)
import chunkio                                          # noqa: E402
import hat2 as H2                                       # noqa: E402
import night as N                                       # noqa: E402

RUN = os.path.join(BOARD, "gpsdo_units_20261209", "roof_20261210")
REFS = (11, 12, 8, 13, 10)        # pairs are formed against these; 10 (the HP) for hat2
OLD_REFS = (11, 12, 8, 13)        # the first hat (hat_best) as published, unchanged
GPSDO_REFS = (8, 11, 12)
LIKE = ((3, 5), (2, 4))             # like units, compared directly (res["like"]): SimpleClock's B - C          # the GPSDOs whose pairs give the shared GPS part (hat2)
START = "2026-12-10T23:40Z"
END = "2026-12-11T06:52Z"           # the TM-4 to Auto Survey at 06:52:57Z (SETTINGS_TESTS.md)
RUN_END = "2026-12-21T04:00Z"       # the undisturbed run ends: 20:00 PST Dec 20, as the takedown began.  The units
                                    # recorded on to 07:30Z; the cover came off from about 04:45Z, and the
                                    # antennas at 05:57-05:59Z (holdover.py)
CYCLE = N.CYCLE
WORKERS = int(os.environ.get("ROOF_WORKERS", 28))       # update_roof.py runs the stretches side by side
SHORT_TAUS = (0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 5.0, 10.0)
NFFT = 4096


def pairs():
    out = []
    for r in REFS:
        for u in range(1, 14):
            if u != r and (r, u) not in out:
                out.append((u, r))
    return out


CACHE = os.path.join(HERE, "cache")      # chunk() results, one pickle a chunk (not in git)
JOIN_OK = 20e3   # ps: a chunk join further off the line than this might hide a whole 100 ns cycle;
                 # under a fifth of a cycle it cannot (the LBE drone's 14.6 ns at 09:58Z Dec 12
                 # is its own phase step: it slewed ~27 ns as it lost two PPS pulses)
JOIN_CHECKED = {                 # chunk: the units whose join into it is past JOIN_OK but checked by hand
    12341: (1,), 12342: (1,),    # the TM4313's twelfth jump (14:15Z Dec 19): its slew crossed both chunks'
}                                # starts, the join into 12341 33 ns off its line (100 ms means; 12342 in 1 s
                                 # means); 12 cycles (-1.20 us) by 4-min means against the TF and the
                                 # ZYT-Samsung (GPSDO_QUIRKS.md, unit 1)
KEY = None                                  # set by the first chunk(): _cache_key()


def _cache_key():
    """chunk()'s code and what it calls: a change to any of them invalidates the cache.  Comments
    and docstrings do not (codehash.py, 2026-12-14)."""
    import codehash
    return codehash.key(_chunk, N, chunkio, extra=(REFS, SHORT_TAUS, NFFT, CYCLE))


def chunk(fn):
    """_chunk(fn), cached under CACHE/<key>/<session>/ (a file's results never change)."""
    import pickle
    global KEY
    if KEY is None:
        KEY = _cache_key()
    st = os.stat(fn)
    cf = os.path.join(CACHE, KEY, os.path.basename(os.path.dirname(fn)),
                      os.path.basename(fn) + ".%d.pkl" % st.st_size)
    try:
        with open(cf, "rb") as f:
            out = pickle.load(f)
        out["fn"] = fn
        return out
    except Exception:                                    # noqa: BLE001
        pass
    out = _chunk(fn)
    if "error" not in out:
        os.makedirs(os.path.dirname(cf), exist_ok=True)
        tmp = cf + ".%d.tmp" % os.getpid()
        with open(tmp, "wb") as f:
            pickle.dump(out, f, protocol=pickle.HIGHEST_PROTOCOL)
        os.replace(tmp, cf)
    return out


def _chunk(fn):
    try:
        z = chunkio.load(fn)
        h = float(z["helper_hz"][0])
        U = N.load_units(z, range(1, 14))
        off = N.wall_offset(z, U, h)
    except Exception as e:
        return dict(fn=fn, error=repr(e))
    out = dict(fn=fn, session=os.path.basename(os.path.dirname(fn)),
               n=int(os.path.basename(fn).split("_")[1].split(".")[0]), off=off, h=h,
               t_chunk=float(z["t_chunk"][0]) if "t_chunk" in z else None,
               mode=("fifo" if "fifo_stats" in z else "poll"),
               fifo=[int(v) for v in z["fifo_stats"]] if "fifo_stats" in z else None,
               have=sorted(U), pairs={})
    for a, r in pairs():
        if a not in U or r not in U:
            continue
        x, l = N.pair(U[a], U[r])
        if len(x) < 2000:
            continue
        idx, tc, xm = N.bins(x, l, h)
        t, xf, empty = N.filled(idx, tc, xm)
        xf, slips, spikes = N.clean(xf)
        t = t[5:len(t) - 5]
        ts = (t + 0.5) * N.BIN / 1e9                     # helper seconds, bin centres
        c = np.polyfit(ts - ts.mean(), xf, 1)
        f, p = N.ypsd(xf[:NFFT + 1], 100.0, nfft=NFFT) if len(xf) > NFFT else (None, None)
        m = len(xf) // 10 * 10
        out["pairs"]["%d-%d" % (a, r)] = dict(
            t_mid=off + float(ts.mean()), y=float(c[0]) * 1e-12, empty=float(empty),
            slips=slips, spikes=spikes, npts=len(xf),
            dev=N.devs(xf, 100.0, SHORT_TAUS),
            psd=None if p is None else p.astype(np.float64),
            t100=ts[:m].reshape(-1, 10).mean(axis=1), x100=xf[:m].reshape(-1, 10).mean(axis=1))
    return out


WINDOW = None                  # (session, t_start, t_end): the chunks main() needs whole


def in_window(x):
    """Is the whole chunk x (chunk()'s result) between START and END?"""
    _, a, b = WINDOW
    t = [p["t_mid"] for p in x["pairs"].values()]
    return bool(t) and min(t) - 30 >= a and (b is None or max(t) + 30 <= b)


def chunk_for_main(fn):
    """chunk(fn), whole for the stretch being analysed; of any other chunk only each pair's time and
    frequency (the y record covers the run), so that 18 GB of cache is not sent to the parent."""
    x = chunk(fn)
    if "error" in x or (x["session"] == WINDOW[0] and in_window(x)):
        return x
    return dict(x, pairs={k: dict(t_mid=p["t_mid"], y=p["y"]) for k, p in x["pairs"].items()})


PAIRWORK = {}                  # what the pair workers read, inherited by fork: nothing is copied to them


def pmap(f, items, workers=min(16, WORKERS)):
    """[f(i) for i in items], in forked workers (they see PAIRWORK as it is now)."""
    items = list(items)
    if len(items) < 2:
        return [f(i) for i in items]
    with multiprocessing.get_context("fork").Pool(min(workers, len(items), os.cpu_count() or 4)) as pool:
        return pool.map(f, items, chunksize=1)


def join(segs):
    """[(t, x)] of consecutive chunks (helper seconds, ps) into one series; each chunk's
    whole-cycle offset continues the previous chunk's last 10 s line."""
    T, Xs, mis = [], [], []
    for t, x in segs:
        if T:
            pt, px = T[-1][-100:], Xs[-1][-100:]
            c = np.polyfit(pt - pt[-1], px, 1)
            pred = np.polyval(c, t[:100] - pt[-1])
            k = np.round(np.median(pred - x[:100]) / CYCLE)
            x = x + k * CYCLE
            mis.append(float(np.median(pred - x[:100])))
        T.append(t)
        Xs.append(x)
    return np.concatenate(T), np.concatenate(Xs), mis


def hdev(x_ps, rate, taus):
    """Overlapping Hadamard deviation (s) of a phase series in ps at the given taus, None where too
    long.  The 1/6 normalisation of SP 1065, Stable32 and allantools.  It ignores a linear
    frequency drift, which matters for the free-running HP."""
    import allantools as AT
    x = x_ps * 1e-12
    m = [int(round(t * rate)) for t in taus]
    tt, dd, _, ns = AT.ohdev(x, rate=rate, data_type="phase", taus=list(taus))
    got = {int(round(float(t) * rate)): float(d) for t, d, n in zip(tt, dd, ns) if n >= 3}
    return [got.get(k) for k in m]


COH_NU = (300e6, 500e6, 1.6e9)       # Hz: SimpleClock's two (CHARTS band), and the drone's L band
COH_T = (0.1, 0.2, 0.3, 0.5, 0.7, 1, 1.5, 2, 3, 5, 7, 10, 15, 20, 30, 50, 70, 100, 150, 200, 300, 500, 700,
         1000, 1500, 2000, 3000, 5000)


def coherence(xg, rate):
    """Lau, Pollarolo & Mena-Parra 2026 (SimpleClock, arXiv:2611.16023) Eq. 4: the retained amplitude
    |(1/T) integral of exp(i 2 pi nu x(t)) dt| of the pair's unscaled phase x, averaged over every
    window start, with no trend removed, as they do; but from our 100 ms samples, not 1 s, so that
    integrations under a few seconds (1.6 GHz) are resolved.  {nu: [C(T)]}."""
    x = xg * 1e-12                                       # s, on the 100 ms grid
    ns = [int(round(T * rate)) for T in COH_T]
    out = {}
    for nu in COH_NU:
        cs = np.r_[0, np.cumsum(np.exp(2j * np.pi * nu * x))]
        out["%g" % nu] = [float(np.mean(np.abs(cs[n:] - cs[:-n]) / n)) if n < len(x) // 2 else None
                          for n in ns]
    return out


def hat_best(curves, getter):
    """Three-cornered hat per unit and per point (tau or frequency bin), with the two
    references (from REFS, not the unit) whose own pair is the quietest at that point.
    Inputs are deviations (or sqrt PSD); returns the unit's alone, None where the estimate
    is below a tenth of the smaller of its two pairs (not resolved)."""
    def var(a, b):
        k = "%d-%d" % (a, b) if "%d-%d" % (a, b) in curves else "%d-%d" % (b, a)
        if k not in curves:
            return None
        v = getter(curves[k])
        return None if v is None else np.array([np.nan if q is None else q for q in v], dtype=float) ** 2
    out, used = {}, {}
    for u in range(1, 14):
        refs = [r for r in OLD_REFS if r != u]
        cands = []
        for i, b in enumerate(refs):
            for c in refs[i + 1:]:
                ab, ac, bc = var(u, b), var(u, c), var(b, c)
                if ab is None or ac is None or bc is None:
                    continue
                n = min(len(ab), len(ac), len(bc))
                cands.append(((b, c), ab[:n], ac[:n], bc[:n]))
        if not cands:
            continue
        n = min(len(c[1]) for c in cands)
        est, who = [], []
        for j in range(n):
            best = min(cands, key=lambda c: np.inf if np.isnan(c[3][j]) else c[3][j])
            (b, c), ab, ac, bc = best
            v = 0.5 * (ab[j] + ac[j] - bc[j])
            ok = np.isfinite(v) and v > 0.1 * min(ab[j], ac[j])
            est.append(float(np.sqrt(v)) if ok else None)
            who.append("%d,%d" % (b, c))
        out[str(u)], used[str(u)] = est, who
    return out, used


def _long_pair(k):
    """One pair's joined record (PAIRWORK["built"][k]) as res["long"][k]."""
    b = PAIRWORK["built"][k]
    t, x, mis = b["t"], b["x"], b["mis"]
    span = t[-1] - t[0]
    # onto a uniform 100 ms grid (the boundary gaps, ~0.5 s, interpolated)
    g = np.arange(t[0], t[-1], 0.1)
    xg = np.interp(g, t, x)
    gaps = np.diff(t)
    taus = sorted({round(float(v), 1) for v in N.FC.taus_log(1.0, span / 3)})
    dv = N.devs(xg, 10.0, taus)
    dv["hdev"] = hdev(xg, 10.0, taus)
    coh = coherence(xg, 10.0)
    fq, pq = N.ypsd(xg, 10.0)
    fo, po, no = N.logbin(fq, pq)
    # 10 s means of the phase, and with mean frequency + linear drift removed
    m = len(xg) // 100 * 100
    x10 = xg[:m].reshape(-1, 100).mean(axis=1)
    g10 = g[:m].reshape(-1, 100).mean(axis=1)
    tt = g10 - g10.mean()
    q = np.polyfit(tt, x10, 2)
    return dict(
        taus=taus, dev=dv, psd=[fo, po], coh=dict(T=list(COH_T), C=coh), join_misfit_ps=[float(v) for v in mis],
        worst_join_ps=float(np.max(np.abs(b["misw"]))) if b["misw"] else 0.0,
        closure=bool(b.get("closure")),
        max_gap_s=float(gaps.max()), hours=span / 3600,
        t10=(g10 + PAIRWORK["off"]).tolist(), x10_ps=(x10 - x10[0]).tolist(),
        x10_resid_ps=(x10 - np.polyval(q, tt)).tolist(),
        y_mean=float(q[1]) * 1e-12, drift_per_day=float(2 * q[0]) * 1e-12 * 86400)


def _devs_of(k):
    return N.devs(PAIRWORK["X"][k], 10.0, PAIRWORK["taus"])


def main():
    arg = lambda i: sys.argv[i] if len(sys.argv) > i and sys.argv[i] != "-" else None
    run = arg(1) or RUN
    sessions = sorted(d for d in glob.glob(os.path.join(run, "cont_*")) if os.path.isdir(d))
    files = []
    for d in sessions:
        files += sorted(glob.glob(os.path.join(d, "chunk_*.npz.bz2")))
    main_s = arg(2) or max(
        sessions, key=lambda d: len(glob.glob(os.path.join(d, "chunk_*.npz.bz2"))))
    main_s = os.path.basename(main_s)
    start, end = arg(3) or START, arg(4) or END
    t_start = calendar.timegm(time.strptime(start, "%Y-%m-%dT%H:%MZ"))
    t_end = None if end == "none" else calendar.timegm(time.strptime(end, "%Y-%m-%dT%H:%MZ"))
    global WINDOW
    WINDOW = (main_s, t_start, t_end)
    t0 = time.time()
    with multiprocessing.get_context("fork").Pool(min(WORKERS, os.cpu_count() or 4)) as pool:
        got = pool.map(chunk_for_main, files, chunksize=8)
    bad = [g["fn"] for g in got if "error" in g]
    got = [g for g in got if "error" not in g]
    print("%d chunks in %.0f s; unreadable: %s" % (len(got), time.time() - t0, bad or "none"))
    keys = ["%d-%d" % p for p in pairs()]
    names = {}
    for d in sessions:
        cf = sorted(glob.glob(os.path.join(run, "cabling_*.py")))
    import importlib.util
    spec = importlib.util.spec_from_file_location("cab", cf[-1])
    cab = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cab)
    names = {str(u): display_name(cab.BEAT_NAMES[u - 1]) for u in range(1, 14)}

    res = dict(made=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), run=os.path.abspath(run),
               names=names, main_session=main_s, bad=bad, refs=list(REFS),
               sessions=[], y={}, short={}, long={})
    # per session: span, chunk count, mode
    for d in sessions:
        s = os.path.basename(d)
        g = sorted((x for x in got if x["session"] == s), key=lambda x: x["n"])
        if not g:
            continue
        meta = json.load(open(os.path.join(d, "meta.json"))) if os.path.exists(os.path.join(d, "meta.json")) else {}
        res["sessions"].append(dict(name=s, chunks=len(g), mode=g[0]["mode"],
                                    gateware=meta.get("gateware", "1.1"),
                                    first=min(p["t_mid"] for x in g for p in x["pairs"].values()) - 30,
                                    last=max(p["t_mid"] for x in g for p in x["pairs"].values()) + 30,
                                    drops=[x["fifo"] for x in g] if g[0]["fifo"] else None))
    # frequency against time, every chunk
    for k in keys:
        pts = sorted((x["pairs"][k]["t_mid"], x["pairs"][k]["y"], x["session"]) for x in got if k in x["pairs"])
        res["y"][k] = dict(t=[p[0] for p in pts], y=[p[1] for p in pts], s=[p[2] for p in pts])
    # short taus: the main session's chunks averaged (variances), PSD averaged
    M = sorted((x for x in got if x["session"] == main_s), key=lambda x: x["n"])
    M1 = [x for x in M[1:] if in_window(x)]
    # A chunk in which the recorder lost events (a FIFO overflow: a stall of 1.8-17 s at its start,
    # GPSDO_QUIRKS.md) is wrong in two ways.  Its own short-tau statistics include the stall; and its
    # time axis is off, by about 13 s at the stalls of Dec 19 (chunks 11727, 12090: probably a lost
    # counter wrap), which puts a pair's phase off by the pair's frequency offset times that: 22-40 ns
    # for the HP and the Rb (4.9 and 1.8 ppb off), past JOIN_OK, so hat2 lost both references; femto-
    # seconds for two GPSDOs.  So: such chunks are left out of every pair's short taus; and out of the
    # joined record of a pair whose offset makes 15 s worth more than 1 ns (|y| > 7e-11: the HP, the Rb).
    # For the others the chunk is kept, since bridging two minutes of a wandering LBE-1421 is worse
    # (27-30 ns); a pair of the two kinds is made through the TF (below).  (2026-12-19; the final
    # stretches b-d were made before this and keep their lost chunks, whose stalls were short: 8016's
    # join was 11 ns.)
    # fifo_stats[2] is the chunk's sequence gaps (fifo_stats[4], FIFO_DROPS, counts from the session's start)
    lost = [x["n"] for x in M1 if x.get("fifo") and x["fifo"][2] > 0]
    res["lost_chunks"] = lost
    M1all, M1 = M1, [x for x in M1 if x["n"] not in lost]
    LOST_Y = 7e-11
    res["start"] = t_start
    res["end"] = t_end
    f = np.arange(1, NFFT // 2 + 1) * (100.0 / NFFT)
    for k in keys:
        rs = [x["pairs"][k] for x in M1 if k in x["pairs"]]
        if not rs:
            continue
        d = {}
        for kk in ("adev", "tdev"):
            v = np.array([[np.nan if q is None else q for q in r["dev"][kk]] for r in rs])
            d[kk] = [None if np.all(np.isnan(c)) else float(np.sqrt(np.nanmean(c ** 2))) for c in v.T]
        P = np.mean([r["psd"] for r in rs if r["psd"] is not None], axis=0)
        fo, po, no = N.logbin(f, P)
        res["short"][k] = dict(n=len(rs), taus=list(SHORT_TAUS), dev=d, psd=[fo, po],
                               npts=int(np.median([r.get("npts", 6000) for r in rs])),
                               slips=int(sum(r["slips"] for r in rs)), spikes=int(sum(r["spikes"] for r in rs)),
                               empty=float(np.mean([r["empty"] for r in rs])))
    # the main session joined: long taus, PSD, phase
    T_main = None
    built = {}
    for k in keys:
        ys = [x["pairs"][k]["y"] for x in M1 if k in x["pairs"] and x["pairs"][k].get("y") is not None]
        hi = bool(ys) and abs(float(np.median(ys))) > LOST_Y
        Mk = M1 if hi else M1all
        segs = [(x["pairs"][k]["t100"], x["pairs"][k]["x100"]) for x in Mk if k in x["pairs"]]
        if len(segs) < 10:
            continue
        t, x, mis = join(segs)
        ns = [x["n"] for x in Mk if k in x["pairs"]]
        keep = np.repeat([n not in lost for n in ns], [len(sg[0]) for sg in segs])
        us = {int(v) for v in k.split("-")}
        misw = [m for m, n in zip(mis, ns[1:]) if not us & set(JOIN_CHECKED.get(n, ()))]
        built[k] = dict(t=t, x=x, mis=mis, misw=misw, keep=keep, hi=hi)
    # A pair far off in frequency (the HP's, the Rb's) with a unit that wanders (an LBE-1421) can be
    # joined neither way across a chunk that lost events: kept, its time axis puts the phase off by
    # the offset times ~13 s; left out, the join bridges two minutes of the wander (28-42 ns off for
    # the LBE-1421s against the HP and the Rb, Dec 20).  So such a pair is made from its two pairs
    # against the TF, a - b = (a - 11) - (b - 11): b - 11 joined without the lost chunks (the HP and
    # the Rb bridge two minutes within 2 ns), a - 11 with them (its offset is small), its samples in
    # the lost chunks then dropped.  The TF's own noise cancels; the board's, from three channels
    # instead of two, is far below these units.  Its join misfit is the worse of the two pairs'.
    # (2026-12-20)
    for k, d in built.items():
        a, b = k.split("-")
        ka, kb = a + "-11", b + "-11"
        if not lost or not d["hi"] or "11" in (a, b) or ka not in built or kb not in built or built[ka]["hi"]:
            continue
        A, B = built[ka], built[kb]
        ta, xa = A["t"][A["keep"]], A["x"][A["keep"]]
        tb, xb = B["t"][B["keep"]], B["x"][B["keep"]]
        m = (tb >= ta[0]) & (tb <= ta[-1])
        d.update(t=tb[m], x=np.interp(tb[m], ta, xa) - xb[m], mis=A["mis"] + B["mis"], misw=A["misw"] + B["misw"],
                 closure=True)
    series = {k: (built[k]["t"], built[k]["x"]) for k in keys if k in built}
    PAIRWORK.update(built=built, off=M1[0]["off"])
    for k, d in zip(series, pmap(_long_pair, series)):
        res["long"][k] = d
    # like units against each other (SimpleClock's B - C): the difference of their pairs against the
    # ZYT-Samsung on one 100 ms grid; kept apart in res["like"] so that nothing built on REFS sees them
    res["like"] = {}
    for a, b in LIKE:
        ka, kb = "%d-12" % a, "%d-12" % b
        if ka not in series or kb not in series:
            continue
        if max(res["long"][ka]["worst_join_ps"], res["long"][kb]["worst_join_ps"]) >= JOIN_OK:
            continue
        t0 = max(series[ka][0][0], series[kb][0][0])
        t1 = min(series[ka][0][-1], series[kb][0][-1])
        g = np.arange(t0, t1, 0.1)
        xg = np.interp(g, *series[ka]) - np.interp(g, *series[kb])
        taus = sorted({round(float(v), 1) for v in N.FC.taus_log(1.0, (t1 - t0) / 3)})
        m = len(xg) // 100 * 100
        res["like"]["%d-%d" % (a, b)] = dict(
            taus=taus, dev=N.devs(xg, 10.0, taus), coh=dict(T=list(COH_T), C=coherence(xg, 10.0)),
            hours=(t1 - t0) / 3600, t10=(g[:m].reshape(-1, 100).mean(axis=1) + M1[0]["off"]).tolist(),
            x10_ps=(xg[:m].reshape(-1, 100).mean(axis=1) - xg[0]).tolist())
    # the hats
    def first(curves, sub):
        return {k: v[sub] for k, v in curves.items()}
    res["hat"] = {}
    for part in ("short", "long"):
        C = res[part]
        if not C:
            continue
        a, ua = hat_best(C, lambda c: c["dev"]["adev"])
        t_, ut = hat_best(C, lambda c: c["dev"]["tdev"])
        p, up = hat_best(C, lambda c: np.sqrt(c["psd"][1]))
        anyk = next(iter(C))
        res["hat"][part] = dict(taus=C[anyk]["taus"], adev=a, tdev=t_, adev_refs=ua,
                                f=C[anyk]["psd"][0], psd=p, psd_refs=up)
        if part == "long":                       # HDEV from 1 s up (the long record only)
            res["hat"][part]["hdev"], res["hat"][part]["hdev_refs"] = hat_best(C, lambda c: c["dev"].get("hdev"))
    hat_two(res, series, M1[0]["off"])
    # temperatures
    tf = os.path.join(run, "temps.txt")
    if os.path.exists(tf):
        res["temps"] = N.temps(tf)
    json.dump(trim(cut(res)), open(os.path.join(HERE, arg(5) or "roof.json"), "w"))
    summary(res)


def cut(res):
    """Leave out what lies outside the stretch (its final version, 2026-12-22): each chunk's frequency (y)
    and the temperatures covered the whole ten days in all five stretches' JSONs, 12-16 MB each.  Kept:
    START - 10 min to END + 10 min, and the lock-in before a stretch that starts within 2 h of the
    recording (stretch a, for fig0).  The whole run's temperatures: whole_temps()."""
    first = min(s["first"] for s in res["sessions"])
    lo = res["start"] - 600 if res["start"] - first > 7200 else -np.inf
    hi = np.inf if res["end"] is None else res["end"] + 600
    for d in res["y"].values():
        k = [i for i, t in enumerate(d["t"]) if lo <= t <= hi]
        for c in [c for c in ("t", "y", "s") if c in d]:
            d[c] = [d[c][i] for i in k]
    if res.get("temps"):
        T = res["temps"]
        T["board"] = [r for r in T["board"] if lo <= r[0] <= hi]
        T["probes"] = {p: [r for r in v if lo <= r[0] <= hi] for p, v in T["probes"].items()}
    for s in res["sessions"]:
        s.pop("drops", None)               # nothing reads it; res["lost_chunks"] has the losses
    return res


def whole_temps(run=RUN):
    """The run's thermometers from its first line to its last, the takedown included."""
    return N.temps(os.path.join(run, "temps.txt"))


def trim(res):
    """Make the JSON smaller (2026-12-12: roof_b.json had reached 55 MB, over GitHub's 50 MB warning,
    and it was committed twice a day, now once).  load() undoes all of it, so readers see what they saw before.
    - the 10 s grid, the same for every pair, is stored once as res["grid10"] = (t0, step, n);
    - x10_resid_ps is not stored: it is x10_ps less its own quadratic fit, so load() recomputes it;
    - phase is rounded to 0.01 ps (a 10 s mean's floor is ~0.06 ps), join misfits to 0.1 ps,
      each chunk's time to 0.01 s and frequency to 6 significant figures;
    - each chunk's session name is kept as runs, [[first chunk, name], ...];
    - (2026-12-19: roof_e.json reached 42 MB at 84 h, and grows about 9 MB a day) the 10 s phase and each
      chunk's time are stored as steps: x10_d is the first value and then each difference, in integer
      0.01 ps, and t_d the same in integer 0.01 s.  The same precision as before, in about half the room."""
    def r(v, nd):
        return [None if x is None else round(float(x), nd) for x in v]

    def steps(v, nd):
        """[first, diff, diff, ...] in integer units of 10**-nd, or None if v has a gap (kept as it was)."""
        if any(x is None for x in v) or not len(v):
            return None
        q = np.rint(np.asarray(v, float) * 10 ** nd).astype(np.int64)
        return [int(q[0])] + np.diff(q).tolist()
    grid = None
    for part in ("long", "like"):
        for d in res.get(part, {}).values():
            t = np.asarray(d.get("t10", []), float)
            if len(t) > 1:
                g = (float(t[0]), 10.0, len(t)) if grid is None else grid
                if len(t) == g[2] and np.allclose(t, g[0] + g[1] * np.arange(g[2]), atol=1e-3):
                    grid = g
                    d["t10"] = "grid10"
                else:
                    d["t10"] = r(t, 2)
            d.pop("x10_resid_ps", None)
            if "x10_ps" in d:
                st = steps(d["x10_ps"], 2)
                if st is None:
                    d["x10_ps"] = r(d["x10_ps"], 2)
                else:
                    d.pop("x10_ps")
                    d["x10_d"] = st
            if "join_misfit_ps" in d:
                d["join_misfit_ps"] = r(d["join_misfit_ps"], 1)
    if grid is not None:
        res["grid10"] = list(grid)
    for d in res.get("y", {}).values():
        st = steps(d["t"], 2)
        if st is None:
            d["t"] = r(d["t"], 2)
        else:
            d.pop("t")
            d["t_d"] = st
        d["y"] = [float("%.6g" % x) for x in d["y"]]
        if "s" in d:
            runs = []
            for n, name in enumerate(d.pop("s")):
                if not runs or runs[-1][1] != name:
                    runs.append([n, name])
            d["s_runs"] = runs
    return res


def display_name(v):
    """A unit's name as the plots and tables give it.  The run's cabling snapshot says "ZYT GPSDO 2019
    (Samsung) BNC"; Jason, 2026-12-14: "ZYT-Samsung", as ZYT only boxes the Samsung (UCCM) board that
    does the work, and boxes many other things."""
    return v.replace("ZYT GPSDO 2019 (Samsung)", "ZYT-Samsung GPSDO 2019")


def load(path):
    """Read a JSON that main() wrote, undoing trim(): every pair gets its t10 back, the long pairs
    their x10_resid_ps, and each chunk its session name.  The names get display_name()."""
    res = json.load(open(path))
    res["names"] = {k: display_name(v) for k, v in res.get("names", {}).items()}
    grid = res.get("grid10")

    def unstep(st):
        return (np.cumsum(np.asarray(st, np.int64)) / 100.0).tolist()
    for part in ("long", "like"):
        for d in res.get(part, {}).values():
            if "x10_d" in d:
                d["x10_ps"] = unstep(d.pop("x10_d"))
            if d.get("t10") == "grid10":
                d["t10"] = (grid[0] + grid[1] * np.arange(int(grid[2]))).tolist()
            if part == "long" and "x10_ps" in d and "x10_resid_ps" not in d:
                t = np.asarray(d["t10"], float)
                x = np.asarray(d["x10_ps"], float)
                tt = t - t.mean()
                d["x10_resid_ps"] = (x - np.polyval(np.polyfit(tt, x, 2), tt)).tolist()
    for d in res.get("y", {}).values():
        if "t_d" in d:
            d["t"] = unstep(d.pop("t_d"))
        if "s_runs" in d and "s" not in d:
            runs = d["s_runs"] + [[len(d["t"]), None]]
            d["s"] = [name for (a, name), (b, _) in zip(runs, runs[1:]) for _ in range(b - a)]
    return res


def hat_two(res, series, off):
    """The second hat (hat2.py): every pair on one 100 ms grid, the free-running references'
    linear frequency drift removed (estimated against the GPSDOs, which have none), then the
    hat by rule "own" (the quietest pair of references, GPSDOs allowed: each unit's own part)
    and rule "total" (a GPSDO against both free-running references: against true time), with
    error bars; and the part the GPSDOs share, cov(u - 13, b - 10)."""
    ok = [k for k in series if res["long"][k]["worst_join_ps"] < JOIN_OK]
    span = max(series[k][0][-1] - series[k][0][0] for k in ok)
    ok = [k for k in ok if series[k][0][-1] - series[k][0][0] >= 0.95 * span]   # one common grid
    t0 = max(series[k][0][0] for k in ok)
    t1 = min(series[k][0][-1] for k in ok)
    G = np.arange(t0, t1, 0.1)
    X = {k: np.interp(G, *series[k]) for k in ok}                     # ps
    tt = G - G.mean()

    def ser(a, b):
        k, kr = "%d-%d" % (a, b), "%d-%d" % (b, a)
        return X[k] if k in X else (-X[kr] if kr in X else None)
    q = {}
    for r in H2.FREE:
        cs = [np.polyfit(tt, ser(u, r), 2)[0] for u in GPSDO_REFS if ser(u, r) is not None]
        q[r] = float(np.median(cs)) if cs else 0.0
    for k in X:
        a, b = (int(v) for v in k.split("-"))
        X[k] = X[k] + (q.get(a, 0.0) - q.get(b, 0.0)) * tt ** 2
    taus = sorted({round(float(v), 1) for v in N.FC.taus_log(1.0, (t1 - t0) / 3)})
    PAIRWORK.update(X=X, taus=taus)
    C = {k: dict(dev=d) for k, d in zip(X, pmap(_devs_of, X))}
    out = dict(long=dict(taus=taus, npts=len(G), t0=t0 + off, t1=t1 + off, pairs=sorted(X),
                         drift_per_day={str(r): -2 * q[r] * 1e-12 * 86400 for r in H2.FREE}),
               short=dict(taus=list(SHORT_TAUS)))
    S = res["short"]
    npts = int(np.median([c["npts"] for c in S.values()]))
    nrec = int(np.median([c["n"] for c in S.values()]))
    out["short"].update(npts=npts, nrec=nrec)
    for rule in ("own", "total"):
        for kind in ("adev", "tdev"):
            out["long"]["%s_%s" % (rule, kind)] = H2.hat_ci(
                C, lambda c, kind=kind: c["dev"][kind], taus, 10.0, len(G), 1, kind, REFS, rule)
            out["short"]["%s_%s" % (rule, kind)] = H2.hat_ci(
                S, lambda c, kind=kind: c["dev"][kind], SHORT_TAUS, 100.0, npts, nrec, kind, REFS, rule)
    out["long"]["common"] = H2.gps_common({k: v * 1e-12 for k, v in X.items()}, 10.0, taus,
                                          GPSDO_REFS, len(G), pmap=pmap)
    res["hat2"] = out


def summary(res):
    nm = lambda u: res["names"][str(u)]
    print("main session %s: %.2f h" % (res["main_session"], res["long"]["12-11"]["hours"]))
    if res.get("lost_chunks"):
        print("left out, the recorder lost events in them: chunks %s" % ", ".join(map(str, res["lost_chunks"])))
    for s in res["sessions"]:
        print("  %s  %3d chunks  %s %s  %s - %s UTC" % (
            s["name"], s["chunks"], s["mode"], s["gateware"],
            time.strftime("%H:%M", time.gmtime(s["first"])), time.strftime("%H:%M", time.gmtime(s["last"]))))
    print("\nunit alone (hat): ADEV at 10 ms / 1 s (short); 10 s / 100 s / 1000 s / 3000 s (long)")
    H, L = res["hat"]["short"], res["hat"]["long"]
    for u in range(1, 14):
        s = H["adev"].get(str(u), [])
        l = dict(zip(L["taus"], L["adev"].get(str(u), [])))
        fmt = lambda v: "%8.1e" % v if v else "       -"
        print("  %2d %-34s %s %s | %s %s %s %s" % (
            u, nm(u), fmt(s[0] if s else None), fmt(s[6] if len(s) > 6 else None),
            fmt(l.get(10.0)), fmt(l.get(100.0)), fmt(l.get(1000.0)),
            fmt(min(l.items(), key=lambda kv: abs(kv[0] - 3000))[1] if l else None)))
    if "hat2" in res:
        L2 = res["hat2"]["long"]
        fmt = lambda v: "%8.1e" % v if v else "       -"
        print("\nhat2, ADEV at 10 / 100 / 1000 / ~3000 s: own (quietest refs) | total (refs 10, 13);"
              " <x = upper bound.  Free refs' drift /day: %s" % L2["drift_per_day"])
        for u in range(1, 14):
            row = []
            for rule in ("own", "total"):
                d = L2["%s_adev" % rule].get(str(u))
                if not d:
                    row.append("   -" * 4)
                    continue
                cells = []
                for tau in (10.0, 100.0, 1000.0, 3000.0):
                    j = int(np.argmin([abs(t - tau) for t in L2["taus"][:len(d["est"])]]))
                    cells.append(fmt(d["est"][j]) if d["est"][j] else ("<%7.1e" % d["ub"][j] if d["ub"][j] else fmt(None)))
                row.append(" ".join(cells))
            print("  %2d %-30s %s | %s" % (u, nm(u)[:30], row[0], row[1]))
        c = L2["common"].get("adev", {})
        if c:
            print("  shared GPS part (%d pairs):" % L2["common"]["pairs"], " ".join(
                fmt(c["est"][j]) if c["est"][j] else "<%7.1e" % c["ub"][j]
                for j in [int(np.argmin([abs(t - tau) for t in L2["taus"]])) for tau in (10.0, 100.0, 1000.0, 3000.0)]))
    print("\nagainst 11 (TF), main session from START to END: mean y, drift /day, worst chunk-join misfit ps")
    for u in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 13):
        k = "%d-11" % u
        if k in res["long"]:
            c = res["long"][k]
            print("  %2d %-34s %+.3e  %+.2e  %.1f" % (u, nm(u), c["y_mean"], c["drift_per_day"], c["worst_join_ps"]))


if __name__ == "__main__":
    main()
