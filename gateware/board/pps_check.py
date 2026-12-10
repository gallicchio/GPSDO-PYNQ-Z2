#!/usr/bin/env python3
"""Read-only: every pps input's edges for a while, by their PS-domain timestamps.

    ./pynq-run pps_check.py [seconds]

Polls the twelve pps slots (P1..P12) about once a millisecond and keeps every
change of the edge count with the slot's PS-clock timestamp (100 MHz, so 10 ns
steps; the PS clock is only good to +/-50 ppm, which is +/-50 us per second).
Prints, per input: edges, intervals (mean, rms, min, max), and each input's
pulse time relative to the first input that has pulses, folded to +/-0.5 s.
Saves the raw rows to pps_<UTC>.npz. Changes nothing on the board.
"""
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import driver                                            # noqa: F401,E402
from driver import attach, N_BEAT                        # noqa: E402
from driver.dmtd_constants import PPS_SLOT               # noqa: E402
from pynq import Overlay                                 # noqa: E402

PS_HZ = 100e6
secs = float(sys.argv[1]) if len(sys.argv) > 1 else 15.0
d = attach(Overlay(os.path.join(HERE, 'dmtd_top.bit'), download=False))
units = [n + 1 for n in range(N_BEAT) if PPS_SLOT[n] is not None]
slots = {u: PPS_SLOT[u - 1] for u in units}
last = {u: d.ps_channel(slots[u])[0] for u in units}
rows = {u: [] for u in units}
t_end = time.time() + secs
while time.time() < t_end:
    for u in units:
        c, ts = d.ps_channel(slots[u])
        if c != last[u]:
            rows[u].append((time.time(), c - last[u], ts))
            last[u] = c
    time.sleep(0.001)

stamp = time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())
np.savez(os.path.join(HERE, 'pps_%s.npz' % stamp),
         **{'P%d' % u: np.array(rows[u], dtype=float).reshape(-1, 3) for u in units})
print('window %.0f s, saved pps_%s.npz' % (secs, stamp))
ref = None
for u in units:
    r = rows[u]
    n_edges = sum(int(x[1]) for x in r)
    if len(r) < 2:
        print('P%-2d  %3d edges' % (u, n_edges)
              + ('  at host %s' % ', '.join(time.strftime('%H:%M:%S', time.gmtime(x[0]))
                                            for x in r) if r else ''))
        continue
    ts = np.array([x[2] for x in r]) / PS_HZ
    dt = np.diff(ts)
    multi = sum(1 for x in r if x[1] > 1)
    if ref is None:
        ref = (u, ts[-1])
    off = (ts[-1] - ref[1] + 0.5) % 1.0 - 0.5
    print('P%-2d  %3d edges  interval %.6f s  rms %6.2f us  min %.6f  max %.6f'
          '  %s  vs P%d %+9.3f ms'
          % (u, n_edges, dt.mean(), dt.std() * 1e6, dt.min(), dt.max(),
             ('%d polls saw >1 edge' % multi) if multi else '1 edge per poll',
             ref[0], off * 1e3))
