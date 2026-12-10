#!/usr/bin/env python3
"""Did gateware 1.2 (the event FIFO) change the measurement?  The same pairs, the same
analysis (night.py's pair timing and 10 ms bins; cont_watch's per-unit edge statistics), on
the last v1.1 polling session against the first v1.2 FIFO session of the 2026-12-10 baseline.

    python3 floor_v11_v12.py POLL_SESSION_DIR FIFO_SESSION_DIR [N_CHUNKS]

Per pair: median over the chunks of OADEV at 10 ms, 100 ms and 1 s (10 ms bins; at the short
taus every clean pair is at the board's floor), and the share of empty 10 ms bins (polling
lost them; the FIFO should leave none).  Per unit: rising edges per transition and the MAD
scatter of the edges in ps (cont_watch.unit_stats), which is where a change in how a beat is
sampled would show first.
"""
import contextlib
import glob
import importlib.util
import io
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'gateware', 'board'))
import chunkio                                          # noqa: E402
import night as N                                       # noqa: E402
spec = importlib.util.spec_from_file_location('cw', os.path.join(HERE, '..', '..', 'gateware', 'board', 'cont_watch.py'))
CW = importlib.util.module_from_spec(spec)
spec.loader.exec_module(CW)

PAIRS = [(8, 13), (11, 8), (12, 13), (1, 8), (7, 8), (6, 8), (2, 4), (3, 5), (12, 11)]
TAUS = (0.01, 0.1, 1.0)


def chunk_stats(fn):
    z = chunkio.load(fn)
    h = float(z['helper_hz'][0])
    U = N.load_units(z, range(1, 14))
    out = {}
    for a, b in PAIRS:
        if a not in U or b not in U:
            continue
        x, l = N.pair(U[a], U[b])
        t, xf, empty = N.filled(*N.bins(x, l, h))
        xf, _, _ = N.clean(xf)
        d = N.devs(xf, 100.0, TAUS)['adev']
        out['%d-%d' % (a, b)] = d + [empty]
    w0 = float(z['wall0'][0]) if 'wall0' in z else 0.0
    m0 = float(z['mono0'][0]) if 'mono0' in z else 0.0
    for u in range(1, 14):
        k = 'unit%d' % u
        if k in z and len(z[k]) > 1000:
            with contextlib.redirect_stdout(io.StringIO()):
                s = CW.unit_stats(z[k], h, w0, m0)
            if s:
                out['u%d' % u] = [s['edges'], s['scatter_ps'], s['out_frac']]
    return out


def session(d, nmax):
    fs = sorted(glob.glob(os.path.join(d, 'chunk_*.npz.bz2')))[1:1 + nmax]   # skip chunk 0
    rows = [chunk_stats(f) for f in fs]
    keys = sorted({k for r in rows for k in r})
    return len(fs), {k: np.median([r[k] for r in rows if k in r], axis=0) for k in keys}


def main():
    a, b = sys.argv[1], sys.argv[2]
    nmax = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    na, A = session(a, nmax)
    nb, B = session(b, nmax)
    print('v1.1 polling: %s (%d chunks)   v1.2 FIFO: %s (%d chunks); medians' % (
        os.path.basename(a), na, os.path.basename(b), nb))
    print('\npair    ADEV 10 ms (v1.1 / v1.2)   100 ms              1 s                 empty 10 ms bins')
    for k in sorted(k for k in A if '-' in k):
        if k in B:
            x, y = A[k], B[k]
            print('%-6s  %.2e / %.2e      %.2e / %.2e   %.2e / %.2e   %.4f / %.4f'
                  % (k, x[0], y[0], x[1], y[1], x[2], y[2], x[3], y[3]))
    print('\nunit  edges per transition (v1.1 / v1.2)   edge scatter ps (v1.1 / v1.2)   far edges')
    for u in range(1, 14):
        k = 'u%d' % u
        if k in A and k in B:
            print('%4d  %6.2f / %-6.2f                     %6.1f / %-6.1f                %.1f%% / %.1f%%'
                  % (u, A[k][0], B[k][0], A[k][1], B[k][1], 100 * A[k][2], 100 * B[k][2]))


if __name__ == '__main__':
    main()
