#!/usr/bin/env python3
"""Did unit 9's chatter (chunks 34-46, 49, 68 of the roof run) disturb the other channels?
ADEV at 10 ms and 100 ms of locked pairs, chatter chunks vs clean chunks."""
import glob, os, sys
import multiprocessing as mp
import numpy as np
REPO = "/home/jason/pcbs/GPSDO-PYNQ-Z2"
sys.path.insert(0, REPO + "/analysis/gpsdo_units_20261209"); sys.path.insert(0, REPO + "/gateware/board")
import chunkio            # noqa: E402
import night as N         # noqa: E402
RUN = REPO + "/gateware/board/gpsdo_units_20261209/roof_20261210"
PAIRS = [(8, 12), (10, 12), (7, 12), (1, 12), (11, 12), (13, 12)]
BAD = set(range(34, 47)) | {49, 68}


def one(fn):
    z = chunkio.load(fn); h = float(z["helper_hz"][0]); U = N.load_units(z, range(1, 14))
    out = {"n": int(os.path.basename(fn).split("_")[1].split(".")[0])}
    for a, r in PAIRS:
        if a not in U or r not in U:
            continue
        x, l = N.pair(U[a], U[r])
        idx, tc, xm = N.bins(x, l, h); t, xf, empty = N.filled(idx, tc, xm); xf, slips, spikes = N.clean(xf)
        out[(a, r)] = (N.devs(xf, 100.0, (0.01, 0.1)), slips, spikes)
    return out


def adev(d, i):
    dv = d[0]
    if isinstance(dv, dict):
        for k in ("adev", "oadev"):
            if k in dv:
                return float(np.asarray(dv[k])[i])
    a = np.asarray(dv)
    return float(a[0][i] if a.ndim > 1 else a[i])


if __name__ == "__main__":
    fns = [f for f in sorted(glob.glob(RUN + "/cont_*/chunk_*.npz.bz2"))
           if 26 <= int(os.path.basename(f).split("_")[1].split(".")[0]) <= 70]
    with mp.get_context("fork").Pool(20) as p:
        res = sorted(p.map(one, fns), key=lambda r: r["n"])
    print("devs format:", type(res[0][PAIRS[0]][0]))
    print("chunk   " + "   ".join(f"{a}-{r:<3d}" for a, r in PAIRS) + "  ADEV(10 ms) x1e-10; slips/spikes on 8-12")
    for r in res:
        print(f"{r['n']:4d}{'*' if r['n'] in BAD else ' '}  " + "  ".join(
            f"{adev(r[p], 0) * 1e10:6.3f}" if p in r else "   nan" for p in PAIRS)
            + f"   {r[(8, 12)][1]}/{r[(8, 12)][2]}" if (8, 12) in r else "")
    for i, tau in ((0, "10 ms"), (1, "100 ms")):
        print(f"ADEV({tau}) ratio, chatter/clean:")
        for p in PAIRS:
            b = [adev(r[p], i) for r in res if r["n"] in BAD and p in r]
            g = [adev(r[p], i) for r in res if r["n"] not in BAD and p in r]
            print(f"   {p}: chatter {np.mean(b):.3e}  clean {np.mean(g):.3e} (sd {np.std(g):.1e})  ratio {np.mean(b) / np.mean(g):.3f}")
