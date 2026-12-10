#!/usr/bin/env python3
"""Load dmtd_top.bit into the PL, and nothing else: no I2C, no Si5351, no heater.

    ./pynq-run load_bit.py

After a soft reboot the PYNQ's boot.py loads base.bit, but the front-end board stays powered:
the Si5351 keeps its settings and the helper keeps running.  So the recorder needs only the
bitstream back, not bringup.py, whose first I2C transfer once hung for good in pynq's
XIic_Send after such a reboot (2026-12-10 05:03Z).  gpsdo_week.sh runs this first and
bringup.py only if the helper is then not running (core_ok.py).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
from pynq import PL, Overlay                       # noqa: E402

ol = Overlay(os.path.join(HERE, 'dmtd_top.bit'))
print('loaded: PL holds %s' % PL.bitfile_name)
sys.exit(0 if str(PL.bitfile_name).endswith('dmtd_top.bit') else 1)
