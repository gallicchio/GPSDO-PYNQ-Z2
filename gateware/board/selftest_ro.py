#!/usr/bin/env python3
"""Read-only selftest: attach to the loaded overlay (no download) and run selftest.
It only reads the core and clears its edge counters."""
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import driver                                            # noqa: F401,E402
from driver import attach                                # noqa: E402
from pynq import Overlay                                 # noqa: E402
d = attach(Overlay(os.path.join(HERE, 'dmtd_top.bit'), download=False))
d.selftest(settle=float(sys.argv[1]) if len(sys.argv) > 1 else 2.0, verbose=True, front_end=True)
