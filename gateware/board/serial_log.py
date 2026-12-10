#!/usr/bin/env python3
"""Listen to every GPSDO serial port and log each line with the UTC time. Sends nothing.

    setsid nohup python3 serial_log.py [RUN_DIR] > serial_log.out 2>&1 &
    touch serial_<UTC>/stop        # ends it within a second
(serial-log.service runs it as root with RUN_DIR = the week's run directory.)

Ports are found by their USB serial numbers under /dev/serial/by-id/, so the
/dev/ttyUSBn numbering does not matter. A port that is absent at start, or
unplugged later, is retried every 10 s. Lines go to serial_<UTC>/<name>.log as
"<ISO UTC time>\t<line>"; bytes that are not printable ASCII are written as \\xNN.

Needs read access to the ports (run with sudo, or be in dialout).

From 2026-12-10 the files rotate on the UTC hour, <name>_<YYYYmmddTHH>.log, and each
finished hour is bzip2'd by a separate nice'd process (the ZYT alone writes ~6 MB/h; a
week of logs then fits on the SD card, and bell's gpsdo_sync.sh moves the .bz2 files off).
"""
import glob
import os
import pwd
import select
import subprocess
import sys
import termios
import time

# USB serial number -> (log name, baud). From GPSDO-PCB-Test-Setup.md, 2026-12-09. Logs are named by
# unit, not channel, so a cable moving to another channel does not rename them.
PORTS = {
    'A94TF93B': ('zyt_samsung_bnc', 57600),
    'A95AME9U': ('bg7tbl_green_silver', 9600),
    'AC00JFZK': ('tm4', 9600),
    'FTDI6J52': ('fe5680a_rb', 9600),
    'FTER3DQU': ('tf_gnssdo', 115200),   # a "> " command console; silent unless asked
    'A9IPYE7K': ('tm4313', 9600),
    '0C7BB80E50E2': ('lbe1421_drone', 9600),
    '0C7BB8100134': ('lbe1421_cart', 9600),
}
BAUD = {4800: termios.B4800, 9600: termios.B9600, 19200: termios.B19200,
        38400: termios.B38400, 57600: termios.B57600, 115200: termios.B115200}

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = sys.argv[1] if len(sys.argv) > 1 else HERE
OUT = os.path.join(BASE, 'serial_' + time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()))
new_base = not os.path.isdir(BASE)
os.makedirs(OUT)
if os.geteuid() == 0:                      # let xilinx (bell's rsync, gpsdo_week.sh) write there
    try:
        pw = pwd.getpwnam('xilinx')
        os.chown(OUT, pw.pw_uid, pw.pw_gid)
        if new_base:
            os.chown(BASE, pw.pw_uid, pw.pw_gid)
    except KeyError:
        pass


def by_id(serial):
    hits = [p for p in glob.glob('/dev/serial/by-id/*') if serial in os.path.basename(p)]
    return hits[0] if hits else None


def open_port(path, baud):
    fd = os.open(path, os.O_RDONLY | os.O_NOCTTY | os.O_NONBLOCK)
    a = termios.tcgetattr(fd)
    a[0] = 0                                      # iflag: raw
    a[1] = 0                                      # oflag
    a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
    a[3] = 0                                      # lflag: no echo, no canonical
    a[4] = a[5] = BAUD[baud]
    a[6][termios.VMIN] = 0
    a[6][termios.VTIME] = 0
    termios.tcsetattr(fd, termios.TCSANOW, a)
    return fd


def stamp():
    t = time.time()
    return time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(t)) + '.%03dZ' % (int(t * 1000) % 1000)


def clean(b):
    return ''.join(chr(c) if 32 <= c < 127 else '\\x%02x' % c for c in b)


open_fds = {}      # fd -> serial
bufs = {}
last_rx = {}       # fd -> time of the last bytes; a partial line is written after 1 s of quiet
def hour():
    return time.strftime('%Y%m%dT%H', time.gmtime())


def open_logs(h):
    return {s: open(os.path.join(OUT, '%s_%s.log' % (n, h)), 'a', buffering=1)
            for s, (n, _) in PORTS.items()}


cur = hour()
logs = open_logs(cur)
next_try = 0.0
print('logging to', OUT, flush=True)
while not os.path.exists(os.path.join(OUT, 'stop')):
    now = time.time()
    if hour() != cur:                      # rotate; compress the finished hour elsewhere
        old = [f.name for f in logs.values()]
        for f in logs.values():
            f.close()
        cur = hour()
        logs = open_logs(cur)
        subprocess.Popen(['nice', '-n', '15', 'bzip2', '-9'] + old,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if now >= next_try:
        have = set(open_fds.values())
        for s, (name, baud) in PORTS.items():
            if s in have:
                continue
            p = by_id(s)
            if p:
                try:
                    fd = open_port(p, baud)
                    open_fds[fd] = s
                    bufs[fd] = b''
                    last_rx[fd] = time.time()
                    logs[s].write('%s\t# opened %s at %d baud\n' % (stamp(), p, baud))
                except OSError as exc:
                    logs[s].write('%s\t# cannot open %s: %s\n' % (stamp(), p, exc))
        next_try = now + 10
    if not open_fds:
        time.sleep(1)
        continue
    ready, _, _ = select.select(list(open_fds), [], [], 0.5)
    for fd in list(open_fds):          # answers with no line ending (the Rb's 'S')
        if bufs[fd] and fd not in ready and time.time() - last_rx[fd] > 1.0:
            logs[open_fds[fd]].write('%s\t%s\n' % (stamp(), clean(bufs[fd].rstrip(b'\r'))))
            bufs[fd] = b''
    for fd in ready:
        s = open_fds[fd]
        try:
            data = os.read(fd, 4096)
        except OSError as exc:
            data = None
            logs[s].write('%s\t# read error: %s\n' % (stamp(), exc))
        if not data:          # unplugged: readable with nothing, or an error
            if data is None or not os.path.exists(by_id(s) or '/nonexistent'):
                logs[s].write('%s\t# closed\n' % stamp())
                os.close(fd)
                del open_fds[fd], bufs[fd], last_rx[fd]
            continue
        bufs[fd] += data
        last_rx[fd] = time.time()
        while b'\n' in bufs[fd]:
            line, bufs[fd] = bufs[fd].split(b'\n', 1)
            logs[s].write('%s\t%s\n' % (stamp(), clean(line.rstrip(b'\r'))))
        if len(bufs[fd]) > 4096:          # no newlines: flush anyway
            logs[s].write('%s\t%s\n' % (stamp(), clean(bufs[fd])))
            bufs[fd] = b''
    # Batch: at 57600 baud the FTDI delivers a few bytes per USB packet, and waking for each
    # cost ~29 % of a CPU (2026-12-10).  20 ms between reads is ~115 bytes of the fastest
    # port, far inside the kernel's 4 kB buffer; lines are stamped to ~20 ms.
    time.sleep(0.02)
for fd in open_fds:
    os.close(fd)
print('stopped', flush=True)
