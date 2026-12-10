#!/usr/bin/env python3
"""Hours of every transition on a few units, without a break, beside the long run.

    setsid nohup nice -n 5 ./pynq-run cont_record.py HOURS CHUNK_S UNIT... > cont.log 2>&1 &
    e.g.  ... cont_record.py 4 60 1 2 10 11
    touch cont_<UTC>/stop        # ends it at the next chunk

Why.  beats.py record keeps every transition in a Python list and saves it at the end,
so a recording is at most ~300 s on four units (the PYNQ's 512 MB), and restarting it
costs ~40 s.  The long run therefore has two kinds of data: 300 s recordings (TDEV and
ADEV to ~100 s) and a 20 s recording every 5 min (from 300 s up).  Nothing covers
100-300 s, and the two ADEV curves are at different bandwidths.  This records one
unbroken stretch: the same poll loop as beats.py, but the rows go into array.array
columns, and every CHUNK_S they are written as cont_<UTC>/chunk_NNNNN.npz in beats.py's
format (unit<n>: rows of host ns, count, timestamp).  Writing one takes tens of ms, so
the gaps are a few beats a minute.  The core's timestamps are one free-running counter,
so the chunks join.

It only reads the core: no I2C, no Si5351, no PL load (download=False).  So it can run
while night3_revb.sh records.  The two busy loops each take one of the Zynq's two cores,
and nice 5 makes this one give way to the long run's.
"""
import array
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def main(hours, chunk, units):
    import driver                                          # noqa: F401
    from driver import attach
    from driver.dmtd_constants import REG_CHAN0, CHAN_STRIDE, OFF_COUNT, OFF_TS_LO, OFF_TS_HI
    from pynq import Overlay
    ol = Overlay(os.path.join(HERE, 'dmtd_top.bit'), download=False)
    core = attach(ol)
    rd = core.mmio.read
    base = [REG_CHAN0 + (u - 1) * CHAN_STRIDE for u in units]
    out = os.path.join(HERE, 'cont_' + time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()))
    os.makedirs(out)
    if os.environ.get('SUDO_UID'):         # pynq-run is root: let xilinx (bell's rsync) remove
        os.chown(out, int(os.environ['SUDO_UID']), int(os.environ['SUDO_GID']))
    stop = os.path.join(out, 'stop')
    helper0 = core.settle_helper()
    wall0, mono0 = time.time(), time.monotonic_ns()
    t_stop = mono0 + int(hours * 3600e9)
    meta = dict(units=units, hours=hours, chunk_s=chunk, wall0=wall0, mono0=mono0, helper0=helper0)
    json.dump(meta, open(os.path.join(out, 'meta.json'), 'w'), indent=1)
    print('recording from %.3f into %s, helper %.3f Hz' % (wall0, out, helper0), flush=True)
    prev = [None] * len(units)
    n = 0
    while True:
        cols = [(array.array('q'), array.array('q'), array.array('q')) for _ in units]
        t_end = min(time.monotonic_ns() + int(chunk * 1e9), t_stop)
        loops = 0
        while True:
            now = time.monotonic_ns()
            if now > t_end:
                break
            loops += 1
            for i, b in enumerate(base):
                c0 = rd(b + OFF_COUNT)
                if c0 == prev[i]:
                    continue
                lo = rd(b + OFF_TS_LO)
                hi = rd(b + OFF_TS_HI)
                if rd(b + OFF_COUNT) != c0:
                    continue                   # changed under the read: next loop
                prev[i] = c0
                c = cols[i]
                c[0].append(now)
                c[1].append(c0)
                c[2].append((hi << 32) | lo)
        z = {'unit%d' % u: np.stack([np.frombuffer(a, dtype=np.int64) for a in cols[i]], axis=1)
             for i, u in enumerate(units)}
        z['wall0'] = np.array([wall0])
        z['mono0'] = np.array([mono0], dtype=np.int64)
        z['helper_hz'] = np.array([helper0])
        z['loops'] = np.array([loops])
        np.savez(os.path.join(out, 'chunk_%05d.npz' % n), **z)
        print('chunk %d: %d polls (%.0f us each); updates %s' % (
            n, loops, chunk * 1e6 / max(1, loops), [len(c[0]) for c in cols]), flush=True)
        n += 1
        if time.monotonic_ns() >= t_stop or os.path.exists(stop):
            break
    meta.update(chunks=n, end=time.time(), helper1=core.settle_helper())
    json.dump(meta, open(os.path.join(out, 'meta.json'), 'w'), indent=1)
    open(os.path.join(out, 'done'), 'w').write('%d\n' % n)
    print('done: %d chunks, helper %.3f Hz at the end' % (n, meta['helper1']), flush=True)


if __name__ == '__main__':
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    main(float(sys.argv[1]), float(sys.argv[2]), [int(u) for u in sys.argv[3:]])
