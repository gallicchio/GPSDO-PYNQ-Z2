#!/usr/bin/env python3
"""Program the helper (CLK0) to another frequency, for a beat-frequency test; everything
else (HO on CLK2, the drives, integer MultiSynth 80, fractional PLLA) as the standard image.

    ./pynq-run helper_set.py 10002490      # helper in Hz: a 2490 Hz beat on a 10 MHz input
    ./pynq-run helper_set.py standard      # the driver's F_HELPER (10 001 234.4 Hz)

The helper stays within 10.0003-10.005 MHz: above 10 MHz (the beat's sign, and the FPGA's
clock input), and a beat of at most 5 kHz, which beats.py's polling still follows on six
units.  It prints the PLLA ratio, the lock, one second of helper slips (re-programming up to
three times, as bringup.py does) and the helper as the core measures it.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import driver                                            # noqa: F401,E402
from driver import attach, F_HELPER                      # noqa: E402
from driver.i2c_devices import PynqBus, Si5351, Si5351Config   # noqa: E402
from pynq import Overlay                                 # noqa: E402

if len(sys.argv) != 2:
    raise SystemExit(__doc__)
f = F_HELPER if sys.argv[1] == 'standard' else float(sys.argv[1])
if not 10_000_300 <= f <= 10_005_000:
    raise SystemExit('keep the helper within 10.0003-10.005 MHz (asked %.1f Hz)' % f)
ol = Overlay(os.path.join(HERE, 'dmtd_top.bit'), download=False)
core = attach(ol)
si = Si5351(PynqBus(ol.axi_iic_0))
cfg = Si5351Config(f_helper=f, rev=si.board_rev())
for attempt in range(4):
    si.program(cfg)
    t0 = time.time()
    while time.time() - t0 < 1.0 and not si.lock_status():
        time.sleep(0.02)
    time.sleep(0.5)
    sl = core.helper_slips(1.0)
    clean = sl is not None and sl[0] < 2.0
    print('PLLA %d + %d/%d -> CLK0 %.4f Hz; lock %s; slips %s' % (
        cfg.a, cfg.b, cfg.c, cfg.expected()[0], si.lock_status(),
        'n/a' if sl is None else '%d (%.1f/s)' % (sl[1], sl[0])))
    if clean:
        break
print('helper %.3f Hz (core)' % core.settle_helper())
sys.exit(0 if clean else 1)
