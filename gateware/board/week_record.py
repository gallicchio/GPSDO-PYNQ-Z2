#!/usr/bin/env python3
"""Every transition on every unit and every pps edge, without a break, for as long as it
runs: the recorder of the week-long outdoor run.  gpsdo_week.sh starts it and watches it.

    ./pynq-run week_record.py RUN_DIR [CHUNK_S [UNIT...]]     # default 60 s, units 1-13
    touch RUN_DIR/cont_<UTC>/stop      # or SIGTERM: ends it after the chunk in hand

Each start makes RUN_DIR/cont_<UTC>/ with
  meta.json        units, chunk_s, wall0, mono0, helper0 (and at the end: end, chunks, helper1)
  chunk_NNNNN.npz.bz2  one per CHUNK_S: a plain .npz, bzip2'd by a second thread (written
                   as .part, then renamed).  `bunzip2` gives an ordinary numpy .npz.
  alive            written by the poll loop at every chunk's end: gpsdo_week.sh restarts the
                   recorder if it goes stale
  heartbeat        the writer's latest status line (it can lag the poll loop by a minute)
  log.txt          one line per chunk
  pid              this process, for gpsdo_week.sh

Exit codes: 0 stopped, 3 the helper is dead (no unit moved for a whole chunk and the
helper estimator reads no clock: bringup needed; no beats with a live helper, e.g. every
source off, is logged as NO BEATS and recording goes on), 4 the PL does not hold dmtd_top.bit (after a reboot boot.py loads base.bit, and
touching our registers then could hang the bus).

Why not cont_record.py: it reads through pynq's mmio.read (18 us a read), so a 13-unit
poll took ~1 ms, longer than a beat period (0.81 ms), and transitions were lost.  Direct
32-bit indexing of mmio.array is the same single load at 6 us: 293 us a 13-unit poll, and
every transition kept (mmio_speed.py, 2026-12-10).  And its chunks were 22 MB/min for 13
units; these are ~1/40 of that: 0.5 GB/day for all 13 (a week fits on the SD card).

Chunk format, enc = 'delta2' (chunkio.load() gives back cont_record's format: unit<n> as
int64 rows of host ns, count, timestamp).  Per unit: u<n>_first, the first row (host ns,
count, timestamp); u<n>_dc, count steps; u<n>_dt, timestamp steps in helper cycles; each
in the smallest integer type that holds it.  There is no per-row host time: the host clock
only maps the core's counter to the wall clock, and `live` (below) does that once a second
(chunkio interpolates it back, to ~10 us).  What is left is small integers, which bzip2
packs ~13:1 (encodings compared on a 13-unit chunk, 2026-12-10).

Lossless, checked: after writing a chunk the writer reads the file back from the disk,
decodes it with chunkio.load() and compares it with what it recorded: every count and
timestamp, the first row's host time, the pps rows, live, stalls, loops must be identical.
The result is in the chunk's log line ("verified" / "VERIFY FAILED").  On a failure the
writer also saves the recorded rows as they are (rawchunk_NNNNN.npz.bz2: unit<n> as int64
rows of host ns, count, timestamp, plus the rest; a plain np.savez, bzip2'd), so a bug in
the encoding cannot lose data.  The same raw file is kept as a witness for the first two
chunk of every start and then every WITNESS_EVERY chunks (6 h), so the encoding can be
re-checked independently afterwards, and the per-row host times compared with chunkio's.

What the encoding drops, by design: the host (poll) time of each row other than the first
of each unit.  It is when the PYNQ noticed the edge, not when it happened (that is the
core's timestamp, kept exactly); chunkio interpolates it from live.  What it might have
told, when polling stalled, is kept in `stalls`: (host ns, gap ns) of every gap of 2 ms or
more between polls.

THE EVENT FIFO (gateware 1.2, chosen automatically when the bitstream has it).  Polling the
per-channel registers loses a beat's timestamp whenever the poll loop is away for longer
than a beat period (a scheduler tick, a kernel thread: ~2 % of the time on the PYNQ).  From
v1.2 the core also writes every rising edge on every slot into a 32768-event FIFO (block
RAM, ~1.7 s of events), and this drains it in bulk: FIFO_COUNT, then that many (LO, HI)
pairs gathered in one numpy indexing call (each a single 32-bit load, in order; a 0xFFFFFFFF
HI word means the read ran past the end and is cut off there: it popped nothing).  Each
event is (counter[31:0], {seq[5:0], pps[11:0], heartbeat, beat[12:0]}); the 32-bit
timestamps are unwrapped through the heartbeats (one per 2^20 helper cycles), and the 6-bit
sequence number is checked across every event of the run: a gap is a lost event, and so is
any rise of FIFO_DROPS.  The events become the same per-unit rows as polling gave -- but with
EVERY rising edge, chatter included -- and go through the same encoding, writing and
verification.  Extra keys in FIFO chunks: f_pps<n> (every pps edge's helper timestamp),
fifo_stats (events, heartbeats, sequence gaps, events lost by the sequence, FIFO_DROPS,
FIFO_MAX, the largest block read).  `stalls` are then gaps in draining, which lose nothing
unless one approaches the FIFO's 1.7 s.

pps: every 4th poll, each of the twelve pps slots' edge counts in both domains; on a change,
a row (host ns, core count, core timestamp, PS count, PS timestamp) in p<n> (n = 1..12, the
beat channel's number).  The core timestamp is on the beats' own counter.
live: about once a second, (host ns, helper counter, PS counter) latched together: the helper
against the PS clock, for the whole run.
"""
import array
import bz2
import io
import json
import os
import queue
import shutil
import signal
import sys
import threading
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
LOW_DISK = 1.0e9                       # bytes: below this a chunk is dropped, not written
WITNESS_EVERY = 360                    # chunks: a raw witness copy this often (6 h), and chunk 0
                                       # (a FIFO-mode witness is ~12 MB: every edge, with host times)
STALL_NS = 2_000_000                   # a gap between polls this long goes into `stalls`
AB_FLAG = os.path.join(HERE, 'drain_ab')   # the FIFO is drained busily (no sleep: constant AXI
                                       # reads, as v1.1's polling was).  If this file exists, odd
                                       # chunks drain in bursts instead (2 ms sleeps), for an A/B
                                       # test.  The 2026-12-10 A/B (analysis/.../drain_ab.py, 20
                                       # chunks): bursts raised the 10 ms ADEV of pairs with
                                       # channel 13 by ~1.3 % (8-13 higher 9 times of 9), and
                                       # nothing else; so busy it is.  Logged as busy=0/1.
FIFO_GAP_NS = 100_000_000              # FIFO mode: only drain gaps this long are worth noting
                                       # (the loop sleeps 2 ms when little is waiting, and the
                                       # FIFO holds ~1.7 s)


def small(a):
    """a in the smallest signed integer type that holds it."""
    if len(a) == 0:
        return a.astype(np.int8)
    lo, hi = int(a.min()), int(a.max())
    for t in (np.int8, np.int16, np.int32):
        if np.iinfo(t).min <= lo and hi <= np.iinfo(t).max:
            return a.astype(t)
    return a


def encode(raw, units):
    """raw: per unit an int64 array of rows (host ns, count, timestamp)."""
    z = {'enc': np.array('delta2')}
    for i, u in enumerate(units):
        r = np.asarray(raw[i], dtype=np.int64).reshape(-1, 3)
        h, c, t = r[:, 0], r[:, 1], r[:, 2]
        if len(h) == 0:
            z['u%d_first' % u] = np.zeros(0, dtype=np.int64)
            continue
        z['u%d_first' % u] = np.array([h[0], c[0], t[0]], dtype=np.int64)
        z['u%d_dc' % u] = small(np.diff(c))
        z['u%d_dt' % u] = small(np.diff(t))
    return z


def save(fn, z):
    """z as a plain .npz, bzip2'd, written as .part and renamed.  Returns bytes written."""
    b = io.BytesIO()
    np.savez(b, **z)
    data = bz2.compress(b.getvalue(), 9)
    with open(fn + '.part', 'wb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.rename(fn + '.part', fn)
    return len(data)


def verify(fn, raw, extras, units):
    """Read fn back from the disk and compare it with what was recorded.  Returns (ok, text)."""
    import chunkio
    d = chunkio.load(fn)
    bad = []
    herr = []
    for i, u in enumerate(units):
        r, q = raw[i], d.get('unit%d' % u)
        if q is None or q.shape != r.shape:
            bad.append('unit%d shape %s != %s' % (u, None if q is None else q.shape, r.shape))
            continue
        if len(r) == 0:
            continue
        if not np.array_equal(q[:, 1:], r[:, 1:]):
            bad.append('unit%d count/ts' % u)
        if q[0, 0] != r[0, 0]:
            bad.append('unit%d first host' % u)
        herr.append(np.abs(q[:, 0] - r[:, 0]))
    for k, v in extras.items():
        if k not in d or not np.array_equal(np.asarray(d[k]), np.asarray(v)):
            bad.append(k)
    h = np.concatenate(herr) if herr else np.zeros(1)
    txt = ('verified' if not bad else 'VERIFY FAILED: ' + ', '.join(bad)) + \
        ' (host from live: median %.0f us, max %.1f ms)' % (np.median(h) / 1e3, h.max() / 1e6)
    return not bad, txt


def own_core(cpu, nice):
    """Pin the calling THREAD to one CPU and set its nice value (both are per-thread on Linux).
    The poll loop gets CPU 1 at nice -20; its writer, the services and everything they start
    stay on CPU 0.  Sharing both cores with bzip2, temps.py and the serial logger stalled the
    poll loop for 1.5-5.5 s a minute (2026-12-10 04:38-04:40Z, the `stalls` record)."""
    try:
        if len(os.sched_getaffinity(0)) and os.cpu_count() and os.cpu_count() > cpu:
            os.sched_setaffinity(0, {cpu})
        os.setpriority(os.PRIO_PROCESS, threading.get_native_id(), nice)
    except (OSError, AttributeError) as e:
        print('own_core(%d, %d): %s' % (cpu, nice, e), flush=True)


def write_chunk(out, units, n, raw, extras, line):
    """Encode, compress, write and verify one chunk: run in a child forked for it.

    One child per chunk, forked by the poll loop at the chunk's end: it inherits the chunk's
    arrays copy-on-write, so nothing is copied or pickled across.  A writer thread shared
    the poll loop's GIL (stalls of ~5 ms); a writer process fed through a Queue pickled
    22 MB a minute under the GIL (stalls of 0.1-1.8 s at every chunk's start)."""
    own_core(0, 0)                   # nice 0: it must keep up; temps and lb_read are nice 10
    signal.signal(signal.SIGTERM, signal.SIG_IGN)      # the poll loop decides when to stop
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    log = open(os.path.join(out, 'log.txt'), 'a')
    fn = os.path.join(out, 'chunk_%05d.npz.bz2' % n)
    if shutil.disk_usage(out).free < LOW_DISK:
        line += '; DISK LOW: chunk dropped'
    else:
        t = time.monotonic()
        try:
            z = encode(raw, units)
            z.update(extras)
            size = save(fn, z)
            ok, txt = verify(fn, raw, extras, units)
        except Exception as e:                 # never lose a chunk to a bug in the above
            ok, txt, size = False, 'VERIFY FAILED: %r' % (e,), 0
        line += '; %.0f kB, %s (%.1f s)' % (size / 1e3, txt, time.monotonic() - t)
        if not ok or n % WITNESS_EVERY == 0:
            rz = {'unit%d' % u: raw[i] for i, u in enumerate(units)}
            rz.update(extras)
            tag = 'rawchunk' if not ok else 'witness'
            save(os.path.join(out, '%s_%05d.npz.bz2' % (tag, n)), rz)
            line += '; %s saved' % tag
    with open(os.path.join(out, 'heartbeat'), 'w') as f:
        f.write(line + '\n')
    log.write(line + '\n')
    log.flush()


MAX_WRITERS = 4                        # chunks being written at once; beyond this the poll loop waits


def reap(children, block=False):
    """Collect finished writer children; with block, wait until fewer than MAX_WRITERS."""
    while children:
        try:
            pid, _ = os.waitpid(-1, 0 if (block and len(children) >= MAX_WRITERS) else os.WNOHANG)
        except ChildProcessError:
            children.clear()
            return
        if pid == 0:
            if block and len(children) >= MAX_WRITERS:
                continue
            return
        children.discard(pid)


class FifoStream:
    """The FIFO's events, unwrapped and checked block by block AS THEY ARE DRAINED, so that a
    chunk's end costs only a concatenation (collect) and a fork.  Done all at once at the
    chunk's end it took ~2.5 s on the A9 -- longer than the FIFO's 1.7 s -- and the FIFO
    overflowed (2026-12-10 06:58Z, ~12 k events a chunk).

    take(w): w is LO,HI,LO,HI... uint32 as drained.  The 32-bit timestamps are unwrapped
    against the previous event (successive events are < 2^20 cycles apart: the heartbeat),
    the first one against `anchor` (the 64-bit LIVE counter read before it).  The 6-bit
    sequence must step by 1 from event to event, across blocks and chunks: `gaps` counts the
    places it did not, `lost` the events those gaps skipped.  `bits` counts set bits per
    position (beat n -> n, heartbeat 13, pps n -> 14+n)."""
    M32 = 1 << 32

    def __init__(self, anchor):
        self.anchor = anchor
        self.prev64 = self.prev_lo = self.prev_seq = None
        self.reset()

    def reset(self):
        self.ts, self.hi = [], []
        self.bits = np.zeros(32, dtype=np.int64)
        self.gaps = self.lost = self.nev = self.maxblk = 0

    def take(self, w):
        lo = w[0::2].astype(np.int64)
        hi = np.ascontiguousarray(w[1::2], dtype=np.uint32)
        k = len(lo)
        if k == 0:
            return
        d = np.empty(k, dtype=np.int64)
        if self.prev64 is None:
            a = self.anchor
            base = a + (((int(lo[0]) - (a & 0xFFFFFFFF) + (1 << 31)) % self.M32) - (1 << 31))
            d[0] = 0
        else:
            base = self.prev64
            d[0] = (int(lo[0]) - self.prev_lo) % self.M32
        d[1:] = (lo[1:] - lo[:-1]) % self.M32
        ts = base + np.cumsum(d)
        seq = (hi >> 26).astype(np.int64)
        sd = np.diff(seq if self.prev_seq is None else np.concatenate(([self.prev_seq], seq))) % 64
        self.gaps += int(np.count_nonzero(sd != 1))
        self.lost += int(np.sum((sd - 1) % 64))
        self.prev64, self.prev_lo, self.prev_seq = int(ts[-1]), int(lo[-1]), int(seq[-1])
        self.bits += np.unpackbits(hi.view(np.uint8).reshape(-1, 4), axis=1,
                                   bitorder='little').sum(axis=0, dtype=np.int64)
        self.ts.append(ts)
        self.hi.append(hi)
        self.nev += k
        self.maxblk = max(self.maxblk, k)

    def collect(self):
        """(events, ts int64, hi uint32) of everything taken since reset()."""
        if not self.nev:
            return 0, np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.uint32)
        return self.nev, np.concatenate(self.ts), np.concatenate(self.hi)


def fifo_loop(core, A, units, chunk, out, log, children, stop_file, stopping, pk,
              wall0, mono0, helper0):
    """Record from the v1.2 event FIFO.  Returns (chunks written, exit code)."""
    from driver.dmtd_constants import (REG_FIFO_COUNT, REG_FIFO_LO, REG_FIFO_HI,
                                       REG_FIFO_DROPS, REG_FIFO_MAX, REG_LIVE_LO, REG_LIVE_HI)
    KCNT, KLO, KHI = REG_FIFO_COUNT >> 2, REG_FIFO_LO >> 2, REG_FIFO_HI >> 2
    KDROP, KMAX = REG_FIFO_DROPS >> 2, REG_FIFO_MAX >> 2
    KLL, KLH = REG_LIVE_LO >> 2, REG_LIVE_HI >> 2
    NMAX = 8192
    IDX = np.empty(2 * NMAX, dtype=np.intp)
    IDX[0::2] = KLO
    IDX[1::2] = KHI
    EMPTY, BUSY, M32 = 1 << 30, 1 << 31, 1 << 32

    def drain_once():
        """The events waiting, as LO,HI,LO,HI... uint32; None while the FIFO is in reset."""
        c = int(A[KCNT])
        if c & BUSY:
            return None
        k = c & 0xFFFF
        if k == 0:
            if c & EMPTY:
                return np.zeros(0, dtype=np.uint32)
            k = 1                              # the count lags: the head is there
        w = A[IDX[:2 * min(k, NMAX)]]
        bad = np.flatnonzero(w[1::2] == 0xFFFFFFFF)
        if len(bad):                           # read past the end: those popped nothing
            w = w[:2 * int(bad[0])]
        return w

    def live64():
        for _ in range(20):
            lo0, hi, lo1 = int(A[KLL]), int(A[KLH]), int(A[KLL])
            if lo0 == lo1:
                return (hi << 32) | lo0
        return None

    # The FIFO has filled since the bitstream was loaded (and then dropped): throw the
    # backlog away, so every event kept is newer than the LIVE read that anchors them.
    t_wait = time.monotonic()
    discarded = 0
    while True:
        w = drain_once()
        if w is None:
            if time.monotonic() - t_wait > 30:
                log.write('FIFO still in reset after 30 s: the helper is not running?\n')
                log.flush()
                return 0, 3
            time.sleep(0.01)
            continue
        if len(w) == 0:
            break
        discarded += len(w) // 2
    drops0 = int(A[KDROP])
    anchor = None
    while anchor is None:                      # LO, HI, LO agreeing: not torn by a refresh
        anchor = live64()
    log.write('%s FIFO mode: %d stale events discarded, FIFO_DROPS %d at the start, LIVE %d\n'
              % (time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), discarded, drops0, anchor))
    log.flush()

    a_ns = 1e9 / helper0
    stream = FifoStream(anchor)
    drops_prev = drops0
    cnt = np.zeros(len(units), dtype=np.int64)
    pprev = {p: (int(A[kcore + 2]), int(A[kps + 2])) for p, kcore, kps in pk}
    off_last = None
    n = code = 0
    t_prev_end = time.monotonic_ns()

    while True:
        stream.reset()
        busy = not os.path.exists(AB_FLAG) or n % 2 == 0
        prow = {p: [] for p, _, _ in pk}
        live = []
        t0 = time.monotonic_ns()
        t_end = t0 + int(chunk * 1e9)
        t_live = t0
        loops = 0
        stalls = []
        last = t_prev_end
        while True:
            now = time.monotonic_ns()
            if now > t_end:
                break
            if now - last >= FIFO_GAP_NS:
                stalls.append((last, now - last))
            last = now
            loops += 1
            t_prev_end = now
            w = drain_once()
            if w is not None and len(w):
                stream.take(w)
            for p, kcore, kps in pk:                   # the pps, PS domain: as polling did
                cc, pc = int(A[kcore + 2]), int(A[kps + 2])
                if (cc, pc) == pprev[p]:
                    continue
                lo, hi = int(A[kcore]), int(A[kcore + 1])
                ok = int(A[kcore + 2]) == cc
                plo, phi = int(A[kps]), int(A[kps + 1])
                ok &= int(A[kps + 2]) == pc
                if not ok:
                    continue
                pprev[p] = (cc, pc)
                prow[p].append((now, cc, (hi << 32) | lo, pc, (phi << 32) | plo))
            if now - t_live >= 1_000_000_000:
                t_live = now
                try:
                    hc, pc = core.counter_pair()
                    live.append((now, hc, pc))
                except Exception:
                    pass
            if not busy and (w is None or len(w) < 1024):   # little waiting: let it fill
                time.sleep(0.002)
        # ---- the chunk's end: cheap, everything per event was done block by block ----
        nev = stream.nev
        ts_list, hi_list = stream.ts, stream.hi       # concatenated in the child, not here:
        bits = stream.bits                            # the drain must be back within 1.7 s
        seq_gaps, seq_lost, maxblk = stream.gaps, stream.lost, stream.maxblk
        drops = int(A[KDROP])
        fmax = int(A[KMAX])
        nhb = int(bits[13])
        L = np.array(live, dtype=np.int64).reshape(-1, 3)
        if len(L):
            off_last = float(np.median(L[:, 0].astype(np.float64) - L[:, 1].astype(np.float64) * a_ns))
        cnt0 = cnt.copy()
        upd = [int(bits[u - 1]) for u in units]
        cnt += np.array(upd, dtype=np.int64)
        reap(children)
        if len(children) >= MAX_WRITERS:
            log.write('%s %d writers busy: the drain waits\n' % (time.strftime('%FT%TZ', time.gmtime()), len(children)))
            log.flush()
            reap(children, block=True)
        extras = {'p%d' % p: np.array(rows, dtype=np.int64).reshape(-1, 5) for p, rows in prow.items()}
        extras['live'] = L
        extras['stalls'] = np.array(stalls, dtype=np.int64).reshape(-1, 2)
        extras['wall0'] = np.array([wall0])
        extras['mono0'] = np.array([mono0], dtype=np.int64)
        extras['helper_hz'] = np.array([helper0])
        extras['loops'] = np.array([loops])
        extras['t_chunk'] = np.array([time.time()])
        extras['fifo_stats'] = np.array([nev, nhb, seq_gaps, seq_lost, drops, fmax, maxblk],
                                        dtype=np.int64)
        extras['drain_busy'] = np.array([int(busy)])
        loss = seq_gaps or drops != drops_prev
        line = ('%s chunk %d: FIFO %d events (%d heartbeats), largest read %d, FIFO_MAX %d, '
                'drops %d, sequence gaps %d%s; edges %s; pps rows %d; drain gaps %d (%.0f ms); busy=%d'
                % (time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), n, nev, nhb, maxblk, fmax,
                   drops - drops_prev, seq_gaps, ' -- EVENTS LOST (%d by sequence)' % seq_lost if loss else '',
                   upd, sum(len(r) for r in prow.values()), len(stalls), sum(g for _, g in stalls) / 1e6,
                   int(busy)))
        drops_prev = drops
        dead = False
        if nev == 0:                                   # no heartbeat either: no helper clock
            dead = True
            line += '; HELPER DEAD (not even a heartbeat)'
        elif max(upd) == 0:
            line += '; NO BEATS (heartbeats only: every source off?)'
        with open(os.path.join(out, 'alive'), 'w') as f:
            f.write('%s chunk %d\n' % (time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), n))
        pid = os.fork()
        if pid == 0:                                   # the child: rows, write, verify, go
            try:
                ts = np.concatenate(ts_list) if nev else np.zeros(0, dtype=np.int64)
                hi = np.concatenate(hi_list) if nev else np.zeros(0, dtype=np.uint32)
                raw = []
                for i, u in enumerate(units):
                    sel = ((hi >> (u - 1)) & 1).astype(bool) if nev else np.zeros(0, dtype=bool)
                    t_u = ts[sel]
                    if len(t_u) == 0:
                        raw.append(np.zeros((0, 3), dtype=np.int64))
                        continue
                    h_u = np.round(off_last + t_u.astype(np.float64) * a_ns).astype(np.int64) \
                        if off_last is not None else np.zeros(len(t_u), dtype=np.int64)
                    c_u = cnt0[i] + np.arange(1, len(t_u) + 1, dtype=np.int64)
                    raw.append(np.stack([h_u, c_u, t_u], axis=1))
                for j in range(12):
                    sel = ((hi >> (14 + j)) & 1).astype(bool) if nev else np.zeros(0, dtype=bool)
                    extras['f_pps%d' % (j + 1)] = ts[sel]
                write_chunk(out, units, n, raw, extras, line)
            finally:
                os._exit(0)
        children.add(pid)
        del ts_list, hi_list, extras
        n += 1
        if dead:
            code = 3
            break
        if stopping or os.path.exists(stop_file):
            break
    return n, code


def main(run, chunk, units):
    from pynq import Overlay, PL
    if not str(PL.bitfile_name).endswith('dmtd_top.bit'):
        print('PL holds %s, not dmtd_top.bit: run bringup.py first' % PL.bitfile_name, flush=True)
        return 4
    import driver                                          # noqa: F401
    from driver import attach
    from driver.dmtd_constants import (REG_CHAN0, REG_PSCHAN0, CHAN_STRIDE, OFF_COUNT, OFF_TS_LO,
                                       OFF_TS_HI, PPS_SLOT)
    core = attach(Overlay(os.path.join(HERE, 'dmtd_top.bit'), download=False))
    A = core.mmio.array                                    # uint32 words: one load per index

    def word(off):
        return off >> 2
    kc = [word(REG_CHAN0 + (u - 1) * CHAN_STRIDE + OFF_COUNT) for u in units]
    klo = [word(REG_CHAN0 + (u - 1) * CHAN_STRIDE + OFF_TS_LO) for u in units]
    khi = [word(REG_CHAN0 + (u - 1) * CHAN_STRIDE + OFF_TS_HI) for u in units]
    pp = [(n + 1, PPS_SLOT[n]) for n in range(len(PPS_SLOT)) if PPS_SLOT[n] is not None]
    pk = [(n, word(REG_CHAN0 + s * CHAN_STRIDE), word(REG_PSCHAN0 + s * CHAN_STRIDE)) for n, s in pp]

    out = os.path.join(run, 'cont_' + time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()))
    os.makedirs(out)
    if os.environ.get('SUDO_UID'):         # pynq-run is root: let xilinx (bell's rsync) remove
        uid, gid = int(os.environ['SUDO_UID']), int(os.environ['SUDO_GID'])
        os.chown(out, uid, gid)
    open(os.path.join(out, 'pid'), 'w').write('%d\n' % os.getpid())
    stop_file = os.path.join(out, 'stop')
    stopping = []
    signal.signal(signal.SIGTERM, lambda *a: stopping.append(1))
    signal.signal(signal.SIGINT, lambda *a: stopping.append(1))

    own_core(1, -20)                       # before the writer starts: it sets its own
    helper0 = core.settle_helper()
    wall0, mono0 = time.time(), time.monotonic_ns()
    ver = int(A[word(0x004)])
    gw = ((ver >> 24) & 0xFF, (ver >> 16) & 0xFF)
    mode = 'fifo' if gw >= (1, 2) else 'poll'
    meta = dict(units=units, chunk_s=chunk, wall0=wall0, mono0=mono0, helper0=helper0,
                enc='delta2', pps_slots=dict(pp), recorder='week_record.py',
                gateware='%d.%d' % gw, mode=mode)
    json.dump(meta, open(os.path.join(out, 'meta.json'), 'w'), indent=1)
    log = open(os.path.join(out, 'log.txt'), 'a')
    print('recording from %.3f into %s, helper %.3f Hz, gateware %d.%d: %s mode'
          % (wall0, out, helper0, gw[0], gw[1], mode), flush=True)
    children = set()                       # writer children, one per chunk being written
    if mode == 'fifo':
        n, code = fifo_loop(core, A, units, chunk, out, log, children, stop_file, stopping, pk,
                            wall0, mono0, helper0)
        return finish(core, out, meta, children, n, code)

    prev = [None] * len(units)
    pprev = {n: (int(A[kcore + 2]), int(A[kps + 2])) for n, kcore, kps in pk}
    n = 0
    code = 0
    while True:
        cols = [(array.array('q'), array.array('q'), array.array('q')) for _ in units]
        prow = {p: [] for p, _, _ in pk}
        live = []
        t0 = time.monotonic_ns()
        t_end = t0 + int(chunk * 1e9)
        t_live = t0
        loops = 0
        stalls = []
        last = t0 if n == 0 else t_prev_end       # the gap between chunks counts as a stall
        while True:
            now = time.monotonic_ns()
            if now > t_end:
                break
            if now - last >= STALL_NS:
                stalls.append((last, now - last))
            last = now
            loops += 1
            t_prev_end = now
            for i in range(len(kc)):
                k = kc[i]
                c0 = int(A[k])
                if c0 == prev[i]:
                    continue
                lo = int(A[klo[i]])
                hi = int(A[khi[i]])
                if int(A[k]) != c0:
                    continue                       # changed under the read: next poll
                prev[i] = c0
                c = cols[i]
                c[0].append(now)
                c[1].append(c0)
                c[2].append((hi << 32) | lo)
            if loops & 3 == 0:
                for p, kcore, kps in pk:
                    cc, pc = int(A[kcore + 2]), int(A[kps + 2])
                    if (cc, pc) == pprev[p]:
                        continue
                    ok = True
                    lo, hi = int(A[kcore]), int(A[kcore + 1])
                    ok &= int(A[kcore + 2]) == cc
                    plo, phi = int(A[kps]), int(A[kps + 1])
                    ok &= int(A[kps + 2]) == pc
                    if not ok:
                        continue                   # an edge under the read: next time
                    pprev[p] = (cc, pc)
                    prow[p].append((now, cc, (hi << 32) | lo, pc, (phi << 32) | plo))
            if now - t_live >= 1_000_000_000:
                t_live = now
                try:
                    hc, pc = core.counter_pair()
                    live.append((now, hc, pc))
                except Exception:
                    pass
        reap(children)
        if len(children) >= MAX_WRITERS:
            log.write('%s %d writers busy: the poll loop waits\n' % (time.strftime('%FT%TZ', time.gmtime()), len(children)))
            log.flush()
            reap(children, block=True)
        extras = {'p%d' % p: np.array(rows, dtype=np.int64).reshape(-1, 5) for p, rows in prow.items()}
        extras['live'] = np.array(live, dtype=np.int64).reshape(-1, 3)
        extras['stalls'] = np.array(stalls, dtype=np.int64).reshape(-1, 2)
        extras['wall0'] = np.array([wall0])
        extras['mono0'] = np.array([mono0], dtype=np.int64)
        extras['helper_hz'] = np.array([helper0])
        extras['loops'] = np.array([loops])
        extras['t_chunk'] = np.array([time.time()])
        upd = [len(c[0]) for c in cols]
        npps = sum(len(r) for r in prow.values())
        line = '%s chunk %d: %d polls (%.0f us); updates %s; pps rows %d; stalls %d (%.0f ms)' % (
            time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), n, loops,
            chunk * 1e6 / max(1, loops), upd, npps, len(stalls), sum(g for _, g in stalls) / 1e6)
        dead = False
        if max(upd) == 0:                  # no unit moved: sources off, or the helper dead?
            h = core.settle_helper()
            dead = h < 9e6
            line += ('; HELPER DEAD (no unit moved, helper %.0f Hz)' % h if dead else
                     '; NO BEATS (helper %.0f Hz: every source off?)' % h)
        with open(os.path.join(out, 'alive'), 'w') as f:
            f.write('%s chunk %d\n' % (time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), n))
        pid = os.fork()
        if pid == 0:                                   # the child: write this chunk, and go
            try:                                       # (the rows are stacked here, not in
                raw = [np.stack([np.frombuffer(a, dtype=np.int64) for a in c], axis=1)   # the
                       if len(c[0]) else np.zeros((0, 3), dtype=np.int64) for c in cols]  # poll loop)
                write_chunk(out, units, n, raw, extras, line)
            finally:
                os._exit(0)
        children.add(pid)
        del cols, extras
        n += 1
        if dead:
            code = 3
            break
        if stopping or os.path.exists(stop_file):
            break
    return finish(core, out, meta, children, n, code)


def finish(core, out, meta, children, n, code):
    deadline = time.time() + 600
    while children and time.time() < deadline:      # let the last chunks finish writing
        reap(children)
        time.sleep(0.5)
    try:
        helper1 = core.settle_helper()
    except Exception:
        helper1 = None
    meta.update(chunks=n, end=time.time(), helper1=helper1, exit=code)
    json.dump(meta, open(os.path.join(out, 'meta.json'), 'w'), indent=1)
    open(os.path.join(out, 'done'), 'w').write('%d chunks, exit %d\n' % (n, code))
    print('done: %d chunks, exit %d' % (n, code), flush=True)
    return code


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    run = sys.argv[1]
    chunk = float(sys.argv[2]) if len(sys.argv) > 2 else 60.0
    units = [int(u) for u in sys.argv[3:]] or list(range(1, 14))
    os.makedirs(run, exist_ok=True)
    sys.exit(main(run, chunk, units))
