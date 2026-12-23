"""The three-cornered hat with references chosen for GPS-steered units, and error bars.

roof.py's first hat (hat_best) picks, at each tau, the two references whose own pair is the
quietest.  On the roof those are usually GPSDOs (the ZYT-Samsung, the TM-4, the TF), and every GPSDO
follows the same satellites.  Write each GPSDO's phase as its own part g plus a part c that
all of them share (satellite clocks and orbits, the ionosphere: the "common-view" part).  The
hat's estimate is the covariance of the two pairs, cov(u - b, u - c'), and:

    b, c' both GPSDOs              cov = var(g_u)              c cancels
    b a GPSDO, c' free-running     cov = var(g_u)              c still cancels
    b, c' both free-running        cov = var(g_u) + var(c)     the unit against true time

So "at least one free-running reference" is not enough: for a GPSDO the hat measures its
noise against true time only with both references free-running, the HP 10811B (10) and the
FE-5680A (13).  With GPSDO references it measures the unit's own part, the part that differs
from unit to unit (which is what ranks them), without the part they share.

The shared part itself is cov(u - 13, b - 10) for two GPSDOs u and b (each against a
different free-running reference): every term but var(c) is independent.

The two free-running references are not independent at long tau: both the HP and the Rb follow
the day's temperature on the roof (Dec 15-20: r = -0.90 and -0.71 between their frequency steps
and the board's temperature steps over 5 h).  Then cov(u - b, u - c') also holds cov(b, c'),
which can be of either sign, and "total" and "shared" come out too high or negative.  The test
is the pair itself: var(u - b) = var(u) + var(b) >= var(u) whatever the other reference does.  So
where an estimate is above the unit's pair with the quieter reference, that pair is given as an
upper bound instead (2026-12-22; before, the curves of Dec 15-20 rose to 2.4e-11 at 5 h, against
6.9e-12 for the ZYT-Samsung's pair with the Rb).

Error bars.  The hat's estimate is a sample covariance of X = u - b and Y = u - c'.  For
Gaussian noise var(XY) = var(X) var(Y) + cov(X, Y)^2, so with edf equivalent degrees of
freedom (Greenhall's algorithm, for the noise type at that tau)

    sd(var_u) = sqrt((var_ub * var_uc + var_u^2) / edf)

(for X = Y this is the familiar 2 var^2 / edf).  A point is resolved when its variance is more
than twice that; otherwise the unit gets an upper bound: the smaller of var_u + 2 sd and its
pair with the quieter reference (var_ub = var_u + var_b >= var_u).
"""
import numpy as np
import allantools as AT

FREE = (10, 13)                                   # free-running: the HP 10811B and the Rb
PAIR_TOL = 1.1          # an estimate this far above the pair's variance is not sampling scatter


def edf(alpha, m, n, modified):
    """Greenhall's edf for overlapping (modified) Allan variance; allantools' simple formula
    where Greenhall's has no case (tau near a third of the record, white PM).

    Beyond an eighth of the record (m > n/8) the noise type is not trusted: alpha_of reads it
    from the curve's local slope, and out there the slope is mostly the estimate's own scatter
    (a last point that drops reads as flicker PM, whose edf is 10-20 times the others').  There
    the smallest edf over all the types is used, which is never more than alpha's own."""
    m, n = int(max(m, 1)), int(n)
    if n < 3 * m + 1:
        return 1.0
    if 8 * m > n:
        return min(_edf1(a, m, n, modified) for a in (alpha, -2, -1, 0, 1))
    return _edf1(alpha, m, n, modified)


def _edf1(alpha, m, n, modified):
    for a in (alpha, 1):
        try:
            v = float(AT.edf_greenhall(a, 2, m, n, overlapping=True, modified=modified))
            if np.isfinite(v) and v > 0:
                return max(v, 1.0)
        except Exception:
            pass
    return max(float(AT.edf_simple(n, m, alpha)), 1.0)


def alpha_of(taus, dev, kind):
    """Power-law noise type alpha at each tau from the local slope of a deviation curve.
    ADEV: sigma^2 ~ tau^mu, alpha = -mu - 1 (mu -2 means white or flicker PM: taken as flicker,
    the smaller edf).  TDEV: TVAR ~ tau^(2s), alpha = 1 - 2s."""
    t, d = np.log(np.asarray(taus, float)), np.log(np.asarray(dev, float))
    out = []
    for j in range(len(t)):
        lo, hi = max(j - 1, 0), min(j + 1, len(t) - 1)
        ok = np.isfinite(d[lo]) and np.isfinite(d[hi]) and hi > lo
        s = (d[hi] - d[lo]) / (t[hi] - t[lo]) if ok else 0.0
        a = (-2 * s - 1) if kind == "adev" else (1 - 2 * s)
        out.append(int(np.clip(np.round(a), -2, 1 if kind == "adev" else 2)))
    return out


def _var(curves, a, b, getter):
    k = "%d-%d" % (a, b) if "%d-%d" % (a, b) in curves else "%d-%d" % (b, a)
    if k not in curves:
        return None
    v = getter(curves[k])
    return None if v is None else np.array([np.nan if q is None else q for q in v], float) ** 2


def hat_ci(curves, getter, taus, rate, npts, nrec, kind, refs, rule):
    """Per unit and tau: the hat's deviation with a 1-sigma band, or an upper bound.

    curves: pair key -> record; getter(record) -> deviations at taus.  rate (Hz) and npts are
    one record's sample rate and length, nrec the number of records averaged (chunks), so the
    edf is nrec times one record's.  rule "own": the quietest pair of refs (other than u) at
    each tau.  rule "total": a GPSDO gets both free-running references, a free-running unit
    the quietest pair as in "own"."""
    taus = list(taus)
    out = {}
    for u in range(1, 14):
        if rule == "total" and u not in FREE:
            cand_refs = [(FREE[0], FREE[1])]
        else:
            rs = [r for r in refs if r != u]
            cand_refs = [(b, c) for i, b in enumerate(rs) for c in rs[i + 1:]]
        cands = []
        for b, c in cand_refs:
            ab, ac, bc = _var(curves, u, b, getter), _var(curves, u, c, getter), _var(curves, b, c, getter)
            if ab is None or ac is None or bc is None:
                continue
            n = min(len(ab), len(ac), len(bc), len(taus))
            cands.append(((b, c), ab[:n], ac[:n], bc[:n]))
        if not cands:
            continue
        n = min(len(c[1]) for c in cands)
        est, lo, hi, ub, who = [], [], [], [], []
        for j in range(n):
            ok = [c for c in cands if np.isfinite(c[1][j]) and np.isfinite(c[2][j]) and np.isfinite(c[3][j])]
            if not ok:
                est.append(None); lo.append(None); hi.append(None); ub.append(None); who.append(None)
                continue
            (b, c), ab, ac, bc = min(ok, key=lambda q: q[3][j])
            v = 0.5 * (ab[j] + ac[j] - bc[j])
            g = np.sqrt(ab[:n] * ac[:n])                    # the noise type of the product XY
            al = alpha_of(taus[:n], np.sqrt(g), kind)[j]
            e = nrec * edf(al, round(taus[j] * rate), npts, kind == "tdev")
            sd = np.sqrt((ab[j] * ac[j] + max(v, 0.0) ** 2) / e)
            who.append("%d,%d" % (b, c))
            pair = min(ab[j], ac[j])                        # var_u + the quieter reference's
            covary = v > PAIR_TOL * pair                    # the references move together
            v = min(v, pair)
            if v > 2 * sd and not covary:
                est.append(float(np.sqrt(v))); lo.append(float(np.sqrt(max(v - sd, 0.0))))
                hi.append(float(np.sqrt(v + sd))); ub.append(None)
            else:
                est.append(None); lo.append(None); hi.append(None)
                ub.append(float(np.sqrt(pair if covary else min(max(v, 0.0) + 2 * sd, pair))))
        out[str(u)] = dict(est=est, lo=lo, hi=hi, ub=ub, refs=who)
    return out


# ---------------------------------------------------------------------------
def acov(xa, xb, rate, taus):
    """Overlapping Allan covariance of two phase series (s), and the TDEV-style covariance
    (tau^2/3 times the modified Allan covariance), at each tau.  For xa = xb these are AVAR and
    TVAR."""
    xa, xb = np.asarray(xa, float), np.asarray(xb, float)
    Sa, Sb = np.r_[0.0, np.cumsum(xa)], np.r_[0.0, np.cumsum(xb)]
    av, tv = [], []
    for tau in taus:
        m = int(round(tau * rate))
        if m < 1 or len(xa) < 3 * m + 1:
            av.append(None); tv.append(None)
            continue
        da = xa[2 * m:] - 2 * xa[m:-m] + xa[:-2 * m]
        db = xb[2 * m:] - 2 * xb[m:-m] + xb[:-2 * m]
        av.append(float(np.mean(da * db)) / (2 * tau ** 2))
        j = np.arange(len(xa) - 3 * m + 1)
        ia = Sa[j + 3 * m] - 3 * Sa[j + 2 * m] + 3 * Sa[j + m] - Sa[j]
        ib = Sb[j + 3 * m] - 3 * Sb[j + 2 * m] + 3 * Sb[j + m] - Sb[j]
        mv = float(np.mean(ia * ib)) / (2 * m ** 2 * tau ** 2)
        tv.append(tau ** 2 / 3 * mv)
    return av, tv


COVWORK = {}                   # gps_common's series, for its workers (inherited by fork)


def _acov_of(ij):
    S, rate, taus = COVWORK["S"], COVWORK["rate"], COVWORK["taus"]
    return acov(S[ij[0]], S[ij[1]], rate, taus)


def gps_common(X, rate, taus, gpsdos, npts, pmap=None):
    """The part every GPSDO shares, from cov(u - 13, b - 10) over ordered pairs of GPSDOs u, b
    (X: pair key -> phase in s on one grid, with the free references' drift removed).  Returns
    per kind the mean covariance as a deviation (None where not positive), its 1-sigma band
    and the 2-sigma upper bound where it is not resolved."""
    def ser(a, b):
        k = "%d-%d" % (a, b)
        return X[k] if k in X else (-X["%d-%d" % (b, a)] if "%d-%d" % (b, a) in X else None)
    est = {"adev": [], "tdev": []}
    sds = {"adev": [], "tdev": []}
    # every covariance needed, each once: a series is (unit, free reference)
    S = {(u, r): ser(u, r) for u in gpsdos for r in (13, 10)}
    S = {k: v for k, v in S.items() if v is not None}
    jobs = [(k, k) for k in S] + [((u, 13), (b, 10)) for u in gpsdos for b in gpsdos
                                  if u != b and (u, 13) in S and (b, 10) in S]
    COVWORK.update(S=S, rate=rate, taus=taus)
    A = dict(zip(jobs, (pmap or (lambda f, v: [f(i) for i in v]))(_acov_of, jobs)))
    for u in gpsdos:
        for b in gpsdos:
            if u == b:
                continue
            ku, kb = (u, 13), (b, 10)
            if (ku, kb) not in A:
                continue
            (c_av, c_tv), (u_av, u_tv), (b_av, b_tv) = A[ku, kb], A[ku, ku], A[kb, kb]
            for kind, c, vu, vb in (("adev", c_av, u_av, b_av), ("tdev", c_tv, u_tv, b_tv)):
                al = alpha_of(taus, np.sqrt(np.sqrt(np.array([np.nan if p is None or q is None else p * q
                                                              for p, q in zip(vu, vb)]))), kind)
                e = [edf(al[j], round(taus[j] * rate), npts, kind == "tdev") for j in range(len(taus))]
                est[kind].append([np.nan if q is None else q for q in c])
                sds[kind].append([np.nan if c[j] is None else np.sqrt((vu[j] * vb[j] + c[j] ** 2) / e[j])
                                  for j in range(len(taus))])
    out = {"taus": list(taus), "pairs": len(est["adev"])}
    for kind in ("adev", "tdev"):
        if not est[kind]:
            continue
        v = np.nanmean(np.array(est[kind]), axis=0)
        sd = np.nanmean(np.array(sds[kind]), axis=0)        # the estimates share both references
        sc = 1.0
        # c is in every GPSDO's pair with a free reference, so the quietest such pair bounds it
        i = 0 if kind == "adev" else 1
        own = np.array([[np.nan if q is None else q for q in A[k, k][i]] for k in S], float)
        pair = np.nanmin(own, axis=0)
        res = (v > 2 * sd) & (v <= PAIR_TOL * pair)
        top = np.where(v > PAIR_TOL * pair, pair, np.minimum(np.maximum(v, 0) + 2 * sd, pair))
        v = np.minimum(v, pair)
        out[kind] = dict(
            est=[float(np.sqrt(q)) * sc if r else None for q, r in zip(v, res)],
            lo=[float(np.sqrt(max(q - s, 0))) * sc if r else None for q, s, r in zip(v, sd, res)],
            hi=[float(np.sqrt(q + s)) * sc if r else None for q, s, r in zip(v, sd, res)],
            ub=[None if r else float(np.sqrt(q)) * sc for q, r in zip(top, res)])
    return out
