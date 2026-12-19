#!/usr/bin/env python3
"""Every roof figure and summary again, from the data on bell (gpsdo_sync.sh's mirror).

Jason, 2026-12-12: a new version of all the roof plots, README.md kept up to date, committed and
pushed: twice a day at first, then (the same evening) once a day, done by about 06:20 PST, to keep
the figures' history in git small.  This script makes the figures and the text
files; the README's words and numbers are then brought up to date from them by hand.

    python3 update_roof.py            # ~10-15 min with roof.py's cache warm (~1 h cold)

What it runs:
- roof.py and plot_roof.py for each stretch below that has begun (at least an hour of data) and
  is not yet final: roof<tag>.json, roof_summary<tag>.txt, fig1-5<tag>, fig12-13<tag>.  A
  stretch that has ended is run once more after its end, then left alone.
- sky.py (fig6-9, sky_summary.txt), bg7_ubx.py (fig11, bg7_ubx.txt), offset_sweep.py
  (fig14, offset_sweep.json, offset_sweep.txt) and unit_events.py (unit_events.txt, the
  evidence for GPSDO_QUIRKS.md), all over the whole run.
- height_phase.py (fig19, height_phase.txt): phase against reported height, over its own fixed
  windows (stretch a, and the first 12 h of b), so it changes only when its code does.
- peacc_test.py (peacc_test.txt, peacc_test_c.txt, ...): PEACC's clock test (arXiv:2604.09859) on
  every pair, stretch b and each later stretch.
Not rerun: nmea_check.py (fig10) and fig0 (the lock-in), whose windows are closed.

STRETCHES never cross a settings change (SETTINGS_TESTS.md, "never mix data across a change").
When the schedule moves, or a new change is made, edit them here.
"""
import calendar
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import roof                                                  # noqa: E402  roof.load reads the roof JSONs
STRETCHES = [   # tag, start, end (UTC; None: to the last chunk), what holds in it
    ("", "2026-12-10T23:40Z", "2026-12-11T06:52Z", "the first night; the TM-4 in Dynamic mode"),
    ("_b", "2026-12-11T11:40Z", "2026-12-14T00:00Z", "untouched, after the TM-4's survey (Static)"),
    # c and d start 2 min after their switch: PLL -> FLL stepped the drone's phase +2.31 us in its
    # first ~40 s (SETTINGS_TESTS.md, 2026-12-14), a burp kept out of the FLL stretch
    ("_c", "2026-12-14T00:02Z", "2026-12-15T00:00Z", "the LBE-1421 drone (3) in FLL"),
    ("_d", "2026-12-15T01:02Z", "2026-12-16T01:00Z", "the LBE-1421 cart (5) in FLL"),
    # the cart's restore to PLL (01:00:05Z Dec 16) stepped it +4.24 us, settled by 01:00:50Z.  The ZYT-Samsung's
    # holdover (test 3, 02:00Z) was refused ("Undefined Header"; SETTINGS_TESTS.md), so e is every unit as it came
    ("_e", "2026-12-16T01:02Z", None, "all units as they came, after test 2: split it at the next change"),
]


def ts(s):
    return calendar.timegm(time.strptime(s, "%Y-%m-%dT%H:%MZ"))


def run(args, out=None, env=None):
    """python3 args in HERE, niced; stdout to the file out (os.devnull: dropped)."""
    t0 = time.time()
    print("+ %s%s" % (" ".join(args), " > " + out if out else ""), flush=True)
    with open(os.path.join(HERE, out), "w") if out else open(os.devnull, "w") as f:
        r = subprocess.run(["nice", "-n", "5", sys.executable] + args, cwd=HERE,
                           stdout=f if out else None, env=dict(os.environ, **(env or {})))
    print("  exit %d, %.0f s" % (r.returncode, time.time() - t0), flush=True)
    return r.returncode


def final(tag, end):
    """Has roof<tag>.json been made after the stretch ended, with that end?"""
    fn = os.path.join(HERE, "roof%s.json" % tag)
    if end is None or not os.path.exists(fn):
        return False
    R = roof.load(fn)
    made = calendar.timegm(time.strptime(R["made"], "%Y-%m-%dT%H:%M:%SZ"))
    return R.get("end") == ts(end) and made > ts(end) + 600


def main():
    now = time.time()
    fails = []
    for tag, start, end, what in STRETCHES:
        if ts(start) > now - 3600:
            print("stretch %s (%s): not begun, or under an hour" % (tag or "a", what))
            continue
        if final(tag, end):
            print("stretch %s (%s): final, left alone" % (tag or "a", what))
            continue
        end_arg = end if end is not None and ts(end) < now else "none"
        js = "roof%s.json" % tag
        if run(["roof.py", "-", "-", start, end_arg, js], out="roof_summary%s.txt" % tag):
            fails.append("roof.py" + tag)
            continue
        # committed once a day: GitHub warns at 50 MB and refuses 100 MB (roof.trim keeps stretch b
        # near 24 MB at 60 h; an open-ended stretch could still get there: stretch e was 42 MB at 84 h on
        # Dec 19, 30 MB once trim() stored the phase and chunk times as steps, and grows ~6 MB a day)
        mb = os.path.getsize(os.path.join(HERE, js)) / 1e6
        if mb > 45:
            fails.append("%s is %.0f MB: split the stretch or trim more (GitHub warns at 50 MB)" % (js, mb))
        if run(["plot_roof.py"], env=dict(ROOF_JSON=js)):
            fails.append("plot_roof.py" + tag)
    if run(["sky.py"], out="sky_summary.txt"):
        fails.append("sky.py")
    if run(["bg7_ubx.py"]):
        fails.append("bg7_ubx.py")
    if run(["offset_sweep.py", "2026-12-10T23:40Z"], out="offset_sweep.txt") or run(["offset_sweep.py", "plot"]):
        fails.append("offset_sweep.py")
    if run(["unit_events.py"], out=os.devnull):                 # it writes unit_events.txt itself
        fails.append("unit_events.py")
    if run(["height_phase.py"], out=os.devnull):                # it writes height_phase.txt itself
        fails.append("height_phase.py")
    if run(["peacc_test.py"], out=os.devnull):                  # it writes peacc_test.txt itself
        fails.append("peacc_test.py")
    for tag, start, end, what in STRETCHES[2:]:                 # c on: peacc_test_c.txt, ...
        if ts(start) > now - 3600:
            continue
        if run(["peacc_test.py", start, end if end is not None and ts(end) < now else "none", tag],
               out=os.devnull):
            fails.append("peacc_test.py" + tag)
    if run(["lbe_fll.py"], out=os.devnull):                     # it writes lbe_fll.txt itself
        fails.append("lbe_fll.py")
    # the top README's two roof figures (2026-12-14): the headline ADEV (each LBE-1421 from the
    # stretch of its better mode: BEST in headline.py) and the whole run's temperatures and sun
    if run(["headline.py"]):
        fails.append("headline.py")
    if run(["temps_fig.py"]):
        fails.append("temps_fig.py")
    print("done; failed: %s" % (", ".join(fails) or "none"))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
