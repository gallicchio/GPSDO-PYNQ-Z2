#!/usr/bin/env python3
"""The beat frequency as a variable: record the bench at several helper frequencies, on bell.

    python3 helper_sweep.py run [beat_Hz ...]    # default 630 1234.4 1890 2490 3690
    python3 helper_sweep.py analyse DIR

Why.  One helper cycle is q = 100 ns x f_beat / f_helper of input phase: 12.34 ps at the
standard 1234.4 Hz beat.  A source whose alternate cycles differ by delta locks every
transition to one parity of input cycle while delta > q (each beat-to-beat step an odd
number of helper cycles), and only partly once q > delta: then, with no noise, a share
0.5 + delta / 2q of the steps is odd.  So the lock against q measures delta.  The same
recordings give each pair's noise against the beat, which is the trade the helper's
frequency sets: finer steps (a lower beat) against fewer transitions a second.

Each beat avoids the 60 Hz comb by >= 20 Hz (the design rule).  The run borrows the board
from the long run (night3/pause, as hpcheck.py), programs the helper with helper_set.py,
records 60 s of units 1, 2, 9, 10, 11, 13, and at the end runs bringup.py, which puts the
standard image back and checks it, before giving the board back.  Saved in
helper_sweep_<UTC>/.
"""
import contextlib, functools, glob, io, json, os, re, subprocess, sys, time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hpcheck as H                                          # noqa: E402 (borrow, X, B, ssh)
B, X = H.B, H.X
UNITS = (1, 2, 9, 10, 11, 13)
SPLIT = (1, 2, 10, 11)
SECS = 60.0
INPUTS = '1,2,4,6,9,10,11,13'


def run(beats):
    stamp = time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())
    out = os.path.join(HERE, 'helper_sweep_%s' % stamp)
    os.makedirs(out)
    log = []
    H.borrow(len(beats) * 150 + 240)
    try:
        for fb in beats:
            fh = 10e6 + fb
            r = H.sh('cd gpsdo-dmtd && ./pynq-run helper_set.py %.1f 2>&1' % fh)
            print(r.stdout.strip()); log.append(dict(beat=fb, set=r.stdout, rc=r.returncode))
            if r.returncode:
                print('helper not clean at %.1f Hz: skipped' % fh)
                continue
            r = H.sh('cd gpsdo-dmtd && ./pynq-run beats.py record %.0f %s 2>&1'
                     % (SECS, ' '.join(map(str, UNITS))))
            names = [w for w in r.stdout.split() if w.endswith('.npz')]
            print(r.stdout.strip().splitlines()[-1][:200])
            if not names:
                log[-1]['record'] = r.stdout
                continue
            local = os.path.join(out, 'beat_%07.1f.npz' % fb)
            subprocess.run(['scp', '-q', '%s:%s' % (H.PYNQ, names[-1]), local], check=True, timeout=180)
            H.sh('rm -f %s' % names[-1])
            log[-1]['record'] = re.sub(r'(?<!\S)/\S*/([^/\s]+\.npz)', r'\1', r.stdout)
    finally:
        r = H.sh('cd gpsdo-dmtd && ./pynq-run bringup.py --inputs %s > night3/bringup_%s_after_helper_sweep.txt 2>&1;'
                 ' grep -E "CLK0|helper slips|checks," night3/bringup_%s_after_helper_sweep.txt' % (INPUTS, stamp, stamp))
        print('put back:\n' + r.stdout)
        log.append(dict(restore=r.stdout))
        H.give_back()
    json.dump(log, open(os.path.join(out, 'log.json'), 'w'), indent=1)
    analyse(out)


def last_edges(z, u):
    t = z['unit%d' % u][:, 2].astype(np.int64)
    new = np.concatenate(([True], np.diff(t) > 1000))
    idx = np.flatnonzero(new)
    return t[np.concatenate((idx[1:] - 1, [len(t) - 1]))]


def analyse(out):
    rows = []
    for fn in sorted(glob.glob(os.path.join(out, 'beat_*.npz'))):
        z = np.load(fn)
        h = float(z['helper_hz'][0])
        P0 = h / (h - 10e6)
        B.find_period = functools.partial(FIND, lo=0.75 * P0, hi=1.33 * P0)
        U, row = {}, dict(beat=float(re.search(r'beat_([\d.]+)\.npz', fn).group(1)), helper=h)
        for u in UNITS:
            with contextlib.redirect_stdout(io.StringIO()):
                try:
                    U[u] = X.unit(z, 'unit%d' % u, h, force=True)
                except Exception:
                    continue
            t = last_edges(z, u)
            d = np.diff(t); d = d[(d > 0.75 * U[u]['P']) & (d < 1.33 * U[u]['P'])]
            row['unit%d' % u] = dict(P=float(U[u]['P']), q=1e5 / U[u]['P'], odd=float(np.mean(d % 2)))
        row['pairs'] = {}
        for a, b in ((2, 1), (11, 10), (10, 1), (11, 1), (10, 2), (11, 2), (9, 1)):
            if a in U and b in U:
                x, host = X.pair_series(U[a], U[b])
                n = np.arange(len(x)); xd = x - np.polyval(np.polyfit(n, x, 1), n)
                ts = (host - host[0]) / 1e9
                means = [xd[(ts >= s) & (ts < s + 1)].mean() for s in range(int(ts[-1]))]
                row['pairs']['%d-%d' % (a, b)] = dict(mean=float(np.mean(x)), rms=float(xd.std()),
                                                      sd_1s=float(np.std(means)), n=len(x))
        rows.append(row)
    print('\n%s' % os.path.basename(out))
    print(' beat Hz   q ps   odd share: splitter units 1 2 10 11 | 9 (33120A) | 13 (HO)   '
          'delta = (2s-1)q if partial')
    for r in rows:
        s = [r.get('unit%d' % u, {}).get('odd', np.nan) for u in SPLIT]
        q = np.mean([r['unit%d' % u]['q'] for u in SPLIT if 'unit%d' % u in r])
        sm = np.nanmean(s)
        dl = '>= q (full lock)' if sm > 0.98 else '%.1f ps' % ((2 * sm - 1) * q)
        print(' %7.1f  %5.2f   %s | %.3f | %.3f   %s' % (
            r['beat'], q, ' '.join('%.3f' % v for v in s), r.get('unit9', {}).get('odd', np.nan),
            r.get('unit13', {}).get('odd', np.nan), dl))
    print('\n beat Hz   per pair: rms per transition ps / sd of 1 s means ps / mean ps')
    for r in rows:
        print(' %7.1f  ' % r['beat'] + '  '.join('%s %.1f/%.3f/%+.1f' % (k, p['rms'], p['sd_1s'], p['mean'])
                                             for k, p in r['pairs'].items()))
    json.dump(rows, open(os.path.join(out, 'result.json'), 'w'), indent=1)
    return rows


FIND = B.find_period

if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['run']:
        run([float(x) for x in a[1:]] or [630.0, 1234.4, 1890.0, 2490.0, 3690.0])
    elif a[:1] == ['analyse']:
        analyse(a[1])
    else:
        raise SystemExit(__doc__)
