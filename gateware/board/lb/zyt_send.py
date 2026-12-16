#!/usr/bin/env python3
"""Write one command to the ZYT-Samsung (unit 12, /dev/serial/by-id/*A94TF93B*, 57600 baud) from a second,
write-only handle, as the TM-4's #07,3 was on 2026-12-11.  serial_log.py keeps its own handle and records the
echo and the reply ("Command Complete" or "Undefined Header") with everything else.  The time and the bytes
written go to roof_20261210/zyt_holdover_log.txt.

    sudo python3 zyt_send.py 'SYNChronization:HOLDover:INITiate'            # settings test 3, 2026-12-16 02:00Z

On 2026-12-16 the unit answered both that and SYNC:HOLD:INIT with "Undefined Header" (SETTINGS_TESTS.md):
the holdover mnemonics in zyt-gpsdo-samsung-control.py are not this unit's.
"""
import glob, os, sys, time
LOG = "/home/xilinx/gpsdo-dmtd/roof_20261210/zyt_holdover_log.txt"
cmd = sys.argv[1].encode("ascii") + b"\r\n"            # the ZYT's terminator (zyt-gpsdo-samsung-control.py)
note = " ".join(sys.argv[2:])
p = glob.glob("/dev/serial/by-id/*A94TF93B*")
assert len(p) == 1, p
fd = os.open(p[0], os.O_WRONLY | os.O_NOCTTY | os.O_NONBLOCK)
t = time.time()
n = os.write(fd, cmd)
os.close(fd)
line = "%s.%03dZ\tsent %r (%d of %d bytes) to %s%s" % (time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(t)),
                                                       int(t % 1 * 1000), cmd, n, len(cmd), p[0], ("\t" + note) if note else "")
print(line)
with open(LOG, "a") as f:
    f.write(line + "\n")
