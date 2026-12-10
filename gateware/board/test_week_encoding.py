#!/usr/bin/env python3
"""Tests that week_record.py's chunks give back exactly what was recorded.

    python3 test_week_encoding.py [CHUNK.npz ...]     # on bell or on the PYNQ; exits 1 on any failure

1. Synthetic edge cases through the recorder's own path (encode -> save -> read back from
   disk -> chunkio.load -> verify): empty units, one and two rows, counts wrapping the 32-bit
   register, steps at every integer type's limits, timestamps near 2^62, random rows.
   Every count and timestamp must come back identical, and the first host time exactly.
2. Real rows: each CHUNK given (cont_record.py's raw format, week_record.py's witness files,
   or tonight's delta1 test chunk), re-encoded and checked the same way.
3. The checker checks: verify() must report a failure when one count, one timestamp, a pps
   row or the first host time is changed.
4. A damaged file cannot pass silently: one flipped byte anywhere in a .bz2 chunk must make
   loading fail (bzip2's and the .npz's CRCs), or come back different and be caught.
"""
import glob
import os
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chunkio                                       # noqa: E402
import importlib.util                                # noqa: E402
spec = importlib.util.spec_from_file_location('week_record', os.path.join(HERE, 'week_record.py'))
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)

FAIL = []


def check(name, cond, detail=''):
    print('%-4s %s %s' % ('ok' if cond else 'FAIL', name, detail))
    if not cond:
        FAIL.append(name)


def extras_for(raw, rng):
    """pps, live, stalls and the scalars, as the recorder makes them."""
    t0 = int(raw[0][0, 0]) if len(raw[0]) else 10 ** 12
    e = {'p%d' % p: np.array([(t0 + k * 10 ** 9, 100 + k, 5 * 10 ** 10 + k * 10 ** 7, 100 + k,
                               5 * 10 ** 11 + k * 10 ** 8) for k in range(rng.integers(0, 3))],
                             dtype=np.int64).reshape(-1, 5) for p in range(1, 13)}
    e['live'] = np.array([(t0 + k * 10 ** 9, 5 * 10 ** 10 + k * 10001234, 5 * 10 ** 11 + k * 10 ** 8)
                          for k in range(60)], dtype=np.int64)
    e['stalls'] = np.zeros((0, 2), dtype=np.int64)
    e['wall0'] = np.array([1.7968e9])
    e['mono0'] = np.array([t0], dtype=np.int64)
    e['helper_hz'] = np.array([10001258.0])
    e['loops'] = np.array([123456])
    e['t_chunk'] = np.array([1.7968e9 + 60])
    return e


def roundtrip(name, raw, extras, units, tmp):
    fn = os.path.join(tmp, ''.join(ch if ch.isalnum() else '_' for ch in name) + '.npz.bz2')
    z = W.encode(raw, units)
    z.update(extras)
    W.save(fn, z)
    ok, txt = W.verify(fn, raw, extras, units)
    d = chunkio.load(fn)
    exact = all(np.array_equal(d['unit%d' % u][:, 1:], raw[i][:, 1:]) and
                (len(raw[i]) == 0 or d['unit%d' % u][0, 0] == raw[i][0, 0])
                for i, u in enumerate(units))
    check(name, ok and exact, txt)
    return fn


def synthetic(tmp):
    rng = np.random.default_rng(20261210)
    P = 8112
    units = list(range(1, 14))
    base = []
    for i, u in enumerate(units):
        n = 70000 + 37 * i
        t = 5 * 10 ** 10 + np.cumsum(rng.choice([P - 1, P, P + 1, 2 * P, 3 * P], n, p=[.3, .4, .25, .04, .01]))
        c = 10 ** 7 + np.cumsum(rng.choice([1, 2, 3, 7, 47], n, p=[.9, .06, .02, .015, .005]))
        h = 10 ** 13 + (t - t[0]) * 100 + rng.integers(0, 400_000, n)
        base.append(np.stack([h, c, t], axis=1).astype(np.int64))
    roundtrip('13 units like a real chunk', base, extras_for(base, rng), units, tmp)
    # edge cases, one unit each
    cases = {
        'empty unit': np.zeros((0, 3), dtype=np.int64),
        'one row': np.array([[123456789, 4294967295, 2 ** 62]], dtype=np.int64),
        'two rows': np.array([[1, 2, 3], [4, 5, 6]], dtype=np.int64),
        'count wraps the 32-bit register': np.array([[0, 4294967290, 100], [1, 4294967295, 200],
                                                     [2, 3, 300], [3, 9, 400]], dtype=np.int64),
        'steps at the int8 limits': np.array([[0, 0, 0], [1, 127, 127], [2, -1, -1],
                                              [3, 127, 127]], dtype=np.int64),
        'steps just past int8': np.array([[0, 0, 0], [1, 128, 128], [2, -1, -2]], dtype=np.int64),
        'steps at the int16/int32 limits': np.array([[0, 0, 0], [1, 32767, 2 ** 31 - 1], [2, -1, -1],
                                                     [3, 32766 + 32768 * 2, 2 ** 31 + 2 ** 31]], dtype=np.int64),
        'steps past int32 (a long gap)': np.array([[0, 0, 0], [1, 1, 2 ** 40], [2, 2, 2 ** 41]], dtype=np.int64),
        'timestamps near 2^62': np.array([[5, 1, 2 ** 62 - 10], [6, 2, 2 ** 62 - 1], [7, 3, 2 ** 62 + 8000]],
                                         dtype=np.int64),
        'decreasing steps (never seen; must still be exact)': np.array([[0, 10, 1000], [1, 9, 900], [2, 8, 10 ** 9]],
                                                                       dtype=np.int64),
        'random int64 rows within +-2^61': rng.integers(-2 ** 61, 2 ** 61, (5000, 3), dtype=np.int64),
    }
    for name, r in cases.items():
        raw = [r] + [base[1]]
        roundtrip(name, raw, extras_for(raw, rng), [1, 2], tmp)
    # all units empty (every source off) and no pps
    raw = [np.zeros((0, 3), dtype=np.int64) for _ in units]
    e = extras_for([np.array([[10 ** 12, 0, 0]])], rng)
    roundtrip('every unit empty (sources off)', raw, e, units, tmp)
    return base, units, rng


def real(fns, tmp):
    for fn in fns:
        d = chunkio.load(fn)
        units = sorted(int(k[4:]) for k in d if k.startswith('unit'))
        raw = [np.asarray(d['unit%d' % u], dtype=np.int64) for u in units]
        rng = np.random.default_rng(1)
        e = {k: d[k] for k in d if not k.startswith('unit')} or extras_for(raw, rng)
        if 'live' not in e:
            e.update({k: v for k, v in extras_for(raw, rng).items() if k not in e})
        roundtrip('real rows: ' + os.path.relpath(fn, HERE), raw, e, units, tmp)


def checker_checks(base, units, rng, tmp):
    e = extras_for(base, rng)
    fn = os.path.join(tmp, 'neg.npz.bz2')
    z = W.encode(base, units)
    z.update(e)
    W.save(fn, z)
    for what, mutate in (('one count', lambda r, e: r[3].__setitem__((500, 1), r[3][500, 1] + 1)),
                         ('one timestamp', lambda r, e: r[7].__setitem__((60000, 2), r[7][60000, 2] - 1)),
                         ('the first host time', lambda r, e: r[0].__setitem__((0, 0), r[0][0, 0] + 1)),
                         ('live row', lambda r, e: e.__setitem__('live', e['live'] + 1)),
                         ('pps row', lambda r, e: e['p8'].__setitem__((0, 2), e['p8'][0, 2] + 1) if len(e['p8']) else e.__setitem__('p8', np.ones((1, 5), dtype=np.int64))),
                         ('a missing row', lambda r, e: r.__setitem__(5, r[5][:-1]))):
        r2 = [x.copy() for x in base]
        e2 = {k: v.copy() for k, v in e.items()}
        mutate(r2, e2)
        ok, txt = W.verify(fn, r2, e2, units)
        check('verify() catches a changed ' + what, not ok, txt[:60])


def damage(tmp):
    fn = os.path.join(tmp, '13_units_like_a_real_chunk.npz.bz2')
    data = bytearray(open(fn, 'rb').read())
    rng = np.random.default_rng(7)
    silent = 0
    trials = 200
    for k in range(trials):
        d2 = bytearray(data)
        i = int(rng.integers(0, len(d2)))
        d2[i] ^= 1 << int(rng.integers(0, 8))
        bad = os.path.join(tmp, 'damaged.npz.bz2')
        open(bad, 'wb').write(bytes(d2))
        try:
            chunkio.load(bad)
            silent += 1               # loaded: it would have to decode identically to be harmless
        except Exception:
            pass
    check('a flipped bit is caught on loading (%d of %d trials loaded)' % (silent, trials), silent == 0)
    caught = 0
    for frac in (0.1, 0.5, 0.9, 0.999):
        bad = os.path.join(tmp, 'truncated.npz.bz2')
        open(bad, 'wb').write(bytes(data[:int(len(data) * frac)]))
        try:
            chunkio.load(bad)
        except Exception:
            caught += 1
    check('a truncated file is caught on loading (%d of 4)' % caught, caught == 4)


def fifo_stream():
    """week_record.FifoStream against a synthetic event stream with known answers: 64-bit
    timestamps crossing several 2^32 wraps, gaps up to the heartbeat's 2^20 cycles, random
    masks, two deliberate sequence gaps, split into random blocks across three chunks."""
    rng = np.random.default_rng(42)
    n = 300000
    gaps = rng.integers(1, 1 << 20, n)
    ts = (5 << 32) - 123456789 + np.cumsum(gaps)               # crosses several wraps
    mask = rng.integers(0, 1 << 26, n).astype(np.uint32)       # beats, heartbeat, pps
    seq = np.arange(n) % 64
    drop = [1000, 250000]                                      # events never written
    keep = np.ones(n, dtype=bool)
    keep[drop] = False
    lo = (ts % (1 << 32)).astype(np.uint32)
    hi = (mask | (seq.astype(np.uint32) << 26)).astype(np.uint32)
    w = np.empty(2 * keep.sum(), dtype=np.uint32)
    w[0::2], w[1::2] = lo[keep], hi[keep]
    anchor = int(ts[0]) - 5000                                 # LIVE read just before
    S = W.FifoStream(anchor)
    got_ts, got_hi, bits, g, l = [], [], np.zeros(32, dtype=np.int64), 0, 0
    pos = 0
    for chunk_end in (2 * 100000, 2 * 210000, len(w)):
        S.reset()
        while pos < chunk_end:
            k = 2 * int(rng.integers(1, 9000))
            S.take(w[pos:min(pos + k, chunk_end)])
            pos = min(pos + k, chunk_end)
        nev, t, h = S.collect()
        got_ts.append(t); got_hi.append(h)
        bits += S.bits; g += S.gaps; l += S.lost
    got_ts, got_hi = np.concatenate(got_ts), np.concatenate(got_hi)
    want_bits = np.array([np.count_nonzero((hi[keep] >> b) & 1) for b in range(32)])
    check('FifoStream: 64-bit timestamps unwrapped exactly across 2^32 wraps',
          np.array_equal(got_ts, ts[keep]))
    check('FifoStream: masks kept, per-bit counts exact',
          np.array_equal(got_hi, hi[keep]) and np.array_equal(bits, want_bits))
    check('FifoStream: two dropped events = two sequence gaps, two lost', g == 2 and l == 2,
          '(gaps %d, lost %d)' % (g, l))


def main():
    fns = sys.argv[1:]
    with tempfile.TemporaryDirectory() as tmp:
        base, units, rng = synthetic(tmp)
        fifo_stream()
        real(fns, tmp)
        checker_checks(base, units, rng, tmp)
        damage(tmp)
    print('\n%d failures' % len(FAIL) + (': ' + ', '.join(FAIL) if FAIL else ''))
    sys.exit(1 if FAIL else 0)


if __name__ == '__main__':
    main()
