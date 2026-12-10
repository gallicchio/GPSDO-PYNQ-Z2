#!/usr/bin/env python3
'''
Leo Bodnar GPSDO / Clock Generator Control

Covers the LBE-1420 (single output), LBE-1421/LBE-1423 ("Precision GPS Reference
Clock", dual output +/- differential PPS), and the Mini Precision GPS Reference Clock
("mini GPS Reference Clock", USB VID:PID 1dd2:2211). These are USB HID devices, not
serial ports -- see 99-leo-bodnar.rules in this directory for the udev rule that makes
/dev/hidraw* accessible without root, and README.md for why they never show up as a
/dev/tty*. Everything here talks to /dev/hidrawN via HID Feature reports (HIDIOCSFEATURE
/ HIDIOCGFEATURE ioctls) and, for the Mini's GPS/lock status, by reading Input reports
(plain read() on the same fd) that carry a status byte plus a wrapped UBX stream.

With no arguments, it finds the one attached Leo Bodnar device (or asks you to
disambiguate with --pid if more than one is attached) and prints its status.

The exact opcodes, HID report layouts, and the Mini's Si5328 divider-chain math below
are a Python port of the reverse-engineered protocol in bvernoux/lbe-142x (MIT
licensed, https://github.com/bvernoux/lbe-142x), cross-checked against this session's
own live Mini (its status report decodes to a sane frequency/enable/drive reading).
The 1420/1421/1423 code paths are from that same source but UNTESTED here -- only the
Mini has actually been plugged into this machine so far.

Install the .rules file in /etc/udev/rules.d/ :
sudo cp 99-leo-bodnar.rules /etc/udev/rules.d/
sudo chmod 644 /etc/udev/rules.d/99-leo-bodnar.rules
sudo udevadm control --reload-rules
sudo udevadm trigger

Frequency-setting is NOT phase-continuous: it always reprograms the divider chain (and
on 1420/1421/1423 optionally writes it to flash). There is no "temporary" option on the
Mini at all -- every frequency-set command there is written to flash immediately.

Examples:
  Read current status (auto-selects the only attached unit):
    ./leo-bodnar-control.py

  Read status of a specific unit when more than one is attached:
    ./leo-bodnar-control.py --pid 0x2211

  Set the Mini's output to 10 MHz (this writes to flash immediately -- no temporary
  option exists on this model):
    ./leo-bodnar-control.py --pid 0x2211 --freq1 10000000

  Set an LBE-1421's OUT1 to 10 MHz permanently and OUT2 to 5 MHz temporarily:
    ./leo-bodnar-control.py --pid 0x2444 --freq1 10000000 --freq2-temp 5000000
'''

import argparse
import errno
import fcntl
import os
import select
import struct
import sys
import time

VID_LBE = 0x1dd2
PID_1420 = 0x2443
PID_1421 = 0x2444
PID_1423 = 0x226f
PID_MINI = 0x2211

MODEL_NAMES = {PID_1420: 'LBE-1420', PID_1421: 'LBE-1421', PID_1423: 'LBE-1423', PID_MINI: 'LBE-Mini'}
MAX_FREQ_HZ = {PID_1420: 1_600_000_000, PID_1421: 1_400_000_000,
               PID_1423: 1_400_000_000, PID_MINI: 810_000_000}

REPORT_SIZE = 60
STATUS_REPORT_ID = 0x4B  # 1420/1421/1423 only; the Mini has no Report ID (uses 0)

GPS_LOCK_BIT = 1 << 0
PLL_LOCK_BIT = 1 << 1
ANT_OK_BIT = 1 << 2
OUT1_EN_BIT = 1 << 5
OUT2_EN_BIT = 1 << 6
PPS_EN_BIT = 1 << 7

EN_OUT = 0x01
BLINK_OUT = 0x02
SET_1421_F1_TEMP, SET_1421_F1 = 0x05, 0x06
SET_1421_F2_TEMP, SET_1421_F2 = 0x09, 0x0A
SET_PLL_MODE = 0x0B
SET_1421_PPS = 0x0C
SET_1421_PWR1, SET_1421_PWR2 = 0x0D, 0x0E
SET_1420_F1_TEMP, SET_1420_F1 = 0x03, 0x04
SET_1420_PWR1 = 0x07

# Mini-specific: these collide numerically with the 1420/1421 opcodes above, but the
# two families are never mixed at runtime -- which set is used is chosen by PID.
MINI_SET_DRIVE = 0x03
MINI_SET_PLL = 0x04
MINI_UBX_WRAP = 0x08
MINI_NAV_STREAM = 0x0A

FIX_TYPE_LABELS = {0: 'no fix', 1: 'dead reckoning', 2: '2D fix',
                   3: '3D fix', 4: 'GNSS + dead reckoning', 5: 'time only'}
GNSS_ID_LABELS = {0: 'GPS', 1: 'SBAS', 2: 'Galileo', 3: 'BeiDou',
                  4: 'IMES', 5: 'QZSS', 6: 'GLONASS', 7: 'NavIC'}


class HIDError(RuntimeError):
    pass


# ---------------------------------------------------------------------------
# Raw hidraw ioctl plumbing (no external hidapi dependency -- just the kernel's
# hidraw char device, matching the reference tool's Linux backend exactly).
# ---------------------------------------------------------------------------

def _IOC(direction, type_char, nr, size):
    return (direction << 30) | (ord(type_char) << 8) | nr | (size << 16)


_IOC_WRITE, _IOC_READ = 1, 2
_HIDIOCGRAWINFO = _IOC(_IOC_READ, 'H', 0x03, 8)


def _hidiocsfeature(length):
    return _IOC(_IOC_WRITE | _IOC_READ, 'H', 0x06, length)


def _hidiocgfeature(length):
    return _IOC(_IOC_WRITE | _IOC_READ, 'H', 0x07, length)


def _ioctl_retry(fd, request, buf):
    '''The first Feature-report ioctl right after opening a hidraw node can race the
    kernel/firmware's post-enumeration handshake and return EPIPE/EAGAIN/EBUSY; retry
    a few times with a short backoff, matching the reference tool's Linux backend.'''
    last_exc = None
    for attempt in range(3):
        try:
            fcntl.ioctl(fd, request, buf, True)
            return
        except OSError as exc:
            last_exc = exc
            if exc.errno not in (errno.EPIPE, errno.EAGAIN, errno.EBUSY, errno.EINTR):
                raise
            if attempt < 2:
                time.sleep(0.02)
    raise last_exc


def raw_info(fd):
    buf = bytearray(8)
    fcntl.ioctl(fd, _HIDIOCGRAWINFO, buf, True)
    _bustype, vendor, product = struct.unpack('<Ihh', bytes(buf))
    return vendor & 0xFFFF, product & 0xFFFF


def feat_set(fd, report_id, payload):
    '''Send a HID Feature report. report_id=0 means the device has no Report ID (the
    Mini) and the opcode lives in payload[0]; otherwise report_id is the opcode.'''
    data = bytes(payload).ljust(REPORT_SIZE, b'\x00')[:REPORT_SIZE]
    if report_id == 0:
        buf = bytearray(1 + REPORT_SIZE)
        buf[1:] = data
        _ioctl_retry(fd, _hidiocsfeature(len(buf)), buf)
    else:
        buf = bytearray(data)
        buf[0] = report_id
        _ioctl_retry(fd, _hidiocsfeature(len(buf)), buf)


def feat_get(fd, report_id):
    if report_id == 0:
        buf = bytearray(1 + REPORT_SIZE)
        _ioctl_retry(fd, _hidiocgfeature(len(buf)), buf)
        return bytes(buf[1:])
    buf = bytearray(REPORT_SIZE)
    buf[0] = report_id
    _ioctl_retry(fd, _hidiocgfeature(len(buf)), buf)
    return bytes(buf)


def read_input(fd, timeout_s):
    '''Read one Input report (interrupt-IN frame) via a plain read() on the hidraw fd,
    or None on timeout.'''
    ready, _, _ = select.select([fd], [], [], timeout_s)
    if not ready:
        return None
    return os.read(fd, 64)


def find_devices(preferred_pid=None):
    '''Scan /dev/hidraw* for Leo Bodnar devices. Returns a list of (path, pid),
    filtered to preferred_pid if given. Raises if that leaves nothing.'''
    matches = []
    try:
        names = sorted(os.listdir('/dev'))
    except OSError as exc:
        raise HIDError(f'could not list /dev: {exc}')
    for name in names:
        if not name.startswith('hidraw'):
            continue
        path = f'/dev/{name}'
        try:
            fd = os.open(path, os.O_RDWR)
        except OSError:
            continue
        try:
            vendor, product = raw_info(fd)
        except OSError:
            continue
        finally:
            os.close(fd)
        if vendor != VID_LBE or product not in MODEL_NAMES:
            continue
        if preferred_pid is not None and product != preferred_pid:
            continue
        matches.append((path, product))
    if not matches:
        wanted = f' with PID 0x{preferred_pid:04x}' if preferred_pid is not None else ''
        raise HIDError(f'no Leo Bodnar device found on /dev/hidraw*{wanted} '
                        f'(is 99-leo-bodnar.rules installed, and the unit plugged in?)')
    return matches


# ---------------------------------------------------------------------------
# UBX framing (Mini only): the interrupt-IN stream wraps u-blox UBX messages.
# ---------------------------------------------------------------------------

def ubx_checksum_ok(msg):
    if len(msg) < 8:
        return False
    ca = cb = 0
    for b in msg[2:-2]:
        ca = (ca + b) & 0xFF
        cb = (cb + ca) & 0xFF
    return ca == msg[-2] and cb == msg[-1]


def consume_ubx(buf):
    '''Pull complete, checksum-valid UBX messages out of `buf` (a bytearray, trimmed
    in place). Returns a list of (class_, id_, payload) tuples.'''
    i = 0
    messages = []
    while i + 8 <= len(buf):
        if buf[i] != 0xB5 or buf[i + 1] != 0x62:
            i += 1
            continue
        length = buf[i + 4] | (buf[i + 5] << 8)
        if length > 1024:
            i += 1
            continue
        total = 8 + length
        if i + total > len(buf):
            break
        msg = bytes(buf[i:i + total])
        if not ubx_checksum_ok(msg):
            i += 1
            continue
        messages.append((msg[2], msg[3], msg[6:6 + length]))
        i += total
    del buf[:i]
    return messages


def parse_nav_pvt(payload):
    '''UBX NAV-PVT (class 0x01, id 0x07).'''
    if len(payload) < 92:
        return None
    year, month, day, hour, minute, sec = struct.unpack_from('<HBBBBB', payload, 4)
    fix_type = payload[20]
    num_sv = payload[23]
    lon = struct.unpack_from('<i', payload, 24)[0] / 1e7
    lat = struct.unpack_from('<i', payload, 28)[0] / 1e7
    alt_m = struct.unpack_from('<i', payload, 36)[0] / 1000.0
    return {
        'utc': f'{year:04d}-{month:02d}-{day:02d} {hour:02d}:{minute:02d}:{sec:02d}',
        'fix_type': fix_type, 'num_sv': num_sv, 'lat': lat, 'lon': lon, 'alt_m': alt_m,
    }


def parse_nav_sat(payload):
    '''UBX NAV-SAT (class 0x01, id 0x35), PROTVER 18+.'''
    if len(payload) < 8:
        return []
    num = payload[5]
    sats = []
    for i in range(num):
        off = 8 + i * 12
        if off + 12 > len(payload):
            break
        gnss_id, svid, cno, elev = struct.unpack_from('<BBBb', payload, off)
        flags = struct.unpack_from('<I', payload, off + 8)[0]
        sats.append({'gnss_id': gnss_id, 'svid': svid, 'cno': cno,
                     'elev': elev, 'used': bool((flags >> 3) & 1)})
    return sats


# ---------------------------------------------------------------------------
# Mini Precision GPS Reference Clock (PID 0x2211)
# ---------------------------------------------------------------------------

def mini_send_cmd(fd, opcode, args=b''):
    feat_set(fd, 0, bytes([opcode]) + bytes(args))


def mini_enable_gps_stream(fd):
    '''Ask the firmware to start streaming UBX NAV-SAT/NAV-CLOCK/NAV-PVT on the
    interrupt-IN endpoint. Not persisted anywhere and does not touch frequency,
    outputs, or drive strength -- it only turns on the live telemetry this status
    read needs, exactly like opening the vendor's own GUI does.'''
    sat_cmd = bytes([0x06, 0x01, 0x08, 0x00, 0x01, 0x35, 0x14])
    clock_cmd = bytes([0x06, 0x01, 0x08, 0x00, 0x01, 0x22, 0x14])
    pvt_cmd = bytes([0x06, 0x01, 0x08, 0x00, 0x01, 0x07, 0x0A])
    mini_send_cmd(fd, MINI_NAV_STREAM, bytes([0x04]))
    for _ in range(2):
        try:
            feat_get(fd, 0)
        except OSError:
            pass
    mini_send_cmd(fd, MINI_UBX_WRAP, sat_cmd)
    mini_send_cmd(fd, MINI_UBX_WRAP, clock_cmd)
    mini_send_cmd(fd, MINI_UBX_WRAP, pvt_cmd)


def mini_decode_frequency(f):
    '''f_out = fin * N2_HS * N2_LS / (N3 * N1_HS * NC1_LS), Si5328 divider chain
    read back from the Feature report (see mini_get_status for the byte layout).'''
    fin = f[2] | (f[3] << 8) | (f[4] << 16)
    n3 = (f[5] | (f[6] << 8) | (f[7] << 16)) + 1
    n2hs = f[8] + 4
    n2ls = (f[9] | (f[10] << 8) | (f[11] << 16)) + 1
    n1hs = f[12] + 4
    nc1 = (f[13] | (f[14] << 8) | (f[15] << 16)) + 1
    den = n3 * n1hs * nc1
    return (fin * n2hs * n2ls) // den if den else 0


def mini_get_status(fd, sample_seconds=2.5):
    f = feat_get(fd, 0)
    status = {
        'frequency1': mini_decode_frequency(f),
        'outputs_enabled': f[0] != 0,
        'drive_ma': ((f[1] & 0x03) + 1) * 8,
    }

    mini_enable_gps_stream(fd)

    pll_locked, gps_signal_ok, signal_loss = True, False, 0
    pvt = None
    sats = []
    ubx_buf = bytearray()

    deadline = time.monotonic() + sample_seconds
    while time.monotonic() < deadline:
        frame = read_input(fd, 0.05)
        if not frame or len(frame) < 2:
            continue
        signal_loss = frame[0]
        pll_locked = not (frame[1] & 0x02)
        gps_signal_ok = not (frame[1] & 0x01)
        if frame[1] & 0x80:
            ubx_buf.extend(frame[2:])
            for class_, id_, payload in consume_ubx(ubx_buf):
                if class_ == 0x01 and id_ == 0x07:
                    pvt = parse_nav_pvt(payload)
                elif class_ == 0x01 and id_ == 0x35:
                    sats = parse_nav_sat(payload)

    status.update({
        'pll_locked': pll_locked,
        'gps_signal_ok': gps_signal_ok,
        'signal_loss_count': signal_loss,
        'pvt': pvt,
        'sats': sats,
    })
    return status


def mini_solve_pll(f_out, max_freq):
    '''Port of the reference tool's Si5328 divider-chain solver. f_in is fixed at
    97600 Hz (the factory default). Returns (fin, n3, n2hs, n2ls, n1hs, nc1).'''
    if not 1 <= f_out <= max_freq:
        raise HIDError(f'frequency must be between 1 and {max_freq} Hz')
    f_in = 97600

    def gcd(a, b):
        while b:
            a, b = b, a % b
        return a

    g = gcd(f_out, f_in)
    p, q = f_out // g, f_in // g

    for prefer_native_vco in (True, False):
        for k in range(1, 4097):
            m, d = k * p, k * q
            if m > 11 * (1 << 20):
                break
            if d > 11 * (1 << 20) * (1 << 19):
                break
            f_osc = f_in * m
            if prefer_native_vco and not (5_000_000_000 <= f_osc <= 6_500_000_000):
                continue
            for nh in range(11, 3, -1):
                if m % nh:
                    continue
                n2ls = m // nh
                if not (2 <= n2ls <= (1 << 20)) or n2ls % 2:
                    continue
                for nh1 in range(11, 3, -1):
                    if d % nh1:
                        continue
                    nc1 = d // nh1
                    ok = nc1 == 1 or (2 <= nc1 <= (1 << 20) and nc1 % 2 == 0)
                    if not ok:
                        continue
                    return f_in, 1, nh, n2ls, nh1, nc1
    raise HIDError(f'no valid PLL divider chain found for {f_out} Hz')


def mini_set_frequency(fd, hz, max_freq):
    fin, n3, n2hs, n2ls, n1hs, nc1 = mini_solve_pll(hz, max_freq)
    n3m, n2lsm, nc1m = n3 - 1, n2ls - 1, nc1 - 1
    payload = bytes([
        fin & 0xFF, (fin >> 8) & 0xFF, (fin >> 16) & 0xFF,
        n3m & 0xFF, (n3m >> 8) & 0xFF, (n3m >> 16) & 0xFF,
        n2hs - 4,
        n2lsm & 0xFF, (n2lsm >> 8) & 0xFF, (n2lsm >> 16) & 0xFF,
        n1hs - 4,
        nc1m & 0xFF, (nc1m >> 8) & 0xFF, (nc1m >> 16) & 0xFF,
        nc1m & 0xFF, (nc1m >> 8) & 0xFF, (nc1m >> 16) & 0xFF,  # NC2_LS = NC1_LS on Mini
        0,  # SKEW
        9,  # BW
    ])
    mini_send_cmd(fd, MINI_SET_PLL, payload)


def mini_set_outputs_enable(fd, enable):
    mini_send_cmd(fd, EN_OUT, bytes([0x03 if enable else 0x00]))


def mini_set_drive_ma(fd, ma):
    if ma not in (8, 16, 24, 32):
        raise HIDError('drive strength must be 8, 16, 24, or 32 mA')
    mini_send_cmd(fd, MINI_SET_DRIVE, bytes([(ma // 8) - 1]))


def mini_blink_leds(fd):
    mini_send_cmd(fd, BLINK_OUT, bytes([0x01]))
    time.sleep(3.0)
    mini_send_cmd(fd, BLINK_OUT, bytes([0x00]))


# ---------------------------------------------------------------------------
# LBE-1420 / LBE-1421 / LBE-1423 ("Precision GPS Reference Clock")
# ---------------------------------------------------------------------------

def m142x_send_cmd(fd, opcode, args=b'', args_offset=1):
    payload = bytearray(REPORT_SIZE)
    payload[0] = opcode
    payload[args_offset:args_offset + len(args)] = args
    feat_set(fd, opcode, bytes(payload))


def m142x_get_status(fd):
    buf = feat_get(fd, STATUS_REPORT_ID)
    raw = buf[1]
    frequency1 = struct.unpack_from('<I', buf, 6)[0]
    frequency2 = struct.unpack_from('<I', buf, 14)[0]
    return {
        'frequency1': frequency1,
        'frequency2': frequency2,
        'fll_enabled': buf[18] != 0,
        'out1_power_low': buf[19] != 0,
        'out2_power_low': buf[20] != 0,
        'outputs_enabled': (raw & (OUT1_EN_BIT | OUT2_EN_BIT)) == (OUT1_EN_BIT | OUT2_EN_BIT),
        'pll_locked': bool(raw & PLL_LOCK_BIT),
        'gps_lock': bool(raw & GPS_LOCK_BIT),
        'antenna_ok': bool(raw & ANT_OK_BIT),
        'pps_enabled': bool(raw & PPS_EN_BIT),
    }


def m142x_set_frequency(fd, pid, output, hz, temporary):
    args = struct.pack('<I', hz)
    if pid == PID_1420:
        if output != 1:
            raise HIDError('LBE-1420 only has output 1')
        opcode = SET_1420_F1_TEMP if temporary else SET_1420_F1
        m142x_send_cmd(fd, opcode, args, args_offset=1)
        return
    if output == 1:
        opcode = SET_1421_F1_TEMP if temporary else SET_1421_F1
    elif output == 2:
        opcode = SET_1421_F2_TEMP if temporary else SET_1421_F2
    else:
        raise HIDError('output must be 1 or 2')
    m142x_send_cmd(fd, opcode, args, args_offset=5)


def m142x_set_outputs_enable(fd, enable):
    m142x_send_cmd(fd, EN_OUT, bytes([0x03 if enable else 0x00]))


def m142x_blink_leds(fd):
    m142x_send_cmd(fd, BLINK_OUT)


def m142x_set_pll_mode(fd, fll_mode):
    m142x_send_cmd(fd, SET_PLL_MODE, bytes([1 if fll_mode else 0]))


def m142x_set_1pps(fd, enable):
    m142x_send_cmd(fd, SET_1421_PPS, bytes([1 if enable else 0]))


def m142x_set_power_level(fd, pid, output, low):
    if pid == PID_1420:
        opcode = SET_1420_PWR1
    elif output == 1:
        opcode = SET_1421_PWR1
    elif output == 2:
        opcode = SET_1421_PWR2
    else:
        raise HIDError('output must be 1 or 2')
    m142x_send_cmd(fd, opcode, bytes([1 if low else 0]))


# ---------------------------------------------------------------------------
# Status display
# ---------------------------------------------------------------------------

def print_status(pid, status):
    print(f'Model:                 {MODEL_NAMES[pid]} (PID 0x{pid:04x})')
    print(f'Outputs enabled:       {status["outputs_enabled"]}')

    if pid == PID_MINI:
        print(f'Output 1 frequency:    {status["frequency1"]:,} Hz')
        print(f'Output drive strength: {status["drive_ma"]} mA')
        print(f'PLL locked:            {status["pll_locked"]}')
        print(f'GPS signal present:    {status["gps_signal_ok"]}')
        print(f'Signal loss count:     {status["signal_loss_count"]}')
        pvt = status.get('pvt')
        if pvt:
            fix_label = FIX_TYPE_LABELS.get(pvt['fix_type'], pvt['fix_type'])
            print(f'GPS fix:               {fix_label}  ({pvt["num_sv"]} satellites used)')
            stale = pvt['fix_type'] < 2
            note = '  (stale: last known before losing fix, not live)' if stale else ''
            print(f'UTC time:              {pvt["utc"]}{note}')
            print(f'Position:              {pvt["lat"]:.6f}, {pvt["lon"]:.6f}  '
                  f'alt={pvt["alt_m"]:.1f} m{note}')
        else:
            print('GPS fix:               no NAV-PVT received in the sample window '
                  '(normal indoors/no sky view)')
        sats = status.get('sats') or []
        if sats:
            used = sum(1 for s in sats if s['used'])
            print(f'Satellites seen:       {len(sats)}  ({used} used in fix)')
    else:
        pps_on = status['pps_enabled']
        out1_note = ('  (OUT1 is in 1PPS mode -- this register is NOT what is driving '
                      'the jack)' if pps_on else '')
        print(f'Output 1 frequency:    {status["frequency1"]:,} Hz{out1_note}')
        print(f'Output 2 frequency:    {status["frequency2"]:,} Hz')
        print(f'PLL locked:            {status["pll_locked"]}')
        print(f'GPS locked:            {status["gps_lock"]}')
        print(f'Antenna OK:            {status["antenna_ok"]}')
        print(f'FLL mode:              {status["fll_enabled"]}  (False = PLL mode)')
        pps_label = 'enabled on OUT1' if pps_on else 'disabled'
        if pps_on and not status['gps_lock']:
            pps_label += '  (likely silent right now: no GPS lock)'
        print(f'PPS output:            {pps_label}')
        print(f'Output 1 power:        {"low" if status["out1_power_low"] else "normal"}')
        print(f'Output 2 power:        {"low" if status["out2_power_low"] else "normal"}')


def report_status(path, pid):
    fd = os.open(path, os.O_RDWR)
    try:
        status = mini_get_status(fd) if pid == PID_MINI else m142x_get_status(fd)
        print_status(pid, status)
    finally:
        os.close(fd)


def apply_settings(fd, pid, args):
    max_freq = MAX_FREQ_HZ[pid]
    is_mini = pid == PID_MINI

    if args.freq1 is not None:
        mini_set_frequency(fd, args.freq1, max_freq) if is_mini else \
            m142x_set_frequency(fd, pid, 1, args.freq1, temporary=False)
    if args.freq1_temp is not None:
        if is_mini:
            raise HIDError('temporary frequency is not supported on the Mini')
        m142x_set_frequency(fd, pid, 1, args.freq1_temp, temporary=True)
    if args.freq2 is not None:
        if is_mini or pid == PID_1420:
            raise HIDError(f'{MODEL_NAMES[pid]} does not have output 2')
        m142x_set_frequency(fd, pid, 2, args.freq2, temporary=False)
    if args.freq2_temp is not None:
        if is_mini or pid == PID_1420:
            raise HIDError(f'{MODEL_NAMES[pid]} does not have output 2')
        m142x_set_frequency(fd, pid, 2, args.freq2_temp, temporary=True)
    if args.outputs is not None:
        enable = args.outputs == 'on'
        mini_set_outputs_enable(fd, enable) if is_mini else \
            m142x_set_outputs_enable(fd, enable)
    if args.drive is not None:
        if not is_mini:
            raise HIDError('--drive is only supported on the Mini')
        mini_set_drive_ma(fd, args.drive)
    if args.pwr1 is not None:
        if is_mini:
            raise HIDError('--pwr1 is not supported on the Mini '
                            '(use --drive for its output-strength control)')
        m142x_set_power_level(fd, pid, 1, args.pwr1 == 'low')
    if args.pwr2 is not None:
        if is_mini or pid == PID_1420:
            raise HIDError(f'{MODEL_NAMES[pid]} does not have output 2')
        m142x_set_power_level(fd, pid, 2, args.pwr2 == 'low')
    if args.pll_mode is not None:
        if is_mini:
            raise HIDError('PLL/FLL mode is not supported on the Mini')
        m142x_set_pll_mode(fd, args.pll_mode == 'fll')
    if args.pps is not None:
        if is_mini or pid == PID_1420:
            raise HIDError(f'{MODEL_NAMES[pid]} does not support 1PPS output')
        m142x_set_1pps(fd, args.pps == 'on')
    if args.blink:
        mini_blink_leds(fd) if is_mini else m142x_blink_leds(fd)


def main():
    parser = argparse.ArgumentParser(
        description='Read or set the configuration of a Leo Bodnar GPSDO/clock '
                     'generator (LBE-1420/1421/1423, or the Mini Precision GPS '
                     'Reference Clock) over USB HID. With no arguments, prints status.'
    )
    parser.add_argument('--pid', type=lambda s: int(s, 0), default=None,
                         help='USB product ID to select when more than one Leo Bodnar '
                              'device is attached (0x2443=1420, 0x2444=1421, '
                              '0x226f=1423, 0x2211=Mini)')
    parser.add_argument('--freq1', type=int, default=None, metavar='HZ',
                         help='set output 1 frequency, written to flash immediately '
                              '(Mini has no temporary option at all)')
    parser.add_argument('--freq1-temp', type=int, default=None, metavar='HZ',
                         help='set output 1 frequency temporarily (not supported on Mini)')
    parser.add_argument('--freq2', type=int, default=None, metavar='HZ',
                         help='set output 2 frequency, written to flash (1421/1423 only)')
    parser.add_argument('--freq2-temp', type=int, default=None, metavar='HZ',
                         help='set output 2 frequency temporarily (1421/1423 only)')
    parser.add_argument('--outputs', choices=('on', 'off'), default=None,
                         help='enable/disable outputs')
    parser.add_argument('--drive', type=int, choices=(8, 16, 24, 32), default=None,
                         help='output 1 drive strength in mA (Mini only)')
    parser.add_argument('--pwr1', choices=('normal', 'low'), default=None,
                         help='output 1 power level')
    parser.add_argument('--pwr2', choices=('normal', 'low'), default=None,
                         help='output 2 power level (1421/1423 only)')
    parser.add_argument('--pll-mode', choices=('pll', 'fll'), default=None,
                         help='PLL or FLL tuning mode (not supported on Mini)')
    parser.add_argument('--pps', choices=('on', 'off'), default=None,
                         help='enable/disable 1PPS on output 1 (1421/1423 only)')
    parser.add_argument('--blink', action='store_true',
                         help='blink the output LED(s) for 3 seconds')
    args = parser.parse_args()

    wants_to_set = (
        args.freq1 is not None or args.freq1_temp is not None or
        args.freq2 is not None or args.freq2_temp is not None or
        args.outputs is not None or args.drive is not None or
        args.pwr1 is not None or args.pwr2 is not None or
        args.pll_mode is not None or args.pps is not None or args.blink
    )

    try:
        if wants_to_set:
            if args.pid is None:
                devices = find_devices()
                if len(devices) > 1:
                    listing = ', '.join(f'{p} ({MODEL_NAMES[pid]}, 0x{pid:04x})'
                                         for p, pid in devices)
                    raise HIDError('multiple Leo Bodnar devices found; pass --pid to '
                                    f'pick one before changing settings: {listing}')
                path, pid = devices[0]
            else:
                path, pid = find_devices(args.pid)[0]

            fd = os.open(path, os.O_RDWR)
            try:
                apply_settings(fd, pid, args)
                status = mini_get_status(fd) if pid == PID_MINI else m142x_get_status(fd)
                print_status(pid, status)
            finally:
                os.close(fd)
        else:
            devices = find_devices(args.pid)
            multiple = len(devices) > 1
            for i, (path, pid) in enumerate(devices):
                if multiple:
                    if i:
                        print()
                    print(f'=== {path}  ({MODEL_NAMES[pid]}) ===')
                report_status(path, pid)
    except (HIDError, OSError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 1

    return 0


if __name__ == '__main__':
    sys.exit(main())
