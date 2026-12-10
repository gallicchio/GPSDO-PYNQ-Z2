#!/usr/bin/env python3
"""Each roof chunk on bell: every unit's mean frequency over the chunk against the TF-GNSSDO
(unit 11, GPS-locked), in ppb, so units with no serial status (2, 4, 6, 9) show whether they
have locked.  Loops: every 2 min, new chunks only.  STATUS/EVENT lines to stdout.
    python3 roof_freq.py [--once]"""
import datetime as dt, glob, os, sys, time
import numpy as np
REPO = "/home/jason/pcbs/GPSDO-PYNQ-Z2"
sys.path.insert(0, os.path.join(REPO, "analysis", "gpsdo_units_20261209"))
sys.path.insert(0, os.path.join(REPO, "gateware", "board"))
import chunkio            # noqa: E402
import night as N         # noqa: E402
RUN = os.path.join(REPO, "gateware/board/gpsdo_units_20261209/roof_20261210")
REF = 11
LOCK = 0.2                # ppb: within this of the TF for 3 chunks running = locked
UNLOCK = 1.0              # ppb: beyond this for 3 chunks running = lost (hysteresis: LBEs steer in 0.1-0.5 ppb steps)
QUIET_BEFORE = time.time() - 600   # on a restart, don't repeat events for chunks already reported
NAMES = {1: "TM4313", 2: "PLL tape", 3: "LBE drone", 4: "PLL no tape", 5: "LBE cart", 6: "Amazon",
         7: "BG7TBL g+s", 8: "TM-4", 9: "PLL black box", 10: "HP (free)", 12: "ZYT", 13: "Rb (free)"}

def ys(fn):
    z = chunkio.load(fn)
    h = float(z["helper_hz"][0])
    U = N.load_units(z, range(1, 14))
    off = N.wall_offset(z, U, h)
    out, tmid = {}, None
    for a in NAMES:
        if a not in U or REF not in U:
            continue
        x, l = N.pair(U[a], U[REF])
        if len(x) < 2000:
            continue
        idx, tc, xm = N.bins(x, l, h)
        t, xf, empty = N.filled(idx, tc, xm)
        xf, slips, spikes = N.clean(xf)
        t = t[5:len(t) - 5]
        ts = (t + 0.5) * N.BIN / 1e9
        out[a] = float(np.polyfit(ts - ts.mean(), xf, 1)[0]) * 1e-12 * 1e9   # ppb
        tmid = tmid or off + float(ts.mean())                                   # the chunk's middle, UTC
    return tmid or off, out

done, hist, locked = set(), {}, {}
while True:
    new = [f for f in sorted(glob.glob(RUN + "/cont_*/chunk_*.npz.bz2")) if f not in done]
    last = None
    for fn in new:
        try:
            off, y = ys(fn)
        except Exception as e:                       # noqa: BLE001
            print(f"EVENT freq check failed on {os.path.basename(fn)}: {e!r}", flush=True)
            done.add(fn); continue
        done.add(fn); last = (fn, off, y)
        when = dt.datetime.fromtimestamp(off, dt.timezone.utc).strftime("%H:%MZ")
        for a, v in y.items():
            h = hist.setdefault(a, []); h.append(abs(v)); del h[:-3]
            was = locked.get(a, False)
            now_locked = (len(h) == 3 and max(h) < LOCK) if not was else not (len(h) == 3 and min(h) > UNLOCK)
            if now_locked != was:
                if (now_locked or a in locked) and off > QUIET_BEFORE:
                    print(f"EVENT freq {NAMES[a]} (unit {a}) {'LOCKED' if now_locked else 'LEFT LOCK'} to the TF "
                          f"by {when} chunk ({v:+.3f} ppb)", flush=True)
                locked[a] = now_locked
    if last:
        fn, off, y = last
        when = dt.datetime.fromtimestamp(off, dt.timezone.utc).strftime("%H:%MZ")
        print(f"STATUS freq vs TF, chunk {os.path.basename(fn)[6:11]} ({when}), ppb: " +
              ", ".join(f"{a} {NAMES[a]} {y[a]:+.3g}" for a in sorted(y)), flush=True)
    if "--once" in sys.argv:
        break
    time.sleep(120)
