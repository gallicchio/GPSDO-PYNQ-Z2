#!/usr/bin/env python3
"""UBX (u-blox binary) frames out of serial_log.py's text logs, and UBX frames to send.

serial_log.py writes "<ISO time>\\t<line>": it splits the byte stream at every 0x0A, drops any 0x0D
just before it, and writes bytes outside printable ASCII as \\xNN.  Joining the lines with 0x0A gives
the stream back except those 0x0D bytes.  Each UBX frame's checksum finds them: a frame that fails is
tried again with 0x0D put back before the 0x0A bytes inside it, every combination.  Frames that
still fail are counted, never guessed.

    python3 ubx_log.py LOG [FROM [TO]]          # print every frame, decoded (times as in the log)
    python3 ubx_log.py --frame CLS ID [HEX]     # the bytes to send, e.g. --frame 06 01 0d0101

Decoded: ACK, MON-VER, MON-HW, MON-TXBUF, NAV-CLOCK, NAV-SVINFO, TIM-TP and the CFG polls
(PRT, RATE, NAV5, TP5, GNSS, SBAS, ANT, RXM, NAVX5 as hex).  Layouts from the u-blox 7 protocol
(PROTVER 14), the BG7TBL green+silver's receiver.
"""
import bz2
import itertools
import re
import struct
import sys

ESC = re.compile(rb"\\x([0-9a-f]{2})")
NAMES = {(0x05, 0x01): "ACK-ACK", (0x05, 0x00): "ACK-NAK", (0x0A, 0x04): "MON-VER",
         (0x0A, 0x09): "MON-HW", (0x0A, 0x08): "MON-TXBUF", (0x01, 0x22): "NAV-CLOCK",
         (0x01, 0x30): "NAV-SVINFO", (0x0D, 0x01): "TIM-TP", (0x06, 0x00): "CFG-PRT",
         (0x06, 0x08): "CFG-RATE", (0x06, 0x24): "CFG-NAV5", (0x06, 0x31): "CFG-TP5",
         (0x06, 0x3E): "CFG-GNSS", (0x06, 0x16): "CFG-SBAS", (0x06, 0x13): "CFG-ANT",
         (0x06, 0x11): "CFG-RXM", (0x06, 0x23): "CFG-NAVX5", (0x06, 0x01): "CFG-MSG",
         (0x06, 0x17): "CFG-NMEA", (0x01, 0x20): "NAV-TIMEGPS", (0x01, 0x03): "NAV-STATUS",
         (0x01, 0x07): "NAV-PVT", (0x01, 0x35): "NAV-SAT"}
GNSS = {0: "G", 1: "S", 2: "E", 3: "C", 5: "J", 6: "R"}


def frame(cls, mid, payload=b""):
    body = bytes([cls, mid]) + struct.pack("<H", len(payload)) + payload
    a = b = 0
    for c in body:
        a = (a + c) & 0xFF
        b = (b + a) & 0xFF
    return b"\xb5\x62" + body + bytes([a, b])


def ck_ok(body, ck):
    a = b = 0
    for c in body:
        a = (a + c) & 0xFF
        b = (b + a) & 0xFF
    return bytes([a, b]) == ck


def stream(lines):
    """lines: (time string, logged text) -> (bytes, [(offset, time)]) with 0x0A between lines."""
    buf, marks = bytearray(), []
    for ts, text in lines:
        if text.startswith("# "):            # serial_log.py's own notes
            continue
        marks.append((len(buf), ts))
        buf += ESC.sub(lambda m: bytes([int(m.group(1), 16)]), text.encode("latin-1")) + b"\n"
    return bytes(buf), marks


def frames(buf, marks):
    """Yield (time, cls, id, payload) for every checksum-valid frame; then ('lost', n)."""
    import bisect
    offs = [m[0] for m in marks]
    i, lost = 0, 0
    while True:
        i = buf.find(b"\xb5\x62", i)
        if i < 0 or i + 8 > len(buf):
            break
        cls, mid, n = buf[i + 2], buf[i + 3], struct.unpack_from("<H", buf, i + 4)[0]
        got = None
        if n <= 2000:
            for k in range(0, 4):                 # k 0x0D bytes dropped inside the frame
                seg = buf[i + 6:i + 6 + n + 2 - k]
                if len(seg) < n + 2 - k:
                    break
                nl = [j for j, c in enumerate(seg) if c == 0x0A]
                for pick in itertools.combinations(nl, k):
                    s = bytearray(seg)
                    for j in sorted(pick, reverse=True):
                        s[j:j] = b"\r"
                    if ck_ok(buf[i + 2:i + 6] + bytes(s[:n]), bytes(s[n:n + 2])):
                        got = (bytes(s[:n]), n + 8 - k)
                        break
                if got:
                    break
        if got is None:
            lost += 1
            i += 2
            continue
        ts = marks[max(0, bisect.bisect_right(offs, i) - 1)][1]
        yield ts, cls, mid, got[0]
        i += got[1]
    yield "lost", lost


def decode(cls, mid, p):
    name = NAMES.get((cls, mid), "%02X-%02X" % (cls, mid))
    u = lambda f, o=0: struct.unpack_from(f, p, o)
    try:
        if name in ("ACK-ACK", "ACK-NAK"):
            return name, "for %s" % NAMES.get((p[0], p[1]), "%02X-%02X" % (p[0], p[1]))
        if name == "MON-VER":
            s = [p[0:30].split(b"\0")[0].decode(), p[30:40].split(b"\0")[0].decode()]
            s += [p[j:j + 30].split(b"\0")[0].decode() for j in range(40, len(p), 30)]
            return name, " | ".join(s)
        if name == "NAV-CLOCK":
            itow, b, d, ta, fa = u("<IiiII")
            return name, "iTOW %d  clkB %d ns  clkD %d ns/s  tAcc %d ns  fAcc %d ps/s" % (itow, b, d, ta, fa)
        if name == "TIM-TP":
            tow, sub, q, wk, fl = u("<IIiHB")
            return name, "towMS %d  qErr %d ps  week %d  flags %02x" % (tow, q, wk, fl)
        if name == "NAV-SVINFO":
            itow, nch, gf = u("<IBB")
            sv = []
            for j in range(nch):
                chn, svid, fl, q, cno, el, az, pr = u("<BBBBBbhi", 8 + 12 * j)
                sv.append("%d:%ddB,el%d,az%d,%s,q%d,res%.1fm" % (svid, cno, el, az, "U" if fl & 1 else "-", q & 7, pr / 100))
            return name, "iTOW %d  %d ch  %s" % (itow, nch, " ".join(sv))
        if name == "NAV-PVT":                    # u-blox 8 layout (the LB Mini)
            itow, yr, mo, dy, hh, mm, ss, valid, tacc, nano, fix, fl, fl2, nsv = u("<IHBBBBBBIiBBBB")
            lon, lat, h, hmsl, hacc, vacc = u("<iiiiII", 24)
            return name, "%04d-%02d-%02d %02d:%02d:%02d  fix %d  %d SVs  lat %.7f lon %.7f  hMSL %.2f m  hAcc %.2f vAcc %.2f m  tAcc %d ns" % (
                yr, mo, dy, hh, mm, ss, fix, nsv, lat * 1e-7, lon * 1e-7, hmsl / 1e3, hacc / 1e3, vacc / 1e3, tacc)
        if name == "NAV-SAT":                    # u-blox 8 layout (the LB Mini)
            itow, ver, n = u("<IBB")
            sv = []
            for j in range(n):
                g, svid, cno, el, az, pr, fl = u("<BBBbhhI", 8 + 12 * j)
                sv.append("%s%d:%ddB,el%d,az%d,%s,res%.1fm" % (GNSS.get(g, g), svid, cno, el, az, "U" if fl & 8 else "-", pr / 10))
            return name, "iTOW %d  %d SVs  %s" % (itow, n, " ".join(sv))
        if name == "MON-HW":
            noise, agc, ast, apw, fl = u("<HHBBB", 16)
            return name, "noisePerMS %d  agcCnt %d  antenna %s  power %s  jamInd %d  flags %02x" % (
                noise, agc, ["init", "?", "ok", "short", "open"][ast] if ast < 5 else ast,
                ["off", "on", "?"][apw] if apw < 3 else apw, p[45], fl)
        if name == "MON-TXBUF":
            pend, use, peak = u("<6H", 0), u("<6B", 12), u("<6B", 18)
            tu, tp, err = u("<BBB", 24)
            return name, "UART1 pending %d B, usage %d %%, peak %d %%; all %d %%, peak %d %%; errors %02x" % (
                pend[1], use[1], peak[1], tu, tp, err)
        if name == "CFG-RATE":
            return name, "measRate %d ms  navRate %d  timeRef %s" % (u("<H")[0], u("<H", 2)[0], ["UTC", "GPS"][u("<H", 4)[0]] if u("<H", 4)[0] < 2 else u("<H", 4)[0])
        if name == "CFG-NAV5":
            mask, dyn, fix = u("<HBB")
            minel = u("<b", 12)[0]
            pdop, tdop, pacc, tacc, sh = u("<HHHHB", 14)
            dyns = {0: "portable", 2: "stationary", 3: "pedestrian", 4: "automotive", 5: "sea",
                    6: "airborne <1g", 7: "airborne <2g", 8: "airborne <4g"}
            return name, "dynModel %s  fixMode %s  minElev %d deg  pDop %.1f  tDop %.1f  pAcc %d m  tAcc %d m  staticHold %d cm/s  cnoThresh %d dB on %d SVs" % (
                dyns.get(dyn, dyn), {1: "2D", 2: "3D", 3: "auto"}.get(fix, fix), minel, pdop / 10, tdop / 10, pacc, tacc, sh, p[25], p[24])
        if name == "CFG-TP5":
            idx = p[0]
            cab, rfd, fp, fpl, pl, pll, ud, fl = u("<hhIIIIiI", 4)
            return name, ("TP%d  antCableDelay %d ns  rfGroupDelay %d ns  freqPeriod %d  locked %d  pulseLenRatio %d  locked %d  "
                          "userDelay %d ns  flags %08x (active %d lockGps %d lockedOtherSet %d isFreq %d isLength %d alignToTow %d polarity %d gridGps %d)") % (
                idx + 1, cab, rfd, fp, fpl, pl, pll, ud, fl, fl & 1, fl >> 1 & 1, fl >> 2 & 1, fl >> 3 & 1, fl >> 4 & 1, fl >> 5 & 1, fl >> 6 & 1, fl >> 7 & 1)
        if name == "CFG-PRT":
            pid, _, txr, mode, baud, inp, outp, fl = u("<BBHIIHHH")
            return name, "port %d  baud %d  mode %08x  in %04x  out %04x (bit0 UBX, bit1 NMEA)  flags %04x" % (pid, baud, mode, inp, outp, fl)
        if name == "CFG-GNSS":
            ver, hw, use, nb = u("<BBBB")
            ids = {0: "GPS", 1: "SBAS", 2: "Galileo", 3: "BeiDou", 5: "QZSS", 6: "GLONASS"}
            bl = []
            for j in range(nb):
                g, rmin, rmax, _, fl = u("<BBBBI", 4 + 8 * j)
                bl.append("%s %s (%d-%d ch)" % (ids.get(g, g), "on" if fl & 1 else "off", rmin, rmax))
            return name, "%d channels in hardware, %d used: %s" % (hw, use, ", ".join(bl))
        if name == "CFG-SBAS":
            mode, usage, mx = u("<BBB")
            return name, "mode %02x (enabled %d, test %d)  usage %02x (range %d, diffCorr %d, integrity %d)  maxSBAS %d  scan %s" % (
                mode, mode & 1, mode >> 1 & 1, usage, usage & 1, usage >> 1 & 1, usage >> 2 & 1, mx, p[3:8].hex())
        if name == "CFG-RXM":
            return name, "lpMode %s" % {0: "continuous", 1: "power save", 4: "continuous (eco)"}.get(p[1], p[1])
        if name == "CFG-ANT":
            fl, pins = u("<HH")
            return name, "flags %04x (supply ctrl %d, short det %d, open det %d, pwr down on short %d, recovery %d)  pins %04x" % (
                fl, fl & 1, fl >> 1 & 1, fl >> 2 & 1, fl >> 3 & 1, fl >> 4 & 1, pins)
    except (struct.error, IndexError) as e:
        return name, "short payload (%d B): %s  %s" % (len(p), e, p.hex())
    return name, p.hex()


def mini_frames(fn, t0="", t1="~"):
    """The LB Mini's log (lbmini_ubx_log.py): one whole frame per line, as hex."""
    op = bz2.open if fn.endswith(".bz2") else open
    with op(fn, "rt") as fh:
        for line in fh:
            ts, kind, rest = (line.rstrip("\n").split("\t") + ["", ""])[:3]
            if kind == "ubx" and t0 <= ts < t1:
                b = bytes.fromhex(rest)
                yield ts, b[2], b[3], b[6:-2]


def read_log(fn, t0="", t1="~"):
    op = bz2.open if fn.endswith(".bz2") else open
    out = []
    with op(fn, "rt", encoding="latin-1") as fh:
        for line in fh:
            ts, _, text = line.rstrip("\n").partition("\t")
            if t0 <= ts < t1:
                out.append((ts, text))
    return out


if __name__ == "__main__":
    if sys.argv[1] == "--frame":
        print(frame(int(sys.argv[2], 16), int(sys.argv[3], 16),
                    bytes.fromhex(sys.argv[4]) if len(sys.argv) > 4 else b"").hex())
        sys.exit()
    if "lbmini_ubx" in sys.argv[1]:
        F = mini_frames(*sys.argv[1:4])
    else:
        F = frames(*stream(read_log(*sys.argv[1:4])))
    for f in F:
        if f[0] == "lost":
            print("# frames failing the checksum: %d" % f[1])
        else:
            n, s = decode(*f[1:])
            print("%s  %-10s %s" % (f[0], n, s))
