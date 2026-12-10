#!/usr/bin/env python3
"""Rev B tests on the long run's bench, driven from bell: the two locked 33120As on units 4
and 9, read against the splitter's units 1, 2, 10 and 11, which nothing moves.

    python3 hpcheck.py amp UNIT [dB ...]       # AM-to-PM: that unit's 33120A amplitude
    python3 hpcheck.py offset UNIT DF [SECS]   # crosstalk: its 33120A at 10 MHz + DF Hz
    python3 hpcheck.py analyse DIR             # analyse a saved run again

amp     Steps the amplitude by `VOLTage` alone (APPLy would restart the synthesiser and
        come back at a random phase against the reference), alternating every level with
        the starting one, 6 s each, in two passes (forward and reversed), so the
        generator's slow wander comes out as the mean of the neighbouring 0 dB dwells.
        Each level's delay is the unit against the mean of the splitter units.  The steps
        stay below +0.4 dB of 1.47 Vpp into 50 ohm (1.54 Vpp): at 1.56-1.65 Vpp the
        33120A changes its attenuator range and its own phase jumps 190-240 ps (hp.md).
        It changes range again between 1.31 and 1.24 Vpp (-1 to -1.5 dB; -250 ps on the
        top unit, 2026-11-25), so the default levels stay within -1 to +0.4 dB.
offset  Moves the generator to 10 MHz + DF (|DF| <= 10 Hz) for SECS (default 60 s),
        between 20 s at 10 MHz before and after.  A neighbour at a different frequency
        puts a tone at DF on any channel it couples into: the splitter pairs' spectrum
        at DF, in ps peak.  FREQuency restarts the synthesiser, so the unit's phase
        against the splitter comes back at random afterwards (tens of ns).

Borrowing the board.  The long run (night3_revb.sh) is paused through night3/pause, and
this waits for night3/paused, so no two recordings overlap.  The pause expires by itself
if this dies.  The generator is put back as found (function, frequency, amplitude) in a
`finally`, and each run is saved in hpcheck_<kind>_<UTC>/ beside this file.

Bench rules (lab-instrument-control AGENTS.md): both generators are held by GPSDO-PYNQ-Z2
in bench_claims and checked with require(mine=True) before any change; only a running
10 MHz sine is touched, never its load or function.
"""
import json, os, re, shlex, subprocess, sys, time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LIC = os.path.expanduser('~/mudd/lab-instrument-control')
os.environ.setdefault('LAB_INSTRUMENT_CONTROL', LIC)
os.environ.setdefault('PYNQ_HOST', 'xilinx@192.168.8.182')    # xcheck's ssh reads it on import
sys.path[:0] = [HERE, LIC, os.path.join(LIC, 'hp')]
import beats as B                                           # noqa: E402
import xcheck as X                                          # noqa: E402
from hp_33120A import HP33120A                              # noqa: E402
import bench_claims                                         # noqa: E402

PYNQ = os.environ['PYNQ_HOST']
SSH = ['ssh', PYNQ]
# RS-232 adapter of the 33120A on each unit.  The bottom one (A9WV8RTV) was on unit 9 until
# 2026-11-28 ~15:20Z, then on unit 7 (REVC C6), then 9 again; from 2026-11-30 18:4xZ the top
# one is on unit 6 and the bottom one on unit 8.  The old units stay for the runs made before.
GEN = {4: 'A9FCPFEW', 9: 'A9WV8RTV', 7: 'A9WV8RTV', 6: 'A9FCPFEW', 8: 'A9WV8RTV'}
# the splitter's same-polarity units: 1, 2, 10, 11 until 2026-11-30 18:16Z, then 3, 5, 7, 9
# (each run saves the ones it used, so analyse() of an older run is unaffected)
REFS = (3, 5, 7, 9)
DWELL, SETTLE, START = 6.0, 1.0, 2.0       # s per setting; s skipped after a change
NOMINAL = 1.47                             # Vpp into 50 ohm, as Jason set them
VMAX = 1.54                                # below the 33120A's range boundary (1.56)
VMIN = 0.70                                # the board's 0.7 Vpp floor at the SMA


def port(u):
    import glob
    return glob.glob('/dev/serial/by-id/*%s*' % GEN[u])[0]


def sh(cmd, **kw):
    return subprocess.run(SSH + [cmd], capture_output=True, text=True, timeout=120, **kw)


def borrow(seconds):
    """Pause the long run for `seconds` (plus margin) and wait until it says it is idle."""
    sh('echo %d > gpsdo-dmtd/night3/pause' % (time.time() + seconds + 300))
    t0 = time.time()
    while time.time() - t0 < 420:
        if sh('test -f gpsdo-dmtd/night3/paused').returncode == 0:
            return
        time.sleep(3)
    raise SystemExit('the long run never paused (no night3/paused after 420 s)')


def give_back():
    sh('rm -f gpsdo-dmtd/night3/pause')


def record(kind, units, seconds, plan, apply):
    """One recording of `units` while apply(setting) runs through plan [(s, setting)]."""
    stamp = time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())
    out = os.path.join(HERE, 'hpcheck_%s_%s' % (kind, stamp))
    os.makedirs(out)
    ok, here, there = X.ntp_synced()
    if not ok:
        raise SystemExit('clocks not both NTP-synchronized (%r, %r)' % (here, there))
    rec = subprocess.Popen(SSH + ['cd gpsdo-dmtd && ./pynq-run beats.py record %.1f %s 2>&1'
                                  % (seconds, ' '.join(map(str, units)))],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    head = []
    for line in rec.stdout:
        head.append(line)
        if 'recording from' in line:
            break
    else:
        raise IOError('the recording never started:\n' + ''.join(head))
    events = []
    time.sleep(START)
    for dwell, setting in plan:
        t_before = time.time()
        rb = apply(setting)
        events.append(dict(t_before=t_before, t_after=time.time(), set=setting, readback=rb))
        print('  %s  %s -> %s' % (time.strftime('%H:%M:%S'), setting, rb), flush=True)
        time.sleep(max(0.0, dwell - (time.time() - t_before)))
    log = ''.join(head) + rec.communicate(timeout=seconds + 180)[0]
    remote = [w for w in log.split() if w.endswith('.npz')]
    if rec.returncode or not remote:
        raise IOError('recording failed:\n' + log)
    subprocess.run(['scp', '-q', '%s:%s' % (PYNQ, remote[-1]), os.path.join(out, 'beats.npz')],
                   check=True, timeout=180)
    sh('rm -f %s' % shlex.quote(remote[-1]))
    log = re.sub(r'(?<!\S)/\S*/([^/\s]+\.npz)', r'\1', log)
    return out, events, log


def with_generator(u, body):
    """Claims checked, generator snapshot, body(gen), generator put back exactly."""
    res = ['33120A@%s' % GEN[u]]
    bench_claims.require(res, by='GPSDO-PYNQ-Z2', mine=True)
    with HP33120A(serial=port(u)) as g:
        snap = g.wave()
        if snap['function'] != 'SIN' or abs(snap['freq'] - 1e7) > 1 or snap['load'] != 50.0:
            raise SystemExit('unit %d generator is not the 10 MHz sine into 50 ohm it should '
                             'be: %r' % (u, snap))
        try:
            return snap, body(g, snap)
        finally:                       # only what changed: FREQuency re-randomises the phase
            now = g.wave()
            if now['freq'] != snap['freq']:
                g.w('FREQuency %.6f' % snap['freq'])
            if now['vpp'] != snap['vpp']:
                g.w('VOLTage %.4f' % snap['vpp'])
            back = g.wave()
            print('generator on unit %d put back: %r' % (u, back))
            if any(abs(back[k] - snap[k]) > 1e-6 * max(1, abs(snap[k])) for k in ('freq', 'vpp')):
                print('!! NOT as found: %r' % snap)


def amp(u, levels):
    # default: inside one 33120A range (it changes range between -1 and -1.5 dB, and at
    # +0.5 dB, of 1.47 Vpp, and its own phase jumps 190-250 ps there)
    levels = [float(x) for x in levels] or [-0.25, -0.5, -0.75, -1.0, 0.25, 0.4]
    order = levels + levels[::-1]
    plan = [(DWELL, 0.0)]
    for L in order:
        plan += [(DWELL, L), (DWELL, 0.0)]
    seconds = START + DWELL * len(plan) + 4.0
    units = sorted(set(REFS) | {u})

    def body(g, snap):
        v0 = snap['vpp']
        for _, L in plan:
            v = v0 * 10 ** (L / 20)
            if not VMIN <= v <= VMAX:
                raise SystemExit('level %+.2f dB is %.3f Vpp, outside %.2f-%.2f' % (L, v, VMIN, VMAX))

        def apply(L):
            g.w('VOLTage %.4f' % (v0 * 10 ** (L / 20)))
            return round(g.qf('VOLTage?'), 4)
        borrow(seconds + 60)
        try:
            return record('amp%d' % u, units, seconds, plan, apply)
        finally:
            give_back()
    snap, (out, events, log) = with_generator(u, body)
    json.dump(dict(kind='amp', unit=u, refs=REFS, snapshot=snap, plan=plan, events=events,
                   recording_log=log), open(os.path.join(out, 'events.json'), 'w'), indent=1)
    print('saved', out)
    analyse(out)


def offset(u, df, secs):
    if abs(df) > 10:
        raise SystemExit('keep |DF| <= 10 Hz')
    plan = [(20.0, 0.0), (secs, df), (20.0, 0.0)]
    seconds = START + sum(p[0] for p in plan) + 4.0
    units = sorted(set(REFS) | {u})

    def body(g, snap):
        def apply(d):
            g.w('FREQuency %.6f' % (snap['freq'] + d))
            return round(g.qf('FREQuency?') - 1e7, 6)
        borrow(seconds + 60)
        try:
            return record('offset%d' % u, units, seconds, plan, apply)
        finally:
            give_back()
    snap, (out, events, log) = with_generator(u, body)
    json.dump(dict(kind='offset', unit=u, df=df, refs=REFS, snapshot=snap, plan=plan,
                   events=events, recording_log=log),
              open(os.path.join(out, 'events.json'), 'w'), indent=1)
    print('saved', out)
    analyse(out)


# ---------------------------------------------------------------------------------------------
def load(out):
    meta = json.load(open(os.path.join(out, 'events.json')))
    z = np.load(os.path.join(out, 'beats.npz'))
    helper = float(z['helper_hz'][0])
    U = {}
    for name in z.files:
        m = re.match(r'unit(\d+)$', name)
        if m:
            try:
                U[int(m.group(1))] = X.unit(z, name, helper, force=True)
            except Exception as e:                       # a unit with no beat
                print('unit %s: %s' % (m.group(1), e))
    wall = lambda host: float(z['wall0'][0]) + (host - int(z['mono0'][0])) / 1e9
    return meta, z, U, wall


def windows(meta):
    """(start, end, setting) of each dwell in wall time, skipping SETTLE after each change."""
    ev = meta['events']
    ends = [e['t_before'] for e in ev[1:]] + [ev[-1]['t_before'] + meta['plan'][-1][0]]
    return [(e['t_after'] + SETTLE, end - 0.2, e['set']) for e, end in zip(ev, ends)]


def analyse(out):
    meta, z, U, wall = load(out)
    u = meta['unit']
    refs = [r for r in meta['refs'] if r in U]
    series = {}
    for r in refs:
        d, host = X.pair_series(U[u], U[r])               # u - r: falls when u is delayed
        series[r] = (wall(host), d)
    res = dict(kind=meta['kind'], unit=u, refs=refs)
    if meta['kind'] == 'amp':
        last, edges, host = B.bursts(z['unit%d' % u])
        tb = wall(host)
        rows = []
        for a, b, L in windows(meta):
            m = []
            for r in refs:
                t, d = series[r]
                s = (t >= a) & (t < b)
                m.append((d[s].mean(), (d[s] - np.polyval(np.polyfit(t[s] - a, d[s], 1), t[s] - a)).std()))
            s = (tb >= a) & (tb < b)
            rows.append(dict(dB=L, mean=[x[0] for x in m], rms=[x[1] for x in m],
                             edges=float(edges[s].mean()) if s.any() else None))
        # each level against the mean of its neighbouring 0 dB dwells; delay = -(u - r)
        pts = []
        for i, row in enumerate(rows):
            if row['dB'] == 0.0 or i == 0 or i == len(rows) - 1:
                continue
            base = (np.array(rows[i - 1]['mean']) + np.array(rows[i + 1]['mean'])) / 2
            dly = -(np.array(row['mean']) - base)
            pts.append(dict(dB=row['dB'], delay_ps=dly.tolist(), delay_mean=float(dly.mean()),
                            rms_ps=row['rms'], edges=row['edges']))
        zero = [r['mean'] for r in rows if r['dB'] == 0.0]
        res['zero_wander_ps'] = float(np.ptp(np.mean(zero, axis=1)))
        x = np.array([p['dB'] for p in pts]); y = np.array([p['delay_mean'] for p in pts])
        near = np.abs(x) <= 1.0
        k, c = np.polyfit(x[near], y[near], 1)
        res.update(points=pts, ps_per_dB=float(k), residual_ps=float((y[near] - np.polyval([k, c], x[near])).std()))
        # rev A's model: delay = K / A_peak + const
        A = meta['snapshot']['vpp'] * 10 ** (x / 20) / 2
        M = np.vstack([1 / A, np.ones_like(A)]).T
        (K, c2), *_ = np.linalg.lstsq(M, y, rcond=None)
        res.update(K_psV=float(K), K_residual_ps=float((y - M @ [K, c2]).std()))
        print('\n%s, unit %d against %s (the mean of the splitter units)' % (os.path.basename(out), u, refs))
        print('  dB      delay (ps; + = later)   per ref               rms/edge (ps)        edges/transition')
        for p in sorted(pts, key=lambda p: p['dB']):
            print('  %+5.2f   %+7.2f   %s   %s   %s' % (p['dB'], p['delay_mean'],
                  ' '.join('%+6.1f' % v for v in p['delay_ps']),
                  ' '.join('%5.1f' % v for v in p['rms_ps']), p['edges']))
        print('  within +-1 dB: %+.1f ps/dB, residual %.1f ps;  K/A fit over all: K = %.0f ps.V, '
              'residual %.1f ps;  the 0 dB dwells span %.1f ps'
              % (k, res['residual_ps'], K, res['K_residual_ps'], res['zero_wander_ps']))
    else:
        # the tone at DF in each splitter unit against the mean of the other three, while the
        # aggressor is offset, and (the control) in the 10 MHz stretch after it
        df = meta['df']
        win = windows(meta)
        res['tones'] = {}

        def tone(t, d, a, b):
            s = (t >= a) & (t < b)
            tt, dd = t[s] - a, d[s] - d[s].mean()
            M = np.vstack([np.cos(2 * np.pi * df * tt), np.sin(2 * np.pi * df * tt), tt,
                           np.ones_like(tt)]).T
            c, *_ = np.linalg.lstsq(M, dd, rcond=None)
            return float(np.hypot(c[0], c[1])), float((dd - M @ c).std() * np.sqrt(2.0 / len(dd)))
        print('\n%s: %s at 10 MHz %+g Hz; tone at %g Hz, ps peak (1-sigma noise)'
              % (os.path.basename(out), 'unit %d' % u, df, abs(df)))
        for v in refs:
            others = [r for r in refs if r != v]
            sv = [X.pair_series(U[v], U[r]) for r in others]
            t = wall(sv[0][1])
            d = np.mean([np.interp(sv[0][1], h, x) for x, h in sv], axis=0)
            on, ctl = tone(t, d, *win[1][:2]), tone(t, d, *win[2][:2])
            res['tones']['%d' % v] = dict(peak_ps=on[0], sigma_ps=on[1], control_ps=ctl[0],
                                          control_sigma_ps=ctl[1])
            print('  unit %2d against the other splitter units: %.3f (%.3f) offset; %.3f (%.3f) '
                  'control' % (v, on[0], on[1], ctl[0], ctl[1]))
    json.dump(res, open(os.path.join(out, 'result.json'), 'w'), indent=1)
    return res


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    if a[0] == 'amp':
        amp(int(a[1]), a[2:])
    elif a[0] == 'offset':
        offset(int(a[1]), float(a[2]), float(a[3]) if len(a) > 3 else 60.0)
    elif a[0] == 'analyse':
        analyse(a[1])
    else:
        raise SystemExit(__doc__)
