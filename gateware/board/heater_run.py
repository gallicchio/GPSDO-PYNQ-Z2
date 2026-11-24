#!/usr/bin/env python3
"""The heater off, then fully on, then off again, with the board logged throughout.

    ./pynq-run heater_run.py PRE ON POST      # seconds: e.g. 30 240 60

Rev B bring-up, 2026-11-23.  Every ~8 s one line: the UTC time, the state, the
eight TMP1075s (0x48..0x4F), the DAC's register, and the helper's slips in 1 s
(the core's pair register).  The heater is driven only fully on or fully off
(Heater.on / Heater.off), and it is switched off on the way out whatever happens,
SIGHUP and SIGTERM included, so a dropped SSH session cannot leave it on.
"""
import os
import signal
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import driver                                                      # noqa: F401,E402
from driver import attach                                          # noqa: E402
from driver.i2c_devices import PynqBus, MCP4725, Heater, read_all_thermometers  # noqa: E402
from pynq import Overlay                                           # noqa: E402


def leave(signum, frame):
    raise SystemExit('signal %d' % signum)


def main():
    pre, on_s, post = (float(x) for x in sys.argv[1:4])
    for sig in (signal.SIGHUP, signal.SIGTERM):
        signal.signal(sig, leave)
    ol = Overlay(os.path.join(HERE, 'dmtd_top.bit'), download=False)
    core = attach(ol)
    bus = PynqBus(ol.axi_iic_0)
    h = Heater(MCP4725(bus))
    h.off()
    state, t0 = 'off', time.time()
    try:
        while True:
            t = time.time() - t0
            if state == 'off' and t >= pre:
                h.on()
                state = 'on'
            elif state == 'on' and t >= pre + on_s:
                h.off()
                state = 'after'
            if t >= pre + on_s + post:
                break
            temps = ' '.join('%.4f' % c if c is not None else 'NA'
                             for _, c in read_all_thermometers(bus))
            d = h.dac.read()
            sl = core.helper_slips(1.0)
            print('%.1f %-5s %s  code=%d pd=%d  slips=%s'
                  % (time.time(), state, temps, d['code'], d['pd'],
                     'NA' if sl is None else '%d+%d' % (sl[1], sl[2])), flush=True)
            time.sleep(max(0.0, 8.0 - (time.time() - t0 - t)))
    finally:
        h.off()
        d = h.dac.read()
        print('%.1f end: heater off, DAC code=%d pd=%d' % (time.time(), d['code'], d['pd']),
              flush=True)


if __name__ == '__main__':
    main()
