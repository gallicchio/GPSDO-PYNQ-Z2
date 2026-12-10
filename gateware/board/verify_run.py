#!/usr/bin/env python3
"""Check a week_record.py run as it arrived on bell: nothing lost between the PYNQ and here.

    python3 verify_run.py RUN_DIR          # e.g. gpsdo_units_20261209/baseline_20261210

For every cont_<UTC>/ session in RUN_DIR:
  - every chunk_*.npz.bz2 decodes (bzip2's and the .npz's CRCs pass) and its numbers run
    0, 1, 2, ... with none missing (the last few may still be on the PYNQ);
  - within each unit, the core timestamps only increase and the edge counts never go back
    (modulo the 32-bit register), within each chunk and across every chunk boundary, and the
    boundary gap is reported (the recorder starts the next chunk at once);
  - every witness_*.npz.bz2 (the raw rows, kept hourly) matches its chunk exactly: counts
    and timestamps identical, the first host time identical;
  - the PYNQ's own check: the "verified" / "VERIFY FAILED" in log.txt for each chunk;
  - the poll stalls (`stalls`), as time lost to sampling.
Exits 1 if anything fails.
"""
import glob
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chunkio                                     # noqa: E402


def session(d):
    bad = []
    files = sorted(glob.glob(os.path.join(d, 'chunk_*.npz.bz2')))
    nums = [int(re.search(r'chunk_(\d+)', f).group(1)) for f in files]
    if nums and nums != list(range(nums[0], nums[0] + len(nums))):
        bad.append('missing chunks: %s' % sorted(set(range(nums[0], nums[-1] + 1)) - set(nums)))
    if nums and nums[0] != 0:
        bad.append('first chunk is %d' % nums[0])
    log = open(os.path.join(d, 'log.txt')).read() if os.path.exists(os.path.join(d, 'log.txt')) else ''
    verified = len(re.findall(r'chunk \d+: .*verified', log))
    failed = len(re.findall(r'VERIFY FAILED', log))
    if failed:
        bad.append('%d chunks VERIFY FAILED on the PYNQ' % failed)
    last = {}
    gaps, stall_ns, rows = [], 0, 0
    span = [None, None]
    for f, n in zip(files, nums):
        try:
            z = chunkio.load(f)
        except Exception as e:
            bad.append('%s does not load: %r' % (os.path.basename(f), e))
            continue
        stall_ns += int(z['stalls'][:, 1].sum()) if 'stalls' in z else 0
        live = z.get('live')
        if live is not None and len(live):
            span[0] = live[0, 0] if span[0] is None else span[0]
            span[1] = live[-1, 0]
        for k in sorted(z):
            if not k.startswith('unit'):
                continue
            r = z[k]
            rows += len(r)
            if len(r) == 0:
                continue
            if np.any(np.diff(r[:, 2]) <= 0):
                bad.append('%s %s: timestamps not increasing' % (os.path.basename(f), k))
            if np.any(np.diff(r[:, 1]) % (1 << 32) == 0) or np.any((np.diff(r[:, 1]) % (1 << 32)) > (1 << 31)):
                bad.append('%s %s: counts not advancing' % (os.path.basename(f), k))
            if k in last:
                lt, lc = last[k]
                if r[0, 2] <= lt or (r[0, 1] - lc) % (1 << 32) == 0:
                    bad.append('%s %s: does not continue the previous chunk' % (os.path.basename(f), k))
                gaps.append((r[0, 2] - lt) / float(z['helper_hz'][0]))
            last[k] = (r[-1, 2], r[-1, 1])
        w = f.replace('chunk_', 'witness_')
        if os.path.exists(w):
            wz = chunkio.load(w)
            for k in z:
                if k.startswith('unit'):
                    a, b = wz[k], z[k]
                    if a.shape != b.shape or not np.array_equal(a[:, 1:], b[:, 1:]) or (len(a) and a[0, 0] != b[0, 0]):
                        bad.append('%s: %s differs from its witness' % (os.path.basename(f), k))
    secs = (span[1] - span[0]) / 1e9 if span[0] is not None else 0
    wit = len(glob.glob(os.path.join(d, 'witness_*.npz.bz2')))
    g = np.array(gaps) if gaps else np.zeros(1)
    print('%s: %d chunks (%s), %d witnesses, %.1f M rows; PYNQ verified %d; boundary gaps '
          'median %.2f ms, max %.0f ms; stalls %.2f %% of %.0f min'
          % (os.path.basename(d), len(files), '%d-%d' % (nums[0], nums[-1]) if nums else '-', wit,
             rows / 1e6, verified, np.median(g) * 1e3, g.max() * 1e3,
             100 * stall_ns / 1e9 / max(secs, 1), secs / 60))
    for b in bad[:12]:
        print('    FAIL', b)
    return bad


def main():
    run = sys.argv[1]
    bad = []
    for d in sorted(glob.glob(os.path.join(run, 'cont_*'))):
        bad += session(d)
    print('%d failures' % len(bad))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
