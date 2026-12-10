#!/usr/bin/env python3
"""Read-only: how fast can Python poll the core?  pynq's mmio.read() against direct
32-bit indexing of mmio.array (the same single 32-bit loads, without pynq's per-call
checks), timed alone and in a 2 s poll loop of all 13 units like cont_record.py's.

    ./pynq-run mmio_speed.py
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import driver                                              # noqa: F401,E402
from driver import attach                                  # noqa: E402
from driver.dmtd_constants import REG_CHAN0, CHAN_STRIDE, OFF_COUNT, OFF_TS_LO, OFF_TS_HI  # noqa: E402
from pynq import Overlay                                   # noqa: E402

core = attach(Overlay(os.path.join(HERE, 'dmtd_top.bit'), download=False))
rd = core.mmio.read
A = core.mmio.array
print('mmio.array dtype %s, %d words' % (A.dtype, len(A)))
k = (REG_CHAN0 + OFF_COUNT) // 4
for name, f in (('mmio.read', lambda: rd(REG_CHAN0 + OFF_COUNT)), ('array[k]', lambda: int(A[k]))):
    t = time.perf_counter()
    for _ in range(20000):
        f()
    print('%-10s %.2f us per read' % (name, (time.perf_counter() - t) / 20000 * 1e6))
assert rd(REG_CHAN0 + OFF_COUNT) >= 0 and int(A[k]) >= 0

units = list(range(1, 14))
for name in ('mmio.read', 'array'):
    base = [REG_CHAN0 + (u - 1) * CHAN_STRIDE for u in units]
    if name == 'array':
        r = lambda off: int(A[off >> 2])
    else:
        r = rd
    prev = [None] * 13
    upd = [0] * 13
    loops = 0
    t_end = time.monotonic_ns() + 2_000_000_000
    while time.monotonic_ns() < t_end:
        loops += 1
        for i, b in enumerate(base):
            c0 = r(b + OFF_COUNT)
            if c0 == prev[i]:
                continue
            lo = r(b + OFF_TS_LO)
            hi = r(b + OFF_TS_HI)
            if r(b + OFF_COUNT) != c0:
                continue
            prev[i] = c0
            upd[i] += 1
    print('%-10s 13-unit poll %.0f us; updates per unit per s %s' % (
        name, 2e6 / loops, [u // 2 for u in upd]))
