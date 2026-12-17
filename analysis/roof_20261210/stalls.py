"""When in each chunk did the recorder's drain stall (gaps of 100 ms or more between FIFO reads)?

    python3 stalls.py CHUNK...      # 2026-12-17: every overflow is a stall at a chunk boundary (GPSDO_QUIRKS.md)
"""
import bz2, io, sys, datetime as dt, numpy as np
D = "/home/jason/pcbs/GPSDO-PYNQ-Z2/gateware/board/gpsdo_units_20261209/roof_20261210/cont_20261210T224001Z"
for n in map(int, sys.argv[1:]):
    try:
        z = np.load(io.BytesIO(bz2.open("%s/chunk_%05d.npz.bz2" % (D, n)).read()))
    except FileNotFoundError:
        print(n, "not on bell"); continue
    w0, m0 = float(z["wall0"][0]), int(z["mono0"][0])
    tc = float(z["t_chunk"][0]); fs = z["fifo_stats"]
    out = []
    for last, gap in z["stalls"]:
        t = w0 + (int(last) - m0) / 1e9
        out.append("%s +%.2f s" % (dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%H:%M:%S.%f")[:-4], gap / 1e9))
    print(n, dt.datetime.fromtimestamp(tc, dt.timezone.utc).strftime("%m-%d %H:%M:%SZ end"),
          "seqgaps %d lost %d" % (fs[2], fs[3]), "| stalls:", "; ".join(out))
