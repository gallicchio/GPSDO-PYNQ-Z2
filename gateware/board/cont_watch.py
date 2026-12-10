#!/usr/bin/env python3
"""Minute by minute through a cont_record.py recording: each unit's frequency against a
reference unit, how many rising edges each of its transitions makes (chatter), and how
far its edges scatter.  Written for the HP 10811B oven-off test (2026-12-09).

    python3 cont_watch.py DIR [REF]        # DIR holds chunk_NNNNN.npz; REF defaults to 8

One line per chunk and unit.  Results are cached in DIR/watch_cache.json, so re-running
only analyses new chunks.

Frequency: the unit's rising transitions are followed one by one (beats.py's
analyse_unit), their cycle count unwrapped step by step, and a straight line through them
gives the mean beat period over the chunk, so a source drifting fast (an oven cooling) is
still measured.  The offset is (f_unit / f_ref - 1), so the helper's own error cancels.
Scatter is the robust (MAD) spread of the rising edges about a 0.1 s quadratic, in ps of
input time: chatter outliers do not inflate it; the share of edges more than 20 helper
cycles out is reported beside it.
"""
import contextlib
import glob
import importlib.util
import io
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('beats', os.path.join(HERE, 'beats.py'))
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)


def unit_stats(rows, helper, wall0, mono0):
    with contextlib.redirect_stdout(io.StringIO()):
        o = B.analyse_unit('u', rows, helper, force=True)
    if 'sel' not in o:
        return None
    last, sel, P = o['last'], o['sel'], o['P']
    L = last[sel].astype(np.float64)
    steps = np.round(np.diff(L) / P)
    n = np.concatenate(([0.0], np.cumsum(steps)))
    period = np.polyfit(n, L, 1)[0]                  # mean helper cycles per beat
    _, edges, _ = B.bursts(rows)
    res = []
    for i in range(0, len(L) - 124, 124):
        x = n[i:i + 124] - n[i:i + 124].mean()
        y = L[i:i + 124] - n[i:i + 124] * period
        res.extend(y - np.polyval(np.polyfit(x, y, 2), x))
    r = np.array(res) if res else np.zeros(1)
    ps = B.T_SIG / period * 1e12
    mad = np.median(np.abs(r - np.median(r))) * 1.4826
    return dict(f_in=helper - helper / period, edges=float(edges[sel].mean()),
                scatter_ps=float(mad * ps), out_frac=float(np.mean(np.abs(r) > 20)),
                t0=wall0 + (float(rows[0, 0]) - mono0) / 1e9)   # rows: monotonic ns


def main():
    d = sys.argv[1]
    ref = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    meta = json.load(open(os.path.join(d, 'meta.json'))) if os.path.exists(os.path.join(d, 'meta.json')) else {}
    cache_fn = os.path.join(d, 'watch_cache.json')
    cache = json.load(open(cache_fn)) if os.path.exists(cache_fn) else {}
    for fn in sorted(glob.glob(os.path.join(d, 'chunk_*.npz'))):
        key = os.path.basename(fn)
        if key in cache:
            continue
        z = np.load(fn)
        helper = float(np.asarray(z['helper_hz']).ravel()[0]) if 'helper_hz' in z.files else \
            float(meta.get('helper_hz', B.F_HELPER_NOM))
        wall0 = float(np.asarray(z['wall0']).ravel()[0])
        mono0 = float(np.asarray(z['mono0']).ravel()[0])
        out = {}
        for k in z.files:
            if k.startswith('unit') and len(z[k]) > 1000:
                s = unit_stats(z[k], helper, wall0, mono0)
                if s:
                    out[k[4:]] = s
        cache[key] = out
        json.dump(cache, open(cache_fn, 'w'))
    print('chunk  UTC       unit  offset vs %d (ppm)  edges/transition  scatter (ps)  far edges' % ref)
    import time as _t
    for key in sorted(cache):
        out = cache[key]
        if str(ref) not in out:
            continue
        fr = out[str(ref)]['f_in']
        for u in sorted(out, key=int):
            if int(u) == ref:
                continue
            s = out[u]
            print('%s  %s  %4s  %+14.4f   %10.2f   %10.1f   %6.1f%%'
                  % (key[6:11], _t.strftime('%H:%M:%S', _t.gmtime(s['t0'])), u,
                     (s['f_in'] / fr - 1) * 1e6, s['edges'], s['scatter_ps'], 100 * s['out_frac']))


if __name__ == '__main__':
    main()
