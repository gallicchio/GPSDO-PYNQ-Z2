#!/usr/bin/env python3
"""Read-only: count beat and pps edges on every unit over a window.

    ./pynq-run chan_status.py [seconds]

Attaches to the loaded overlay (download=False) and only clears and reads the
edge counters. Changes nothing else on the board.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import driver                                            # noqa: F401,E402
from driver import attach, N_BEAT                        # noqa: E402
from driver.dmtd import classify_beat_rate               # noqa: E402
from driver.dmtd_constants import PPS_SLOT               # noqa: E402
from pynq import Overlay                                 # noqa: E402

win = float(sys.argv[1]) if len(sys.argv) > 1 else 5.0
d = attach(Overlay(os.path.join(HERE, 'dmtd_top.bit'), download=False))
print('helper alive:', d.alive)
d.clear()
time.sleep(win)
beats = [d.edge_count(n) for n in range(N_BEAT)]
pps = [None if PPS_SLOT[n] is None else d.edge_count(PPS_SLOT[n])
       for n in range(N_BEAT)]
print('window %.1f s' % win)
for n in range(N_BEAT):
    rate = beats[n] / win
    kind, what = classify_beat_rate(rate)
    p = '-' if pps[n] is None else str(pps[n])
    print('unit %2d  beat %8d edges  %9.1f /s  %-8s  pps %s  | %s'
          % (n + 1, beats[n], rate, kind, p, what))
