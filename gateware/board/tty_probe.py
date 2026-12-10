#!/usr/bin/env python3
"""Probe a silent serial port: every common baud, a few framings, DTR/RTS states.

    sudo python3 tty_probe.py /dev/serial/by-id/...  [--poke]

Listens 2 s per setting and reports bytes received, framing/parity errors (as
counted by the kernel's ioctl TIOCGICOUNT), and the modem-status lines.
--poke also sends a bare CR LF once per baud (after listening), which a
prompt-driven console would answer.
"""
import fcntl
import os
import select
import struct
import sys
import termios
import time

TIOCGICOUNT = 0x545D
TIOCMGET, TIOCMBIS, TIOCMBIC = termios.TIOCMGET, termios.TIOCMBIS, termios.TIOCMBIC
DTR, RTS = termios.TIOCM_DTR, termios.TIOCM_RTS
BAUDS = [1200, 2400, 4800, 9600, 19200, 38400, 57600, 115200, 230400, 460800, 921600]

path = sys.argv[1]
poke = '--poke' in sys.argv
fd = os.open(path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)


def icount():
    # struct serial_icounter_struct: cts dsr rng dcd rx tx frame overrun parity brk buf_overrun
    b = fcntl.ioctl(fd, TIOCGICOUNT, b'\0' * 80)
    v = struct.unpack('11i', b[:44])
    return dict(zip('cts dsr rng dcd rx tx frame overrun parity brk bufov'.split(), v))


def lines():
    s = struct.unpack('I', fcntl.ioctl(fd, TIOCMGET, struct.pack('I', 0)))[0]
    return 'CTS=%d DSR=%d DCD=%d RI=%d' % (bool(s & termios.TIOCM_CTS), bool(s & termios.TIOCM_DSR),
                                           bool(s & termios.TIOCM_CAR), bool(s & termios.TIOCM_RNG))


def setmode(baud, cs=termios.CS8, parity=0, cstopb=0):
    a = termios.tcgetattr(fd)
    a[0] = termios.INPCK if parity else 0
    a[1] = 0
    a[2] = cs | termios.CREAD | termios.CLOCAL | parity | cstopb
    a[3] = 0
    sp = getattr(termios, 'B%d' % baud)
    a[4] = a[5] = sp
    a[6][termios.VMIN] = 0
    a[6][termios.VTIME] = 0
    termios.tcsetattr(fd, termios.TCSANOW, a)
    termios.tcflush(fd, termios.TCIFLUSH)


def listen(sec):
    got = b''
    end = time.time() + sec
    while time.time() < end:
        r, _, _ = select.select([fd], [], [], 0.2)
        if r:
            try:
                got += os.read(fd, 4096)
            except BlockingIOError:
                pass
    return got


def show(label, got, c0, c1):
    d = {k: c1[k] - c0[k] for k in c1}
    txt = ''.join(chr(c) if 32 <= c < 127 else '.' for c in got[:60])
    print('%-26s %5d bytes  frame err %d  parity err %d  break %d  %s  %s'
          % (label, len(got), d['frame'], d['parity'], d['brk'], lines(), txt))


print('modem lines at open:', lines())
for baud in BAUDS:
    setmode(baud)
    c0 = icount()
    got = listen(2.0)
    show('%d 8N1' % baud, got, c0, icount())
    if poke:
        c0 = icount()
        os.write(fd, b'\r\n')
        got = listen(1.0)
        show('%d 8N1 after CR LF' % baud, got, c0, icount())
for label, kw in (('9600 7E1', dict(cs=termios.CS7, parity=termios.PARENB)),
                  ('9600 7O1', dict(cs=termios.CS7, parity=termios.PARENB | termios.PARODD)),
                  ('9600 8N2', dict(cstopb=termios.CSTOPB)),
                  ('4800 7E1', dict(cs=termios.CS7, parity=termios.PARENB))):
    setmode(int(label.split()[0]), **kw)
    c0 = icount()
    got = listen(2.0)
    show(label, got, c0, icount())
setmode(9600)
for name, on, off in (('DTR+RTS off', 0, DTR | RTS), ('DTR on RTS off', DTR, RTS),
                      ('DTR off RTS on', RTS, DTR), ('DTR+RTS on', DTR | RTS, 0)):
    fcntl.ioctl(fd, TIOCMBIC, struct.pack('I', off))
    fcntl.ioctl(fd, TIOCMBIS, struct.pack('I', on))
    c0 = icount()
    got = listen(2.0)
    show('9600 8N1 ' + name, got, c0, icount())
os.close(fd)
