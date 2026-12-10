# Leo Bodnar status, read on the board

`gpsdo_week.sh` runs `lb_read.py` every 20 s and appends what it prints to `RUN/lb_status.txt`:
each LBE-1421's `gps_lock`, `pll_locked`, `antenna_ok` and output settings, and the Mini's
frequency and outputs. That times each unit's lock to 20 s.

- **`lb_read.py`** sends nothing that changes a setting. It reads only with GET_FEATURE:
  report 0 on the Mini, 0x4B on the LBE-1421. Never add a SET_FEATURE here.
- **`lb_usb.py`** reaches the units over libusb (`python3-usb`), because the PYNQ v3.0 kernel has
  no `hidraw`. While it reads a unit, it detaches the kernel's `usbhid` from that unit's HID
  interface only (an LBE-1421's CDC serial port is untouched).
  - The board runs it with `LB_KEEP_DETACHED=1`, so `usbhid` is not re-attached afterwards. Each
    re-attach printed a `hid-generic ... hiddev` kernel line, and every 20 s those flooded the
    kernel log within the hour.
- **`leo-bodnar-control.py`** has the protocol: opcodes, report layouts, the Mini's divider
  maths. It is a Python port of the reverse-engineered protocol in
  [bvernoux/lbe-142x](https://github.com/bvernoux/lbe-142x) (MIT licence), and that project's
  notice applies to the parts ported from it. On a desktop with `hidraw`, it is also a
  command-line tool in its own right.

These are the board's copies. The laptop-side versions, with the udev rule for `hidraw`, live
with the GPSDO comparison notes in the author's DroneSDR repository.
