#!/usr/bin/env python3
"""temps.py's reading -- the board's eight TMP1075s and the 1-Wire probes -- in a loop.

    ./pynq-run temps_loop.py OUT_FILE [PERIOD_S]       # default 60 s

Appends "<UTC> T 0x48=... | PROBE <rom>=..." to OUT_FILE every PERIOD_S, writes its pid to
OUT_FILE's directory as temps.pid.  temps.py run once a minute cost ~18 s of CPU each time
(importing pynq and parsing the overlay), on the core the recorder's writer needs; this pays
that once.  The reads are temps.py's: the TMP1075s only read, the DS2482 reset and searched.

gpsdo_week.sh restarts it if OUT_FILE goes stale (an I2C transfer can hang for good in pynq's
XIic_Send).  It reads nothing while the PL does not hold dmtd_top.bit.

The AXI IIC core is soft-reset (SOFTR <- 0xA: the core only, nothing goes on the bus) at the
start of every read.  On the roof, 2026-12-11 20:17Z, a DS2482 busy timeout left the core with
MSMS set and 4 bytes in its TX FIFO on an idle bus; XIic_Send then waits forever for bus-busy,
and every restart hung at its first read until the core was reset by hand at 20:32Z.  This
process is the only one using the bus while the recorder runs (heater.py and bringup.py only at
start and stop).

A transfer can still hang in XIic_Send/XIic_Recv's wait for bus-busy (four times 2026-12-11
20:17Z-01:20Z, three with the core in master receive and the bus idle): most likely the process
(nice 10, on a CPU the recorder's writer keeps busy) is preempted between setting MSMS and its
first look at the status register, and a short (NACKed) transfer starts and ends unseen.  That
is a C loop without a timeout, so a watchdog thread (cffi releases the GIL during the call)
ends the process when one transfer has run 10 s or one whole read 45 s (a read takes ~2 s),
after resetting the core; gpsdo_week.sh starts it again within a minute.  Without the watchdog
a hang cost ~6 min of temperatures (the supervisor's 5-min staleness check); with it, ~2 min.
"""
import os
import sys
import threading
import time

# the pid first: importing pynq takes ~20 s, and the supervisor must be able to find us
open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), 'temps.pid'), 'w').write('%d\n' % os.getpid())
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import driver                                            # noqa: F401,E402
from driver.i2c_devices import (PynqBus, read_all_thermometers, DS2482,  # noqa: E402
                                DS18B20)
from pynq import Overlay, PL                             # noqa: E402

SOFTR = 0x40                                             # AXI IIC soft reset register
XFER_LIMIT = 10.0                                        # s: one transfer takes ~1 ms
READ_LIMIT = 45.0                                        # s: one whole read takes ~2 s
busy = {'xfer': None, 'read': None}                      # time.monotonic() at the start, or None
ol = bus = None


def reset_iic(ip):
    """Reset the AXI IIC core's state machine and FIFOs (the core only: no bus traffic)."""
    ip.mmio.write(SOFTR, 0xA)
    time.sleep(0.01)


class GuardedBus(PynqBus):
    """PynqBus with each transfer timed for the watchdog."""

    def _timed(self, f, *a):
        busy['xfer'] = time.monotonic()
        try:
            return f(*a)
        finally:
            busy['xfer'] = None

    def write(self, addr, data):
        return self._timed(PynqBus.write, self, addr, data)

    def read(self, addr, n):
        return self._timed(PynqBus.read, self, addr, n)

    def write_read(self, addr, data, n):
        return self._timed(PynqBus.write_read, self, addr, data, n)


def watchdog():
    while True:
        time.sleep(1.0)
        now, x, r = time.monotonic(), busy['xfer'], busy['read']
        if x is not None and now - x > XFER_LIMIT:
            why = 'one I2C transfer stuck %.0f s' % (now - x)
        elif r is not None and now - r > READ_LIMIT:
            why = 'one read stuck %.0f s' % (now - r)
        else:
            continue
        try:
            sys.stderr.write('%s temps_loop watchdog: %s; IIC core reset, exiting (the supervisor '
                             'restarts it)\n' % (time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), why))
            sys.stderr.flush()
            if ol is not None:
                reset_iic(ol.axi_iic_0)
        finally:
            os._exit(3)


threading.Thread(target=watchdog, name='watchdog', daemon=True).start()
out = sys.argv[1]
period = float(sys.argv[2]) if len(sys.argv) > 2 else 60.0
while True:
    t0 = time.time()
    stamp = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t0))
    if not str(PL.bitfile_name).endswith('dmtd_top.bit'):
        line = 'PL holds %s: not read' % PL.bitfile_name
        ol = bus = None
    else:
        if bus is None:
            ol = Overlay(os.path.join(HERE, 'dmtd_top.bit'), download=False)
            bus = GuardedBus(ol.axi_iic_0)
        busy['read'] = time.monotonic()
        reset_iic(ol.axi_iic_0)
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
        busy['read'] = None
        line = ' '.join(parts)
    with open(out, 'a') as f:
        f.write('%s %s\n' % (stamp, line))
    time.sleep(max(1.0, period - (time.time() - t0)))
