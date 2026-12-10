#!/usr/bin/env python3
'''
leo-bodnar-control.py over libusb, for kernels built without hidraw (the PYNQ-Z2's
5.15.19-xilinx-v2022.1 has CONFIG_HID and CONFIG_USB_HID but not CONFIG_HIDRAW, so
/dev/hidraw* never appears).

Usage is exactly leo-bodnar-control.py's, plus --serial to pick one unit when two
of the same model are attached (the two LBE-1421s):

    sudo python3 lb_usb.py --list
    sudo python3 lb_usb.py                         # status of every unit
    sudo python3 lb_usb.py --serial 0C7BB80E50E2   # status of one unit
    sudo python3 lb_usb.py --serial 0C7BB80E50E2 --freq2 10000000 --pps on

How: leo-bodnar-control.py (next to this file) is loaded unchanged, and only its
four device-access functions are replaced -- find_devices, feat_get, feat_set,
read_input -- plus os.open/os.close as seen from inside that module. Feature
reports become the same HID class requests the kernel's usbhid sends for hidraw:

    GET_REPORT  bmRequestType 0xA1, bRequest 0x01, wValue 0x0300 | report_id
    SET_REPORT  bmRequestType 0x21, bRequest 0x09, wValue 0x0300 | report_id
    wIndex = the HID interface number, wLength = 60

with report ID 0 (the Mini) handled as usbhid does: the leading ID byte is not
sent, and is not in what comes back. Input reports are read from the HID
interface's interrupt-IN endpoint.

While a unit is open, usbhid is detached from its HID interface (only that
interface: an LBE-1421's CDC serial port, /dev/ttyACMn, is untouched) and is
re-attached on close, unless LB_KEEP_DETACHED=1 is in the environment. Each re-attach
makes the kernel print a "hid-generic ... hiddev" line. The GPSDO board's PYNQ polls every
20 s, which flooded its kernel log, and its kernel has no hidraw, so usbhid is no use there.
It sets LB_KEEP_DETACHED=1: usbhid stays detached, so later opens have nothing to detach.
'''
import importlib.util
import os
import sys

import usb.core
import usb.util

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    'lbctl', os.path.join(HERE, 'leo-bodnar-control.py'))
lb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lb)

REPORT_SIZE = lb.REPORT_SIZE
FEATURE = 0x0300
TIMEOUT_MS = 1000

_serial_filter = None
_handles = {}            # fake fd -> _Unit
_next_fd = [1000]


def _usb_path(dev):
    return '%d-%s' % (dev.bus, '.'.join(str(p) for p in (dev.port_numbers or ())))


def _serial(dev):
    try:
        return usb.util.get_string(dev, dev.iSerialNumber) or '?'
    except (usb.core.USBError, ValueError):
        return '?'


def _all_units():
    '''Every attached Leo Bodnar device as (dev, pid, serial, usb path).'''
    out = []
    for dev in usb.core.find(find_all=True, idVendor=lb.VID_LBE):
        out.append((dev, dev.idProduct, _serial(dev), _usb_path(dev)))
    out.sort(key=lambda u: u[3])
    return out


class _Unit:
    def __init__(self, dev):
        self.dev = dev
        cfg = dev.get_active_configuration()
        intf = None
        for i in cfg:
            if i.bInterfaceClass == 3:          # HID
                intf = i
                break
        if intf is None:
            raise lb.HIDError('no HID interface on %s' % _usb_path(dev))
        self.intf = intf.bInterfaceNumber
        self.ep_in = usb.util.find_descriptor(
            intf, custom_match=lambda e: usb.util.endpoint_direction(
                e.bEndpointAddress) == usb.util.ENDPOINT_IN)
        self.reattach = False
        if dev.is_kernel_driver_active(self.intf):
            dev.detach_kernel_driver(self.intf)
            self.reattach = True
        usb.util.claim_interface(dev, self.intf)

    def close(self):
        try:
            usb.util.release_interface(self.dev, self.intf)
        finally:
            if self.reattach and os.environ.get('LB_KEEP_DETACHED') != '1':
                try:
                    self.dev.attach_kernel_driver(self.intf)
                except usb.core.USBError:
                    pass
            usb.util.dispose_resources(self.dev)


def _unit(fd):
    return _handles[fd]


def find_devices(preferred_pid=None):
    '''Same contract as the hidraw version: a list of (path, pid). The "path" is
    usb:<bus-ports>:<serial>, which _os_open below understands.'''
    found = []
    for dev, pid, serial, path in _all_units():
        if pid not in lb.MODEL_NAMES:
            continue
        if preferred_pid is not None and pid != preferred_pid:
            continue
        if _serial_filter is not None and serial != _serial_filter:
            continue
        found.append(('usb:%s:%s' % (path, serial), pid))
    if not found:
        bits = []
        if preferred_pid is not None:
            bits.append('PID 0x%04x' % preferred_pid)
        if _serial_filter is not None:
            bits.append('serial %s' % _serial_filter)
        raise lb.HIDError('no Leo Bodnar device found over USB%s'
                          % ((' with ' + ', '.join(bits)) if bits else ''))
    return found


def feat_get(fd, report_id):
    u = _unit(fd)
    data = bytes(u.dev.ctrl_transfer(0xA1, 0x01, FEATURE | report_id, u.intf,
                                     REPORT_SIZE, TIMEOUT_MS))
    return data.ljust(REPORT_SIZE, b'\x00')


def feat_set(fd, report_id, payload):
    u = _unit(fd)
    data = bytearray(bytes(payload).ljust(REPORT_SIZE, b'\x00')[:REPORT_SIZE])
    if report_id != 0:
        data[0] = report_id
    u.dev.ctrl_transfer(0x21, 0x09, FEATURE | report_id, u.intf, bytes(data),
                        TIMEOUT_MS)


def read_input(fd, timeout_s):
    u = _unit(fd)
    if u.ep_in is None:
        return None
    try:
        return bytes(u.ep_in.read(64, max(1, int(timeout_s * 1000))))
    except usb.core.USBTimeoutError:
        return None
    except usb.core.USBError as exc:
        if getattr(exc, 'errno', None) == 110:   # ETIMEDOUT on older pyusb
            return None
        raise


class _OsShim:
    '''os as seen from inside leo-bodnar-control.py: open/close of a "usb:" path
    go to libusb, everything else to the real os module.'''
    def __getattr__(self, name):
        return getattr(os, name)

    @staticmethod
    def open(path, flags, *a):
        if not str(path).startswith('usb:'):
            return os.open(path, flags, *a)
        _, usbpath, serial = path.split(':', 2)
        for dev, pid, ser, p in _all_units():
            if p == usbpath and ser == serial:
                fd = _next_fd[0]
                _next_fd[0] += 1
                _handles[fd] = _Unit(dev)
                return fd
        raise lb.HIDError('%s is gone' % path)

    @staticmethod
    def close(fd):
        u = _handles.pop(fd, None)
        if u is None:
            return os.close(fd)
        u.close()


lb.find_devices = find_devices
lb.feat_get = feat_get
lb.feat_set = feat_set
lb.read_input = read_input
lb.os = _OsShim()


def main():
    global _serial_filter
    argv = sys.argv[1:]
    if '--list' in argv:
        for dev, pid, serial, path in _all_units():
            print('%-12s 1dd2:%04x  %-10s serial %s'
                  % (path, pid, lb.MODEL_NAMES.get(pid, 'unknown model'), serial))
        return 0
    if '--serial' in argv:
        i = argv.index('--serial')
        _serial_filter = argv[i + 1]
        del argv[i:i + 2]
    sys.argv[1:] = argv
    return lb.main()


if __name__ == '__main__':
    sys.exit(main())
