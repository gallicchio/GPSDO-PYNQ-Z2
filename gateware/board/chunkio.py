"""Read a recorder chunk in either format, as cont_record.py's.

    from chunkio import load
    z = load('cont_<UTC>/chunk_00000.npz')   # dict: unit<n> (int64 rows: host ns, count, ts),
                                             # wall0, mono0, helper_hz, loops, and if present
                                             # p<n> (pps rows), live, t_chunk

cont_record.py writes unit<n> directly.  week_record.py writes enc = 'delta2' (chunk_*.npz.bz2): u<n>_first and the steps u<n>_dc
(count) and u<n>_dt (timestamp), with no per-row host time; the host time of each row is
interpolated from `live` (host ns against the same counter, once a second), anchored on
each unit's first row.  The first test chunks (2026-12-10 03:25Z) were 'delta1', with host
steps in us.  See week_record.py's docstring.
"""
import bz2
import io

import numpy as np


def load(fn):
    if fn.endswith('.bz2'):
        z = np.load(io.BytesIO(bz2.decompress(open(fn, 'rb').read())))
    else:
        z = np.load(fn)
    if 'enc' not in z.files:
        return {k: z[k] for k in z.files}
    enc = str(z['enc'])
    if enc == 'delta2':
        return _delta2(fn, z)
    if enc != 'delta1':
        raise ValueError('%s: unknown encoding %r' % (fn, enc))
    out = {}
    for k in z.files:
        if k.startswith('u') and k.endswith('_first'):
            u = k[1:-6]
            f = z[k]
            if len(f) == 0:
                out['unit' + u] = np.zeros((0, 3), dtype=np.int64)
                continue
            h = np.concatenate(([f[0] // 1000], f[0] // 1000 + np.cumsum(z['u%s_dh' % u].astype(np.int64))))
            c = np.concatenate(([f[1]], f[1] + np.cumsum(z['u%s_dc' % u])))
            t = np.concatenate(([f[2]], f[2] + np.cumsum(z['u%s_dt' % u])))
            out['unit' + u] = np.stack([h * 1000, c, t], axis=1)
        elif k == 'enc' or k.startswith('u') and k[1:2].isdigit():
            continue
        else:
            out[k] = z[k]
    return out


def _delta2(fn, z):
    out = {}
    live = z['live'] if 'live' in z.files else np.zeros((0, 3), dtype=np.int64)
    for k in z.files:
        if k.startswith('u') and k.endswith('_first'):
            u = k[1:-6]
            f = z[k]
            if len(f) == 0:
                out['unit' + u] = np.zeros((0, 3), dtype=np.int64)
                continue
            c = np.concatenate(([f[1]], f[1] + np.cumsum(z['u%s_dc' % u].astype(np.int64))))
            t = np.concatenate(([f[2]], f[2] + np.cumsum(z['u%s_dt' % u].astype(np.int64))))
            # host = counter / helper + offset.  The slope is the helper's own rate (good to ppm:
            # 60 us over a chunk); the offset is the median of live's (host - counter / helper),
            # which a stall delays only now and then (a fitted slope through live was thrown
            # 0.3 s off by them, 2026-12-10).  The first row keeps its recorded host time exactly.
            a = 1e9 / float(z['helper_hz'][0])
            if len(live):
                off = np.median(live[:, 0].astype(np.float64) - live[:, 1].astype(np.float64) * a)
                h = np.round(off + t.astype(np.float64) * a).astype(np.int64)
            else:
                h = f[0] + np.round((t - t[0]) * a).astype(np.int64)
            h[0] = f[0]
            out['unit' + u] = np.stack([h, c, t], axis=1)
        elif k == 'enc' or (k.startswith('u') and k[1:2].isdigit()):
            continue
        else:
            out[k] = z[k]
    return out
