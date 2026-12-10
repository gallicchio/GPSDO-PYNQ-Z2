"""Sample-level DDMTD: a 10 MHz input whose alternate timed edges sit +-delta/2 from nominal,
each edge with Gaussian jitter sigma, sampled by a helper at f_h.  Beat transitions are the
0->1 steps of the sampled stream; the last edge of each burst is kept, as beats.py does.
Returns the share of beat-to-beat steps that are odd."""
import sys, numpy as np
T = 100e3                                    # ps

def share(fb, delta, sigma, beats=1500, seed=1, P_override=None):
    rng = np.random.default_rng(seed)
    fh = 1e7 + fb
    Th = 1e12 / fh
    P = fh / fb
    N = int(beats * P)
    k = np.arange(N, dtype=np.float64)
    t = k * Th + rng.uniform(0, T)
    m = np.round(t / T)
    x = t - m * T
    mi = m.astype(np.int64)
    e = np.where(mi % 2 == 0, delta / 2, -delta / 2) + sigma * rng.standard_normal(N)
    v = x < e
    up = np.flatnonzero(~v[:-1] & v[1:]) + 1
    new = np.concatenate(([True], np.diff(up) > 1000))
    idx = np.flatnonzero(new)
    last = up[np.concatenate((idx[1:] - 1, [len(up) - 1]))]
    d = np.diff(last)
    d = d[(d > 0.75 * P) & (d < 1.33 * P)]
    return float(np.mean(d % 2))

if __name__ == "__main__":
    meas = {630.0: 1.000, 1234.4: 1.000, 1890.0: 0.991, 2490.0: 0.903, 3690.0: 0.887}
    ho = {630.0: 0.430, 1234.4: 0.287, 1890.0: 0.162, 2490.0: 0.853, 3690.0: 0.907}
    print("HO (no alternation): odd share against per-edge jitter sigma")
    for fb, o in ho.items():
        sims = {s: share(fb, 0.0, s, beats=1500) for s in (0.5, 2, 4, 6, 8, 12)}
        print("  %6.1f Hz  measured %.3f   " % (fb, o) + " ".join("s=%g:%.3f" % kv for kv in sims.items()))
    print("splitter: odd share against delta and sigma (beats 1890, 2490, 3690 Hz)")
    best = []
    for delta in (16, 20, 24, 28, 32, 36, 40):
        for sigma in (2, 4, 6, 8, 10):
            s = [share(fb, delta, sigma, beats=1500) for fb in (1890.0, 2490.0, 3690.0)]
            err = sum((a - meas[fb]) ** 2 for a, fb in zip(s, (1890.0, 2490.0, 3690.0)))
            best.append((err, delta, sigma, s))
    best.sort()
    for b in best[:8]:
        print("  delta %2d ps, sigma %2d ps: %s  (sq err %.4f)" % (b[1], b[2], " ".join("%.3f" % v for v in b[3]), b[0]))
    d, s = best[0][1], best[0][2]
    print("  at the best fit, 630 and 1234.4 Hz give %.3f and %.3f" % (share(630.0, d, s, 800), share(1234.4, d, s, 1500)))
