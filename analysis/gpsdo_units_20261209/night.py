#!/usr/bin/env python3
"""The first night of real GPSDOs on the board (2026-12-09/10, in the basement: no GPS, so
every unit is free-running or in holdover).  How each unit's frequency wanders over the
night, the PSD of that wander, ADEV and TDEV.

    python3 night.py            # -> night.json (curves, spectra, series) and a summary
    python3 plot_night.py       # -> freq_wander.png, psd.png, stability.png

Inputs, in gateware/board/gpsdo_units_20261209/ (gpsdo_sync.sh moves them there):

  gpsdo_20261210/beats_1_..._13_*.npz  20 s of all 13 units every 5 min (gpsdo_run.sh)
  gpsdo_20261210/beats_2_3_4_5_*.npz   hourly, 300 s of the drone candidates 2-5
  cont_20261209T234712Z/chunk_*.npz    units 8 10 11 13 without a break, 23:47-02:47Z
  gpsdo_20261210/temps.txt             the board's thermometers and the five probes

The cabling is gateware/driver/cabling.py (copied into the run directory at its start).

Everything is a PAIR, unit u minus unit r, as input time (xcheck.pair_series): the
helper's wander cancels, and dx/dt = y_u - y_r (u fast -> x rises).  Every unit is paired
with four references, r = 13 (FE-5680A Rb), 8 (TM-4), 11 (TF-GNSSDO-10) and 12 (ZYT-Samsung), so
the three-cornered hat can split a pair's variance between its two units:

    var_u = (var_ub + var_uc - var_bc) / 2

with references b, c the quietest pair for the data set: 8 and 11 (the TM-4 and the TF)
up to hours, 13 and 12 (the Rb and the ZYT-Samsung) for the 5-minute points, where the TM-4 and
the TF drift and the hat could not see a unit quieter than them.  A reference itself
uses the other reference and a spare (13, or 8 for the 5-minute points).

A hat estimate below zero, or below a tenth of the smaller pair, is dropped (null).
The same is done with PSDs (independent sources: cross spectra ignored).

Three data sets, each kept apart, since their bandwidths differ (white PM's ADEV goes as
sqrt(bandwidth)/tau):

  short   the 20 s recordings: 10 ms bins of each pair; OADEV/TDEV to 5 s and the
          frequency PSD from 0.05 to 50 Hz, each averaged over the night's recordings
  five    the same recordings as one point every ~5 min: each pair's mean frequency and
          its phase at mid-recording.  The phase is known only modulo one 10 MHz cycle
          (100 ns), so it is followed from one recording to the next by the frequencies
          (unwrap: the cycle count that best matches the predicted step).  The step's
          misfit is kept; above UNWRAP_OK the phase is not trusted.  Cubic Hermite
          interpolation (phase and frequency at each point) puts it on a 300 s grid:
          OADEV/TDEV from 300 s, the PSD below 1.7 mHz, frequency against time.
  cont    the unbroken recording: 10 ms bins for 3 h, chunk joins unwrapped the same way
  (u2345  the hourly 300 s recordings of 2-5: pairs among them, curves averaged)
"""
import calendar, contextlib, glob, io, json, os, re, sys, time
from multiprocessing import Pool

import numpy as np
from scipy.interpolate import CubicHermiteSpline
from scipy.signal import periodogram

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "floor_compare"))
import floor_compare as FC          # noqa: E402  (allantools, beats, xcheck)
B, X, AT = FC.B, FC.X, FC.at

NIGHT = os.path.join(HERE, "..", "..", "gateware", "board", "gpsdo_units_20261209")
RUN = os.path.join(NIGHT, "gpsdo_20261210")
CONT = os.path.join(NIGHT, "cont_20261209T234712Z")
sys.path.insert(0, RUN)
import cabling                      # noqa: E402  (the run's own copy)

REFS = (13, 8, 11, 12)
BIN = 10_000_000                    # ns: 10 ms bins
CYCLE = 1e5                         # ps: one 10 MHz cycle
GRID = 300.0                        # s
UNWRAP_OK = 10e3                    # ps: a phase step misfit above this is not trusted
SHORT_TAUS = (0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 5.0)
NFFT_SHORT, NFFT_LONG = 2048, 32768
LONG300_TAUS = (0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100)
PROBES = {"1C28": "ambient (table)", "3A28": "ZYT-Samsung top", "0E28": "Vectron cans (2, 4)",
          "3928": "LBE-1421s (3, 5)", "6B28": "Rb case (13)"}


def name(u):
    return cabling.BEAT_NAMES[u - 1]


def pairs_for(units):
    """Each unit against each reference present; among 2-5 alone, every pair."""
    out = []
    refs = [r for r in REFS if r in units]
    for r in refs:
        for u in units:
            if u != r and (r, u) not in out:
                out.append((u, r))
    if not refs:
        out = [(u, r) for i, r in enumerate(units) for u in units[i + 1:]]
    return out


def key(p):
    return "%d-%d" % p


def units_of(fn):
    return [int(s) for s in re.search(r"beats_([\d_]+)_\d{8}T", fn).group(1).split("_")]


# ---------------------------------------------------------------------------
def load_units(z, units):
    h = float(z["helper_hz"][0])
    U = {}
    for u in units:
        k = "unit%d" % u
        if k not in (z.files if hasattr(z, "files") else z) or len(z[k]) < 1000:   # npz or chunkio dict
            continue
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                U[u] = X.unit(z, k, h, force=True)
        except Exception:
            continue
    return U


def pair(a, b):
    """Unit a minus unit b as input time (ps) at each of a's transitions, as
    xcheck.pair_series does it, but timed by the core's own timestamp of the transition
    (helper cycles, one counter for every unit and every chunk), not by the host's poll.
    With 13 units a poll takes ~0.8 ms, and a pair 1 ppm apart moves 0.8 ns in that time:
    binned by host time, those pairs looked 30x noisier than they are."""
    na, nb = X.cycle_index(a["l"], a["P"]), X.cycle_index(b["l"], b["P"])
    ok = (a["l"] >= b["l"][0]) & (a["l"] <= b["l"][-1])
    x = np.interp(a["l"][ok], b["l"], nb) - na[ok]
    x -= np.round(np.median(x[:200]))
    return x * 1e5, a["l"][ok]


def bins(x, l, h):
    """10 ms bins by the core's timestamp l (helper cycles at h Hz): bin k holds helper
    time [k, k+1) * 10 ms.  Returns (bin index, centroid time s, mean phase ps).

    The centroid matters.  A bin holds 12 or 13 transitions, so its centroid wanders by up
    to half a beat period (0.4 ms) from the bin's centre; a pair 1 ppm apart moves 0.4 ns
    in that time.  Each mean is kept with its own centroid, and filled() interpolates the
    means onto the bin centres (exact for a phase that is locally a line)."""
    t = np.asarray(l, dtype=np.float64) / h
    k = np.floor(t / (BIN / 1e9)).astype(np.int64)
    idx, inv = np.unique(k, return_inverse=True)
    n = np.bincount(inv)
    return idx, np.bincount(inv, weights=t) / n, np.bincount(inv, weights=x) / n


def wall_offset(z, U, h):
    """Wall clock minus helper time l/h (s), from the host's poll times (median)."""
    wall0, mono0 = float(z["wall0"][0]), int(z["mono0"][0])
    return float(np.median([np.median(wall0 + (U[u]["host"] - mono0) / 1e9 - U[u]["l"] / h)
                            for u in U]))


def filled(idx, tc, x):
    """Uniform 10 ms series: bin indices, phase at each bin's centre, share of empty bins."""
    t = np.arange(idx[0], idx[-1] + 1)
    return t, np.interp((t + 0.5) * BIN / 1e9, tc, x), 1 - len(idx) / len(t)


def clean(x, trim=5):
    """Trim `trim` bins at each end (a recording's first transitions can be wrong), then
    repair whole-cycle slips (a step of k x 100 ns against the running median step: a
    miscounted beat cycle, e.g. on a chattering channel) and isolated spikes (more than
    8 MADs + 20 ps from a 9-bin running median: replaced by interpolation).
    Returns (x, slips, spikes)."""
    from scipy.ndimage import median_filter
    x = np.array(x[trim:len(x) - trim] if trim else x, dtype=np.float64)
    d = np.diff(x)
    r = d - median_filter(d, 51, mode="nearest")
    k = np.round(r / CYCLE)
    slip = (k != 0) & (np.abs(r - k * CYCLE) < 20e3)
    if slip.any():
        x[1:] -= np.cumsum(np.where(slip, k, 0)) * CYCLE
    r = x - median_filter(x, 9, mode="nearest")
    mad = np.median(np.abs(r - np.median(r))) * 1.4826
    bad = np.abs(r) > 8 * mad + 20
    if bad.any() and (~bad).sum() > 10:
        i = np.arange(len(x))
        x[bad] = np.interp(i[bad], i[~bad], x[~bad])
    return x, int(slip.sum()), int(bad.sum())


def devs(x_ps, rate, taus):
    """OADEV and TDEV (s) of a phase series in ps at the given taus, None where too long."""
    x = x_ps * 1e-12
    m = [int(round(t * rate)) for t in taus]          # taus are whole multiples of 1/rate
    out = {}
    for kind, fn in (("adev", AT.oadev), ("tdev", AT.tdev)):
        tt, dd, _, ns = fn(x, rate=rate, data_type="phase", taus=list(taus))
        got = {int(round(float(t) * rate)): float(d) for t, d, n in zip(tt, dd, ns) if n >= 3}
        out[kind] = [got.get(k) for k in m]
    return out


def ypsd(x_ps, rate, nfft=None):
    """One-sided PSD of fractional frequency S_y (1/Hz) from a phase series (ps):
    first differences, linear trend (drift) removed, Hann window."""
    y = np.diff(x_ps) * rate * 1e-12
    f, p = periodogram(y, fs=rate, window="hann", detrend="linear", nfft=nfft, scaling="density")
    return f[1:], p[1:]


def logbin(f, p, per_decade=6):
    lf = np.log10(f)
    k = np.floor(lf * per_decade).astype(int)
    fo, po, no = [], [], []
    for i in np.unique(k):
        s = k == i
        fo.append(float(10 ** lf[s].mean())); po.append(float(p[s].mean())); no.append(int(s.sum()))
    return fo, po, no


# ---------------------------------------------------------------------------
def one(fn):
    """One beats_*.npz: per pair, the mid-recording phase and mean frequency, the 10 ms
    bins' OADEV/TDEV and frequency PSD."""
    units = units_of(fn)
    try:
        z = np.load(fn)
        U = load_units(z, units)
        h = float(z["helper_hz"][0])
        off = wall_offset(z, U, h)
    except Exception as e:
        return dict(fn=os.path.basename(fn), error=str(e))
    long = len(units) < 13
    out = dict(fn=os.path.basename(fn), units=units, kind="u2345" if long else "short",
               have=sorted(U), pairs={})
    for a, r in pairs_for(units):
        if a not in U or r not in U:
            continue
        x, l = pair(U[a], U[r])
        if len(x) < 1000:
            continue
        t, xf, empty = filled(*bins(x, l, h))
        xf, slips, spikes = clean(xf)
        t = t[5:len(t) - 5]
        ts = (t - t[0]) * BIN / 1e9                          # s from the first bin
        c = np.polyfit(ts - ts.mean(), xf, 1)
        q = xf - np.polyval(np.polyfit(ts - ts.mean(), xf, 2), ts - ts.mean())
        nfft = NFFT_LONG if long else NFFT_SHORT
        f, p = ypsd(xf[:nfft + 1], 100.0, nfft=nfft)      # one frequency grid per kind
        out["pairs"][key((a, r))] = dict(
            t_mid=off + ((t[0] + t[-1]) / 2 + 0.5) * BIN / 1e9,
            y=float(c[0]) * 1e-12, x_mid=float(c[1]), rms_ps=float(q.std()), empty=float(empty),
            n=int(len(x)), seconds=float(ts[-1]), slips=slips, spikes=spikes,
            dev=devs(xf, 100.0, LONG300_TAUS if long else SHORT_TAUS),
            psd=p.tolist())
    return out


# ---------------------------------------------------------------------------
def chunk(args):
    fn, h0 = args
    z = np.load(fn)
    units = [int(k[4:]) for k in z.files if k.startswith("unit")]
    U = load_units(z, units)
    out = dict(n=int(re.search(r"chunk_(\d+)", fn).group(1)), pairs={},
               off=wall_offset(z, U, h0))
    for p in pairs_for(sorted(units)):
        if p[0] in U and p[1] in U:
            x, l = pair(U[p[0]], U[p[1]])
            out["pairs"][key(p)] = bins(x, l, h0)     # one helper rate for every chunk
    return out


def join(segs):
    """Chunks' bins into one series: each chunk's whole-cycle offset (pair() starts every
    chunk near zero) is chosen to continue the previous chunk's last 2 s line."""
    I, T, Xs, worst = [], [], [], 0.0
    for idx, tc, x in segs:
        if I:
            pt, px = T[-1][-200:], Xs[-1][-200:]
            c = np.polyfit(pt - pt[-1], px, 1)
            pred = np.polyval(c, tc[:200] - pt[-1])
            k = np.round(np.median(pred - x[:200]) / CYCLE)
            x = x + k * CYCLE
            worst = max(worst, float(abs(np.median(pred - x[:200]))))
        I.append(idx); T.append(tc); Xs.append(x)
    return np.concatenate(I), np.concatenate(T), np.concatenate(Xs), worst


def cont(d):
    files = sorted(glob.glob(os.path.join(d, "chunk_*.npz")))
    meta = json.load(open(os.path.join(d, "meta.json")))
    with Pool(min(16, os.cpu_count() or 4)) as pool:
        got = sorted(pool.map(chunk, [(f, float(meta["helper0"])) for f in files]),
                     key=lambda c: c["n"])
    keys = sorted({k for g in got for k in g["pairs"]})
    series = {}
    for k in keys:
        series[k] = join([g["pairs"][k] for g in got if k in g["pairs"]])
    i0 = max(s[0][0] for s in series.values())
    i1 = min(s[0][-1] for s in series.values())
    res = dict(dir=os.path.basename(d), chunks=len(got),
               t0=float(np.median([g["off"] for g in got])) + (i0 + 0.5) * BIN / 1e9,
               hours=(i1 - i0) * BIN / 1e9 / 3600, pairs={})
    T = (i1 - i0) * BIN / 1e9
    taus = sorted({round(float(t), 2) for t in FC.taus_log(0.01, T / 3)})
    for k, (idx, tc, x, worst) in series.items():
        s = (idx >= i0) & (idx <= i1)
        t, xf, empty = filled(idx[s], tc[s], x[s])
        xf, slips, spikes = clean(xf, trim=0)
        x1 = xf[:len(xf) // 100 * 100].reshape(-1, 100).mean(axis=1)     # 1 s means
        f, p = ypsd(xf, 100.0)
        res["pairs"][k] = dict(join_misfit_ps=worst, empty=float(empty), slips=slips, spikes=spikes,
                               taus=[float(v) for v in taus],
                               dev=devs(xf, 100.0, taus), psd=logbin(f, p),
                               y1=(np.diff(x1) * 1e-12).tolist())          # 1 s mean frequency
    return res


# ---------------------------------------------------------------------------
def five(recs):
    """Per pair: the 5-minute points unwrapped into one phase record, on a 300 s grid."""
    keys = sorted({k for r in recs for k in r["pairs"]})
    t_all = [r["pairs"][k]["t_mid"] for r in recs for k in r["pairs"]]
    grid = np.arange(min(t_all), max(t_all) + 1, GRID)
    out = {}
    for k in keys:
        pts = sorted((r["pairs"][k]["t_mid"], r["pairs"][k]["y"], r["pairs"][k]["x_mid"],
                      r["pairs"][k]["rms_ps"]) for r in recs if k in r["pairs"])
        if len(pts) < 4:
            continue
        t, y, xm, rms = (np.array(v) for v in zip(*pts))
        xu, mis = [xm[0]], []
        for i in range(1, len(t)):
            pred = 0.5 * (y[i - 1] + y[i]) * (t[i] - t[i - 1]) * 1e12
            d = xm[i] - xm[i - 1]
            dx = d + np.round((pred - d) / CYCLE) * CYCLE
            mis.append(pred - dx)
            xu.append(xu[-1] + dx)
        xu, mis = np.array(xu), np.array(mis)
        g = grid[(grid >= t[0]) & (grid <= t[-1])]
        xg = CubicHermiteSpline(t, xu, y * 1e12)(g)
        ok = bool(np.all(np.abs(mis) < UNWRAP_OK))
        o = dict(t=t.tolist(), y=y.tolist(), rms_ps=rms.tolist(), misfit_ps=mis.tolist(),
                 unwrap_ok=ok, grid0=float(g[0]), n_grid=len(g))
        if len(g) >= 8:
            taus = [GRID * m for m in (1, 2, 3, 5, 10, 20, 30, 50, 100, 200) if GRID * m <= len(g) * GRID / 3]
            o["taus"] = taus
            o["dev"] = devs(xg, 1 / GRID, taus)
            f, p = ypsd(xg, 1 / GRID)
            o["psd"] = logbin(f, p, per_decade=5)
            o["x_grid_ps"] = (xg - xg[0]).tolist()
        out[k] = o
    return out


def average(recs, kind):
    """Mean of the recordings' variances and PSDs, per pair."""
    out = {}
    keys = sorted({k for r in recs if r.get("kind") == kind for k in r["pairs"]})
    for k in keys:
        rs = [r["pairs"][k] for r in recs if r.get("kind") == kind and k in r["pairs"]]
        taus = LONG300_TAUS if kind == "u2345" else SHORT_TAUS
        d = {}
        for kk in ("adev", "tdev"):
            v = np.array([[np.nan if q is None else q for q in r["dev"][kk]] for r in rs])
            d[kk] = [None if np.all(np.isnan(c)) else float(np.sqrt(np.nanmean(c ** 2))) for c in v.T]
        n = min(len(r["psd"]) for r in rs)
        P = np.mean([r["psd"][:n] for r in rs], axis=0)
        f = np.arange(1, n + 1) * (100.0 / (2 * n))
        out[k] = dict(n_rec=len(rs), taus=list(taus), dev=d, psd=logbin(f, P),
                      rms_ps=float(np.median([r["rms_ps"] for r in rs])))
    return out


def hat(curves, getter, combine, refs=(8, 11), spare=13):
    """Three-cornered hat on every unit with references `refs`; each reference uses the
    other one and `spare`, and `spare` uses the two references."""
    def var(a, b):
        k = "%d-%d" % (a, b) if "%d-%d" % (a, b) in curves else "%d-%d" % (b, a)
        if k not in curves:
            return None
        v = getter(curves[k])
        return None if v is None else np.array([np.nan if q is None else q for q in v]) ** 2
    units = sorted({int(u) for k in curves for u in k.split("-")})
    out = {}
    for u in units:
        if u == refs[0]:
            b, c = refs[1], spare
        elif u == refs[1]:
            b, c = refs[0], spare
        else:
            b, c = refs
        ab, ac, bc = var(u, b), var(u, c), var(b, c)
        if ab is None or ac is None or bc is None or not len(ab) == len(ac) == len(bc):
            continue
        n = len(ab)
        v = 0.5 * (ab[:n] + ac[:n] - bc[:n])
        floor = 0.1 * np.minimum(ab[:n], ac[:n])
        v = np.where(v > floor, v, np.nan)
        out[str(u)] = [None if np.isnan(q) else float(combine(q)) for q in v]
    return out


def hat_n(curves, units, getter, combine):
    """N-cornered hat among `units` alone (the hourly recordings of 2-5): each unit's
    variance is the mean over every pair (b, c) of the others of (var_ub + var_uc - var_bc)/2."""
    def var(a, b):
        k = "%d-%d" % (a, b) if "%d-%d" % (a, b) in curves else "%d-%d" % (b, a)
        v = getter(curves[k]) if k in curves else None
        return None if v is None else np.array([np.nan if q is None else q for q in v]) ** 2
    out = {}
    for u in units:
        o = [b for b in units if b != u]
        est = []
        for i, b in enumerate(o):
            for c in o[i + 1:]:
                ab, ac, bc = var(u, b), var(u, c), var(b, c)
                if ab is not None and ac is not None and bc is not None and len(ab) == len(ac) == len(bc):
                    est.append(0.5 * (ab + ac - bc))
        if est:
            v = np.nanmean(est, axis=0)
            v = np.where(v > 0, v, np.nan)
            out[str(u)] = [None if np.isnan(q) else float(combine(q)) for q in v]
    return out


# ---------------------------------------------------------------------------
def temps(fn):
    T, P = [], {k: [] for k in PROBES}
    for line in open(fn):
        t = calendar.timegm(time.strptime(line[:20], "%Y-%m-%dT%H:%M:%SZ"))
        b = [float(v) for v in re.findall(r"0x4[8-F]=([\d.]+)", line)]
        if len(b) == 8:
            T.append([t, float(np.mean(b))])
        for pid, v in re.findall(r"([0-9A-F]{16})=([\d.]+)", line):
            if pid[-4:] in P:
                P[pid[-4:]].append([t, float(v)])
    return dict(board=T, probes=P)


def main():
    files = sorted(glob.glob(os.path.join(RUN, "beats_*.npz")))
    with Pool(min(16, os.cpu_count() or 4)) as pool:
        recs = [r for r in pool.map(one, files)]
    bad = [r["fn"] for r in recs if "error" in r]
    recs = [r for r in recs if "error" not in r]
    short = [r for r in recs if r["kind"] == "short"]
    res = dict(made=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), run=os.path.basename(RUN),
               cabled=cabling.CABLED, names={str(u): name(u) for u in range(1, 14)},
               recordings=len(short), bad=bad,
               missing={str(u): sum(u not in r["have"] for r in short) for u in range(1, 14)},
               first=min(r["pairs"]["8-13"]["t_mid"] for r in short if "8-13" in r["pairs"]),
               last=max(r["pairs"]["8-13"]["t_mid"] for r in short if "8-13" in r["pairs"]))
    res["short"] = average(recs, "short")
    res["u2345"] = average(recs, "u2345")
    res["five"] = five(short)
    res["cont"] = cont(CONT) if os.path.isdir(CONT) else None
    res["temps"] = temps(os.path.join(RUN, "temps.txt"))
    # hats
    res["hat"] = dict(
        short=dict(taus=list(SHORT_TAUS),
                   adev=hat(res["short"], lambda c: c["dev"]["adev"], np.sqrt),
                   tdev=hat(res["short"], lambda c: c["dev"]["tdev"], np.sqrt),
                   psd=hat(res["short"], lambda c: np.sqrt(c["psd"][1]), lambda v: v)))
    fk = {k: v for k, v in res["five"].items() if "dev" in v}
    n5 = min(len(v["taus"]) for v in fk.values()) if fk else 0
    res["hat"]["five"] = dict(taus=fk["8-13"]["taus"][:n5] if fk else [],
                              refs=[13, 12, 8],
                              adev=hat(fk, lambda c: c["dev"]["adev"][:n5], np.sqrt, (13, 12), 8),
                              tdev=hat(fk, lambda c: c["dev"]["tdev"][:n5], np.sqrt, (13, 12), 8),
                              psd=hat(fk, lambda c: np.sqrt(c["psd"][1]), lambda v: v, (13, 12), 8))
    if res["u2345"]:
        L = res["u2345"]
        res["hat"]["u2345"] = dict(taus=list(LONG300_TAUS),
                                   adev=hat_n(L, (2, 3, 4, 5), lambda c: c["dev"]["adev"], np.sqrt),
                                   tdev=hat_n(L, (2, 3, 4, 5), lambda c: c["dev"]["tdev"], np.sqrt),
                                   psd=hat_n(L, (2, 3, 4, 5), lambda c: np.sqrt(c["psd"][1]), lambda v: v))
    if res["cont"]:
        C = res["cont"]["pairs"]
        res["hat"]["cont"] = dict(taus=C["8-13"]["taus"],
                                  adev=hat(C, lambda c: c["dev"]["adev"], np.sqrt),
                                  tdev=hat(C, lambda c: c["dev"]["tdev"], np.sqrt),
                                  psd=hat(C, lambda c: np.sqrt(c["psd"][1]), lambda v: v))
    json.dump(res, open(os.path.join(HERE, "night.json"), "w"))
    summary(res)


def summary(res):
    hrs = (res["last"] - res["first"]) / 3600
    print("%s: %d recordings over %.1f h (%s to %s UTC); bad files: %s" % (
        res["run"], res["recordings"], hrs, time.strftime("%H:%M", time.gmtime(res["first"])),
        time.strftime("%H:%M", time.gmtime(res["last"])), res["bad"] or "none"))
    print("units missing from recordings:", {u: n for u, n in res["missing"].items() if n})
    print("\nagainst unit 13 (Rb): mean y (ppb), wander (ppb p-p of the 5-min points), "
          "ADEV short 1 s / five 300 s / 3000 s, unwrap")
    for u in range(1, 13):
        k = "%d-13" % u
        F = res["five"].get(k)
        S = res["short"].get(k)
        if not F:
            print("  %2d %-32s -" % (u, name(u)))
            continue
        y = np.array(F["y"]) * 1e9
        a1 = S["dev"]["adev"][SHORT_TAUS.index(1.0)] if S else None
        ad = dict(zip(F.get("taus", []), F.get("dev", {}).get("adev", [])))
        fmt = lambda v: "%8.1e" % v if v else "       -"
        print("  %2d %-32s %+10.3f  %8.3f  %s %s %s  %s (worst misfit %.1f ns)" % (
            u, name(u), y.mean(), np.ptp(y), fmt(a1), fmt(ad.get(300.0)), fmt(ad.get(3000.0)),
            "ok" if F["unwrap_ok"] else "NOT TRUSTED", np.max(np.abs(F["misfit_ps"])) / 1e3))
    if res["cont"]:
        c = res["cont"]
        print("\ncontinuous %s: %.2f h, chunk joins (worst misfit, ps):" % (c["dir"], c["hours"]),
              {k: round(v["join_misfit_ps"], 1) for k, v in c["pairs"].items()})
    for part in ("short", "u2345", "five", "cont"):
        h = res["hat"].get(part)
        if h:
            print("\nhat (%s) ADEV per unit at tau %s" % (part, h["taus"]))
            for u, v in sorted(h["adev"].items(), key=lambda kv: int(kv[0])):
                print("  %2s %-32s " % (u, name(int(u))) + " ".join("%8.1e" % q if q else "       -" for q in v))


if __name__ == "__main__":
    main()
