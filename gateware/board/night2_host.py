#!/usr/bin/env python3
"""Night 2's bench side, on the computer that drives the instruments (bell): once a minute,
the E3646A's two outputs (output 1 the PYNQ at 12 V, output 2 the heater jack at 12 V) and
+3V3_A on the SDS2104X's CH1 (a 10x probe), into night2_host.csv beside this file (or CSV).

    python3 night2_host.py END_EPOCH [CSV]   # run with nohup; stops at END_EPOCH

Read only: it changes no setting.  It needs ~/mudd/lab-instrument-control, and the bench
claims E3646A@A9PUYBUD:1/:2 and SDS2104X:1 held by GPSDO-PYNQ-Z2.  A failed reading is
written as blank and the run goes on.
"""
import csv, os, sys, time
LIC = os.path.expanduser('~/mudd/lab-instrument-control')
sys.path[:0] = [LIC, os.path.join(LIC, 'hp'), os.path.join(LIC, 'siglent')]
from agilent_E36xxA import AgilentE36xxA                                   # noqa: E402
from siglent_SDS2104X import SDS2104X, USB_VENDOR, USB_PRODUCT              # noqa: E402
from scpi_link import usbtmc_node                                           # noqa: E402

PORT = '/dev/serial/by-id/usb-FTDI_FT232R_USB_UART_A9PUYBUD-if00-port0'
end = float(sys.argv[1])
out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   sys.argv[2] if len(sys.argv) > 2 else 'night2_host.csv')
new = not os.path.exists(out)
with open(out, 'a', newline='') as f:
    w = csv.writer(f)
    if new:
        w.writerow(['unix', 'utc', 'pynq_V', 'pynq_A', 'heater_V', 'heater_A', 'heater_mode',
                    'v3v3_a_mean_V', 'v3v3_a_pkpk_V'])
    while time.time() < end:
        t0 = time.time()
        row = [round(t0, 1), time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t0))]
        try:
            with AgilentE36xxA(serial=PORT) as ps:
                v1, i1 = ps.measure(out=1)
                v2, i2 = ps.measure(out=2)
                row += ['%.4f' % v1, '%.4f' % i1, '%.4f' % v2, '%.4f' % i2, ps.mode(2)]
        except Exception:
            row += [''] * 5
        try:
            with SDS2104X(usb=usbtmc_node(USB_VENDOR, USB_PRODUCT)) as s:
                row += ['%.5f' % s.pava('MEAN', 1), '%.5f' % s.pava('PKPK', 1)]
        except Exception:
            row += [''] * 2
        w.writerow(row)
        f.flush()
        time.sleep(max(0.0, 60.0 - (time.time() - t0)))
