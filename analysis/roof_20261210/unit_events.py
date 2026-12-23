#!/usr/bin/env python3
"""Every chunk, every unit: where a PPS goes missing or jumps, where a 10 MHz drops out or
chatters, and where a unit's frequency steps.  The evidence behind GPSDO_QUIRKS.md.

    python3 unit_events.py [RUN_DIR [OUT_PREFIX]]        # default: the roof run, unit_events
    REUSE=1 python3 unit_events.py ...                      # the episode list again, from OUT_PREFIX.json
    ADD=1 python3 unit_events.py ...                        # keep OUT_PREFIX.json's chunks, scan only new ones
The roof run is taken to roof.RUN_END: the takedown after it is no event of the units'.

RUN_DIR is a run (all its cont_* directories) or one cont_* directory.  The unit names are the
roof's cabling (2026-12-10 00:30Z on).  A unit's PPS is checked only if most of its chunks are on
the reference's second (within 1 ms): not in the basement, where nothing had GPS.

For each chunk (60 s) and each unit it records:
- PPS (inputs P1-P9, P11, P12): pulses against the reference PPS (the ZYT-Samsung's, P12; the TF's, P11,
  where the ZYT-Samsung's is short), the median offset to the reference, and the largest departure
  from that median.  A unit whose PPS stops shows missing pulses; one that comes back off time
  shows a departure.
- 10 MHz (channels 1-13): its beat edges, intervals under half the median (chatter, or the
  squarer oscillating with no input), the longest interval (the input absent), and its
  frequency against unit 12 from the mean of its clean intervals (within 10 % of the median).
  Resolution ~2e-11 a chunk; the HP's channel (10) has ~2.7 edges a beat, so its frequency
  here is not meaningful.

Then it lists, per unit, the episodes: runs of chunks with any of
- PPS: 2 or more missing, or a departure over 1 us;
- 10 MHz: an interval over 10 ms (12 beats), or more short intervals than 1.25 times the unit's
  own 95th percentile and than 100 (channels 10 and 13 chatter all the time);
- frequency: a chunk more than 10 ppb from the median of the unit's 5 chunks before (a step,
  not the drone candidates' slow temperature wander of tens of ppb an hour).
Chunks where 10 or more channels have an interval over 10 ms are recorder glitches (FIFO
overflow), listed once and not charged to the units.

Writes OUT_PREFIX.json (per chunk) and OUT_PREFIX.txt (the episodes).  ~3 min for 2500 chunks
on 12 workers.
"""
import calendar
import glob
import json
import multiprocessing as mp
import os
import sys
import time

import numpy as np

REPO = "/home/jason/pcbs/GPSDO-PYNQ-Z2"
sys.path.insert(0, REPO + "/gateware/board")
import chunkio  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
RUN = sys.argv[1] if len(sys.argv) > 1 else REPO + "/gateware/board/gpsdo_units_20261209/roof_20261210"
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "unit_events")
NAMES = {1: "TM4313", 2: "PLL-GPSDO tape", 3: "LBE-1421 drone", 4: "PLL-GPSDO no tape",
         5: "LBE-1421 cart", 6: "Amazon knob screen", 7: "BG7TBL green+silver", 8: "TM-4",
         9: "PLL-GPSDO black box", 10: "HP 10811B", 11: "TF-GNSSDO-10", 12: "ZYT-Samsung",
         13: "FE-5680A Rb"}
PPS_UNITS = (1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12)


def pps_stats(p, ref, h):
    if len(p) == 0:
        return dict(n=0)
    j = np.searchsorted(ref, p).clip(1, len(ref) - 1)
    near = np.where(np.abs(ref[j] - p) < np.abs(ref[j - 1] - p), ref[j], ref[j - 1])
    off = (p - near) / h * 1e6                                   # us
    med = float(np.median(off))
    return dict(n=int(len(p)), off_us=round(med, 3), dep_us=round(float(np.abs(off - med).max()), 3))


def beat_stats(t, h):
    t = t.astype(np.int64)
    if len(t) < 1000:
        return dict(e=int(len(t)))
    d = np.diff(t)
    med = float(np.median(d))
    clean = d[(d > 0.9 * med) & (d < 1.1 * med)]
    return dict(e=int(len(t)), short=int((d < 0.5 * med).sum()), gap_s=round(float(d.max()) / h, 4),
                per=float(clean.mean()) if len(clean) > 100 else None, t0=int(t[0]))


def one(fn):
    n = int(os.path.basename(fn).split("_")[1].split(".")[0])
    try:
        z = chunkio.load(fn)
    except Exception as e:                                       # noqa: BLE001
        return dict(file=os.path.relpath(fn, os.path.dirname(os.path.dirname(fn))), n=n, err=str(e)[:200])
    h = float(z["helper_hz"][0])
    r = dict(file=os.path.relpath(fn, os.path.dirname(os.path.dirname(fn))), n=n, h=h, t=float(np.asarray(z["t_chunk"]).ravel()[0]))
    pps = {u: np.asarray(z.get("f_pps%d" % u, []), dtype=np.int64).ravel() for u in PPS_UNITS}
    ref_u = 12 if len(pps[12]) >= 55 else 11
    r["pps_ref"] = ref_u
    r["nref"] = int(len(pps[ref_u]))
    if len(pps[ref_u]) >= 2:
        r["pps"] = {u: pps_stats(pps[u], pps[ref_u], h) for u in PPS_UNITS if u != ref_u}
    r["beat"] = {u: beat_stats(np.asarray(z["unit%d" % u])[:, 2], h) for u in range(1, 14)
                 if "unit%d" % u in z and len(z["unit%d" % u])}
    p12 = r["beat"].get(12, {}).get("per")
    for u, b in r["beat"].items():
        if b.get("per") and p12:
            b["y_ppb"] = round(h * (1 / p12 - 1 / b["per"]) / 1e7 * 1e9, 3)   # unit u minus unit 12
    return r


def pst(t):
    return time.strftime("%m-%d %H:%M", time.gmtime(t - 8 * 3600))


def episodes(R):
    R = [r for r in R if "err" not in r]
    glitch = [r for r in R if sum(1 for b in r["beat"].values() if b.get("gap_s", 0) > 0.01) >= 10]
    gset = {r["file"] for r in glitch}
    out = ["Recorder glitches (an interval over 10 ms on 10 or more channels at once): " +
           (", ".join("%s (%s PST)" % (r["file"][:-8], pst(r["t"])) for r in glitch) or "none")]
    for u in range(1, 14):
        shorts = np.array([r["beat"][u]["short"] for r in R if u in r["beat"] and "short" in r["beat"][u]])
        lim_short = max(100, 1.25 * float(np.percentile(shorts, 95)) if len(shorts) else 100)
        yhist, flags = [], {}
        offs = [abs(r["pps"][u].get("off_us", 1e9)) for r in R if "pps" in r and u in r["pps"]]
        pps_ok = bool(offs) and np.mean(np.array(offs) < 1000) > 0.5   # on the reference's second (GPS)
        for i, r in enumerate(R):
            if r["file"] in gset:
                continue
            f = []
            if pps_ok and "pps" in r and u in r["pps"]:
                p = r["pps"][u]
                miss = r["nref"] - p["n"]
                if miss >= 2:
                    f.append("PPS -%d" % miss)
                if p.get("dep_us", 0) > 1:
                    f.append("PPS off %.3g us" % p["dep_us"])
            b = r["beat"].get(u, {})
            if b.get("gap_s", 0) > 0.01:
                f.append("10 MHz gap %.2f s" % b["gap_s"])
            if b.get("short", 0) > lim_short:
                f.append("chatter %d" % b["short"])
            y = b.get("y_ppb")
            if y is not None and u != 10:
                if len(yhist) >= 5 and abs(y - np.median(yhist[-5:])) > 10:
                    f.append("freq %+.0f ppb" % (y - np.median(yhist[-5:])))
                yhist.append(y)
            if f:
                flags[i] = (r["t"], f)
        eps, cur = [], None
        for i in sorted(flags):                       # i: the chunk's place in time order
            if cur and i - cur[-1][0] <= 2:
                cur.append((i, *flags[i]))
            else:
                cur = [(i, *flags[i])]
                eps.append(cur)
        out.append("")
        out.append("== unit %d %s: %d episodes, %d chunks flagged (chatter limit %d short intervals a chunk%s)"
                   % (u, NAMES[u], len(eps), len(flags), lim_short,
                      "" if pps_ok or u not in PPS_UNITS or u == 12 else
                      "; PPS not checked: most chunks not on the reference's second"))
        for e in eps:
            kinds = sorted({k.split(" ")[0] + (" " + k.split(" ")[1] if k.startswith(("PPS", "10")) else "")
                            for _, _, f in e for k in f})
            worst = []
            for _, _, f in e:
                worst += f
            out.append("  %s PST to %s  chunks %s-%s  %s  | %s" % (
                pst(e[0][1]), pst(e[-1][1] + 60)[6:], R[e[0][0]]["file"].replace("chunk_", "")[:-8],
                R[e[-1][0]]["file"].replace("chunk_", "")[:-8].split("/")[-1], ", ".join(kinds),
                "; ".join(worst[:4]) + (" ..." if len(worst) > 4 else "")))
    return "\n".join(out) + "\n"


def in_run(r):
    import roof
    end = calendar.timegm(time.strptime(roof.RUN_END, "%Y-%m-%dT%H:%MZ"))
    return os.path.realpath(RUN) != os.path.realpath(roof.RUN) or r.get("t", 0) <= end


def intkeys(R):
    for r in R:
        for k in ("pps", "beat"):
            if k in r:
                r[k] = {int(u): v for u, v in r[k].items()}
    return R


if __name__ == "__main__":
    if os.environ.get("REUSE") and os.path.exists(OUT + ".json"):      # episodes only, from the last scan
        R = intkeys(json.load(open(OUT + ".json")))
    else:
        fns = sorted(glob.glob(os.path.join(RUN, "chunk_*.npz.bz2")) or
                     glob.glob(os.path.join(RUN, "cont_*", "chunk_*.npz.bz2")))
        old = intkeys(json.load(open(OUT + ".json"))) if os.environ.get("ADD") and os.path.exists(OUT + ".json") else []
        have = {r["file"] for r in old if "err" not in r}
        fns = [f for f in fns if os.path.relpath(f, os.path.dirname(os.path.dirname(f))) not in have]
        with mp.Pool(12) as p:
            R = [r for r in old if r["file"] in have] + p.map(one, fns, chunksize=4)
        R = [r for r in R if in_run(r)]
        R.sort(key=lambda r: (r.get("t", 0), r["n"]))
        json.dump(R, open(OUT + ".json", "w"))
    txt = "unit_events.py: %d chunks of %s, %s to %s PST\n\n" % (
        len(R), os.path.relpath(RUN, REPO), pst(R[0]["t"]), pst(R[-1]["t"])) + episodes(R)
    open(OUT + ".txt", "w").write(txt)
    print(txt)
