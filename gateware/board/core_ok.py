#!/usr/bin/env python3
"""Read-only: exit 0 if the PL holds dmtd_top.bit and the core's helper is running, else 1.

    ./pynq-run core_ok.py

gpsdo_week.sh asks this before starting the recorder.  After a reboot, boot.py loads
base.bit: reading the DMTD core's registers then would read whatever base.bit has at those
addresses, or hang the bus, so the bitstream's name is checked first, before any register.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pynq import PL, Overlay                       # noqa: E402

name = str(PL.bitfile_name)
if not name.endswith('dmtd_top.bit'):
    print('PL holds %s, not dmtd_top.bit' % name)
    sys.exit(1)
import driver                                      # noqa: F401,E402
from driver import attach                          # noqa: E402
core = attach(Overlay(os.path.join(HERE, 'dmtd_top.bit'), download=False))
h = core.settle_helper()
print('PL holds dmtd_top.bit; helper %.3f Hz' % h)
sys.exit(0 if h > 9e6 else 1)
