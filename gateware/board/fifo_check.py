#!/usr/bin/env python3
"""Gateware 1.2's event FIFO against the per-channel registers, on real edges.  Read-only.

    ./pynq-run fifo_check.py [SECONDS]          # default 20

Stop the recorder first: the FIFO has one reader, and two would each see part of the stream.

For SECONDS it drains the FIFO as week_record.py does and, every ~20 ms, reads every beat's
latched (count, timestamp) registers.  Then, per unit:
  * every latched timestamp read is in the FIFO's stream for that unit, at the same 64-bit
    value (which also checks the unwrapping of the FIFO's 32-bit timestamps);
  * between two register reads, the FIFO holds exactly (count2 - count1) edges for that unit
    in (ts1, ts2]: nothing lost, nothing extra;
and for the stream: the 6-bit sequence numbers run without a gap, FIFO_DROPS does not move,
and the heartbeats are exactly 2^20 helper cycles apart.  Exit 1 on any failure.
"""
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import driver                                            # noqa: F401,E402
from driver import attach                                # noqa: E402
from driver.dmtd_constants import (REG_VERSION, REG_FIFO_COUNT, REG_FIFO_LO, REG_FIFO_HI,  # noqa: E402
                                   REG_FIFO_DROPS, REG_FIFO_MAX, REG_LIVE_LO, REG_LIVE_HI,
                                   REG_CHAN0, CHAN_STRIDE, OFF_COUNT, OFF_TS_LO, OFF_TS_HI)
from pynq import Overlay                                 # noqa: E402

secs = float(sys.argv[1]) if len(sys.argv) > 1 else 20.0
core = attach(Overlay(os.path.join(HERE, 'dmtd_top.bit'), download=False))
A = core.mmio.array
v = int(A[REG_VERSION >> 2])
if ((v >> 24) & 0xFF, (v >> 16) & 0xFF) < (1, 2):
    sys.exit('gateware %d.%d has no event FIFO' % ((v >> 24) & 0xFF, (v >> 16) & 0xFF))
KCNT, KLO, KHI = REG_FIFO_COUNT >> 2, REG_FIFO_LO >> 2, REG_FIFO_HI >> 2
NMAX = 8192
IDX = np.empty(2 * NMAX, dtype=np.intp)
IDX[0::2], IDX[1::2] = KLO, KHI


def drain_once():
    c = int(A[KCNT])
    if c >> 31:
        return None
    k = c & 0xFFFF
    if k == 0:
        if c >> 30 & 1:
            return np.zeros(0, dtype=np.uint32)
        k = 1
    w = A[IDX[:2 * min(k, NMAX)]]
    bad = np.flatnonzero(w[1::2] == 0xFFFFFFFF)
    return w[:2 * int(bad[0])] if len(bad) else w


def live64():
    while True:
        lo0, hi, lo1 = int(A[REG_LIVE_LO >> 2]), int(A[REG_LIVE_HI >> 2]), int(A[REG_LIVE_LO >> 2])
        if lo0 == lo1:
            return (hi << 32) | lo0


def reg(u):
    b = (REG_CHAN0 + (u - 1) * CHAN_STRIDE) >> 2
    while True:
        c0 = int(A[b + (OFF_COUNT >> 2)])
        lo, hi = int(A[b + (OFF_TS_LO >> 2)]), int(A[b + (OFF_TS_HI >> 2)])
        if int(A[b + (OFF_COUNT >> 2)]) == c0:
            return c0, (hi << 32) | lo


while True:                                              # the backlog: not ours
    w = drain_once()
    if w is not None and len(w) == 0:
        break
    if w is None:
        time.sleep(0.01)
drops0 = int(A[REG_FIFO_DROPS >> 2])
anchor = live64()
blocks, samples = [], []
t_end = time.time() + secs
t_next = 0.0
while time.time() < t_end:
    w = drain_once()
    if w is not None and len(w):
        blocks.append(w)
    if time.time() >= t_next:
        t_next = time.time() + 0.02
        for u in range(1, 14):
            c, t = reg(u)
            samples.append((u, c, t))
    time.sleep(0.001)
time.sleep(0.05)
while True:                                              # everything up to the last sample
    w = drain_once()
    if w is None or len(w) == 0:
        break
    blocks.append(w)
drops1 = int(A[REG_FIFO_DROPS >> 2])
fmax = int(A[REG_FIFO_MAX >> 2])

w = np.concatenate(blocks)
lo, hi = w[0::2].astype(np.int64), w[1::2].astype(np.int64)
d = np.empty(len(lo), dtype=np.int64)
d[0] = 0
d[1:] = (lo[1:] - lo[:-1]) % (1 << 32)
ts = anchor + (((int(lo[0]) - (anchor & 0xFFFFFFFF) + (1 << 31)) % (1 << 32)) - (1 << 31)) + np.cumsum(d)
seq = hi >> 26
gaps = int(np.count_nonzero(np.diff(seq) % 64 != 1))
hb = ts[((hi >> 13) & 1).astype(bool)]
hbd = np.unique(np.diff(hb))
fails = []
print('%.0f s: %d events (%.0f/s), %d heartbeats (spacings %s), sequence gaps %d, '
      'FIFO_DROPS %d -> %d, FIFO_MAX %d, %d register reads'
      % (secs, len(lo), len(lo) / secs, len(hb), hbd.tolist(), gaps, drops0, drops1, fmax, len(samples)))
if gaps:
    fails.append('sequence gaps')
if drops1 != drops0:
    fails.append('FIFO_DROPS moved')
if len(hb) > 1 and not (len(hbd) == 1 and hbd[0] == 1 << 20):
    fails.append('heartbeat spacing')
S = np.array(samples, dtype=np.int64)
print('unit  FIFO edges  per s   register reads  not in FIFO  count mismatches')
for u in range(1, 14):
    F = np.sort(ts[((hi >> (u - 1)) & 1).astype(bool)])
    s = S[S[:, 0] == u]
    s = s[s[:, 2] >= ts[0]]                              # latched after the stream began
    missing = int(np.count_nonzero(F[np.clip(np.searchsorted(F, s[:, 2]), 0, max(len(F) - 1, 0))] != s[:, 2])) if len(F) else len(s)
    mism = 0
    for k in range(1, len(s)):
        dc = (s[k, 1] - s[k - 1, 1]) % (1 << 32)
        if dc == 0:
            continue
        nf = int(np.count_nonzero((F > s[k - 1, 2]) & (F <= s[k, 2])))
        if nf != dc:
            mism += 1
    print('%4d  %10d  %6.0f  %14d  %11d  %16d' % (u, len(F), len(F) / secs, len(s), missing, mism))
    if missing or mism:
        fails.append('unit %d' % u)
print('PASS' if not fails else 'FAIL: ' + ', '.join(fails))
sys.exit(1 if fails else 0)
