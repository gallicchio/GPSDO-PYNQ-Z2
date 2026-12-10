#!/usr/bin/env python3
"""Read-only status of every attached Leo Bodnar unit, over libusb (lb_usb.py).

    sudo python3 lb_read.py

Only GET_FEATURE reads: the Mini's feature report 0 (frequency, outputs, drive)
and the LBE-1421's report 0x4B. Nothing is sent to any unit: no SET_FEATURE,
no UBX stream enable.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lb_usb                                            # noqa: E402

lb = lb_usb.lb
try:
    devs = lb.find_devices()
except lb.HIDError as exc:
    print('no Leo Bodnar units:', exc)
    sys.exit(0)

for path, pid in devs:
    print('== %s  %s (1dd2:%04x)' % (path, lb.MODEL_NAMES[pid], pid))
    fd = lb.os.open(path, os.O_RDWR)
    try:
        if pid == lb.PID_MINI:
            f = lb.feat_get(fd, 0)
            print('   OUT1 frequency : %s Hz' % lb.mini_decode_frequency(f))
            print('   outputs enabled: %s' % (f[0] != 0))
            print('   drive          : %d mA' % (((f[1] & 0x03) + 1) * 8))
        else:
            st = lb.m142x_get_status(fd)
            for k in sorted(st):
                print('   %-16s %s' % (k, st[k]))
    finally:
        lb.os.close(fd)
