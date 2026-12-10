#!/usr/bin/env python3
"""The board's short-tau floor through the night of 2026-12-10, across the recorder's modes:
v1.1 register polling, then v1.2 FIFO draining (bursty, then the busy/bursty A/B).

    python3 floor_timeline.py RUN_DIR [STEP]      # every STEP-th chunk of each session

OADEV at 10 ms (10 ms bins) of clean pairs, chunk by chunk.  At 10 ms every clean pair is at
the white-PM floor, which should hold still over hours; a step at the v1.1 -> v1.2 switch
(06:51Z) would be the new gateware or readout, a drift would be the night.
"""
import glob
import multiprocessing
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'gateware', 'board'))
import chunkio                                          # noqa: E402
import night as N                                       # noqa: E402

P = ((11, 8), (12, 11), (8, 13), (1, 11), (6, 11), (12, 1))


def stat(fn):
    z = chunkio.load(fn)
    h = float(z['helper_hz'][0])
    U = N.load_units(z, sorted({u for p in P for u in p}))
    r = []
    for a, b in P:
        x, l = N.pair(U[a], U[b])
        t, xf, e = N.filled(*N.bins(x, l, h))
        xf, _, _ = N.clean(xf)
        r.append(N.devs(xf, 100.0, (0.01,))['adev'][0])
    mode = ('fifo ' + ('busy' if int(z['drain_busy'][0]) else 'bursty')) if 'drain_busy' in z else \
        ('fifo bursty' if 'fifo_stats' in z else 'poll v1.1')
    return float(z['t_chunk'][0]), r, mode, os.path.basename(os.path.dirname(fn))


def main():
    run = sys.argv[1]
    step = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    fs = []
    for d in sorted(glob.glob(os.path.join(run, 'cont_*'))):
        c = sorted(glob.glob(os.path.join(d, 'chunk_*.npz.bz2')))[1:]
        fs += c[::step] if len(c) > 3 * step else c
    with multiprocessing.get_context('fork').Pool(16) as p:
        rows = sorted(p.map(stat, fs))
    print('UTC    session          mode          ADEV(10 ms): ' + '  '.join('%-8s' % ('%d-%d' % q) for q in P))
    for t, r, mode, s in rows:
        print('%s  %s  %-12s ' % (time.strftime('%H:%M', time.gmtime(t)), s[5:], mode)
              + '  '.join('%.3e' % v for v in r))


if __name__ == '__main__':
    main()
