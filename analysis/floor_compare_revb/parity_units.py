"""Which units' 10 MHz carries a 5 MHz-family component: REVC_NOTES C3's test, per unit, on
week_record.py's chunks.

    python3 parity_units.py RUN_DIR STRIDE OUT.json     # every STRIDE-th chunk_*.npz.bz2

For each unit and chunk: the share of beat-to-beat steps (the last edge of each transition's
burst to the next) that are an odd number of helper cycles.  1.00 in every chunk means every
transition locks to one parity of input cycle: alternate input cycles arrive early and late.
A clean source wanders about 0.3-0.7 from chunk to chunk.  Also the edges per transition
(1.00 for a single clean crossing).  PAPER_PLAN.md section 3 has the December 2026 results.
"""
import glob, json, os, sys
import multiprocessing as mp
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "gateware", "board"))
from chunkio import load

def ends(t):
    new = np.concatenate(([True], np.diff(t) > 1000))     # last edge of each burst
    idx = np.flatnonzero(new)
    return t[np.concatenate((idx[1:] - 1, [len(t) - 1]))]

def one(fn):
    z = load(fn)
    out = {"f": fn.split("/")[-1]}
    for u in range(1, 14):
        k = "unit%d" % u
        if k not in z or len(z[k]) < 5000:
            continue
        t = ends(z[k][:, 2].astype(np.int64))
        d = np.diff(t)
        d1 = d[(d > 4000) & (d < 12000)]
        if len(d1) < 1000:
            continue
        P = float(d1.mean())
        frac = P - np.floor(P)
        # a clean source: steps floor(P) and ceil(P), so odd share = frac or 1-frac
        clean = frac if int(np.floor(P)) % 2 == 0 else 1 - frac
        out[u] = dict(P=P, odd=float(np.mean(d1 % 2)), clean=float(clean), n=int(len(d1)),
                      burst=float(len(z[k]) / max(len(t), 1)))
    return out

if __name__ == "__main__":
    d, stride, o = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    files = sorted(glob.glob(d + "/chunk_*.npz.bz2"))[::stride]
    with mp.get_context("fork").Pool(16) as p:
        R = p.map(one, files)
    json.dump(R, open(o, "w"))
    print(len(R), "chunks")
