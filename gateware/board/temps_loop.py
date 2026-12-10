#!/usr/bin/env python3
"""temps.py's reading -- the board's eight TMP1075s and the 1-Wire probes -- in a loop.

    ./pynq-run temps_loop.py OUT_FILE [PERIOD_S]       # default 60 s

Appends "<UTC> T 0x48=... | PROBE <rom>=..." to OUT_FILE every PERIOD_S, writes its pid to
OUT_FILE's directory as temps.pid.  temps.py run once a minute cost ~18 s of CPU each time
(importing pynq and parsing the overlay), on the core the recorder's writer needs; this pays
that once.  The reads are temps.py's: the TMP1075s only read, the DS2482 reset and searched.

gpsdo_week.sh restarts it if OUT_FILE goes stale (an I2C transfer can hang for good in pynq's
XIic_Send).  It reads nothing while the PL does not hold dmtd_top.bit.
"""
import os
import sys
import time

# the pid first: importing pynq takes ~20 s, and the supervisor must be able to find us
open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), 'temps.pid'), 'w').write('%d\n' % os.getpid())
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import driver                                            # noqa: F401,E402
from driver.i2c_devices import (PynqBus, read_all_thermometers, DS2482,  # noqa: E402
                                DS18B20)
from pynq import Overlay, PL                             # noqa: E402

out = sys.argv[1]
period = float(sys.argv[2]) if len(sys.argv) > 2 else 60.0
ol = bus = None
while True:
    t0 = time.time()
    stamp = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t0))
    if not str(PL.bitfile_name).endswith('dmtd_top.bit'):
        line = 'PL holds %s: not read' % PL.bitfile_name
        ol = bus = None
    else:
        if bus is None:
            ol = Overlay(os.path.join(HERE, 'dmtd_top.bit'), download=False)
            bus = PynqBus(ol.axi_iic_0)
        parts = ['T'] + ['0x%02X=%s' % (a, 'NA' if t is None else '%.4f' % t)
                         for a, t in read_all_thermometers(bus)]
        parts.append('| PROBE')
        try:
            br = DS2482(bus)
            br.reset()
            br.write_config(apu=True)
            probes = DS18B20(br)
            roms = probes.search()
            if roms:
                probes.convert_all()
            for rom in roms:
                try:
                    parts.append('%016X=%.4f' % (rom, probes.read_c(rom)))
                except Exception:
                    parts.append('%016X=NA' % rom)
        except Exception as e:                       # the bridge or the bus misbehaving
            parts.append('ERROR=%s' % str(e).replace(' ', '_')[:60])
        line = ' '.join(parts)
    with open(out, 'a') as f:
        f.write('%s %s\n' % (stamp, line))
    time.sleep(max(1.0, period - (time.time() - t0)))
