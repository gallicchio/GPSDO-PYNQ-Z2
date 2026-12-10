import glob, os, sys, json
import numpy as np
from multiprocessing import Pool
B = "/home/jason/pcbs/GPSDO-PYNQ-Z2/gateware/board"
files = sorted(glob.glob(B + "/night2_20261124T2140Z/beats_1_2_4_6_9_10_11_13_*.npz"))
files += sorted(glob.glob(B + "/night_20261124T0711Z/beats_*.npz"))[::3]

def ts(z, u):
    r = z["unit%d" % u]
    t = r[:, 2].astype(np.int64)
    new = np.concatenate(([True], np.diff(t) > 1000))     # last edge of each burst
    idx = np.flatnonzero(new); ends = np.concatenate((idx[1:] - 1, [len(t) - 1]))
    return t[ends]

def one(fn):
    z = np.load(fn); out = {"f": os.path.basename(fn), "night": 2 if "night2" in fn else 1}
    T = {}
    for u in (1, 2, 4, 9, 10, 11, 13):
        if "unit%d" % u not in z.files or len(z["unit%d" % u]) < 10000:
            continue
        t = ts(z, u); d = np.diff(t); d1 = d[(d > 4000) & (d < 12000)]
        T[u] = t
        out[u] = dict(P=float(d1.mean()), odd=float(np.mean(d1 % 2)),
                      vals=np.unique(d1, return_counts=True)[0][:0].tolist())
    for a, b in ((2, 1), (10, 1), (11, 1), (11, 10), (4, 1), (9, 1), (13, 1)):
        if a in T and b in T:
            tb = T[b]; i = np.searchsorted(tb, T[a]); i = np.clip(i, 1, len(tb) - 1)
            near = np.where(np.abs(T[a] - tb[i - 1]) < np.abs(T[a] - tb[i]), tb[i - 1], tb[i])
            dd = T[a] - near
            out["%d-%d" % (a, b)] = float(np.mean(dd % 2))
    return out

if __name__ == "__main__":
    with Pool(16) as p:
        R = p.map(one, files)
    json.dump(R, open(sys.argv[1], "w"))
