#!/usr/bin/env python3
"""Does the way the PS reads the event FIFO couple into the measurement?  (2026-12-10)

    python3 drain_ab.py SESSION_DIR

week_record.py with ~/gpsdo-dmtd/drain_ab present drains the FIFO busily (no sleep: constant
AXI reads, like the old register polling) in even chunks and in bursts (a 2 ms sleep between
reads) in odd chunks; `drain_busy` says which.  Same bitstream, same sources, interleaved
minute by minute.  Per chunk, the clean pairs' OADEV in 10 ms bins at 10 ms, 100 ms and 1 s;
then each bursty chunk against the busy chunk just before it (which cancels the units' own
slow changes), as the median ratio bursty/busy and how many pairs of chunks went each way.
A readout that couples in would show as a ratio away from 1 that holds chunk after chunk.
"""
import glob
import os
import sys
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'gateware', 'board'))
import chunkio                                          # noqa: E402
import night as N                                       # noqa: E402

PAIRS = [(11, 8), (12, 11), (1, 8), (8, 13), (6, 8), (7, 8), (12, 13), (1, 11)]
TAUS = (0.01, 0.1, 1.0)


def one(fn):
    z = chunkio.load(fn)
    if 'drain_busy' not in z:
        return None
    h = float(z['helper_hz'][0])
    U = N.load_units(z, sorted({u for p in PAIRS for u in p}))
    out = {}
    for a, b in PAIRS:
        x, l = N.pair(U[a], U[b])
        t, xf, e = N.filled(*N.bins(x, l, h))
        xf, _, _ = N.clean(xf)
        out['%d-%d' % (a, b)] = N.devs(xf, 100.0, TAUS)['adev']
    n = int(os.path.basename(fn).split('_')[1].split('.')[0])
    return n, int(z['drain_busy'][0]), out


def main():
    fs = sorted(glob.glob(os.path.join(sys.argv[1], 'chunk_*.npz.bz2')))[1:]
    import multiprocessing
    with multiprocessing.get_context("fork").Pool(min(16, os.cpu_count() or 4)) as p:
        rows = sorted(r for r in p.map(one, fs) if r)
    by = {n: (busy, d) for n, busy, d in rows}
    print('%d chunks: %d busy, %d bursty' % (len(rows), sum(b for _, b, _ in rows),
                                              sum(1 - b for _, b, _ in rows)))
    print('\npair    tau     median ADEV busy   bursty    bursty/busy (adjacent chunks): median  [min, max]  higher/lower')
    for k in ['%d-%d' % p for p in PAIRS]:
        for i, tau in enumerate(TAUS):
            bu = [d[k][i] for b, d in by.values() if b == 1 and d[k][i]]
            bs = [d[k][i] for b, d in by.values() if b == 0 and d[k][i]]
            r = [by[n][1][k][i] / by[n - 1][1][k][i] for n in by
                 if by[n][0] == 0 and (n - 1) in by and by[n - 1][0] == 1
                 and by[n][1][k][i] and by[n - 1][1][k][i]]
            if not r:
                continue
            r = np.array(r)
            print('%-6s  %5g   %.2e          %.2e  %.3f  [%.2f, %.2f]  %d/%d'
                  % (k, tau, np.median(bu), np.median(bs), np.median(r), r.min(), r.max(),
                     int(np.sum(r > 1)), int(np.sum(r < 1))))


if __name__ == '__main__':
    main()
