#!/usr/bin/env python3
"""Every roof figure and summary again, from the data on bell (gpsdo_sync.sh's mirror).

Jason, 2026-12-12: a new version of all the roof plots, README.md kept up to date, committed and
pushed: twice a day at first, then (the same evening) once a day, done by about 06:20 PST, to keep
the figures' history in git small.  This script makes the figures and the text
files; the README's words and numbers are then brought up to date from them by hand.

    python3 update_roof.py [--all] [stretches] [run] [figures]        # default: all three parts, in that order

The run ended on Dec 20 2026, and every window is now closed (roof.RUN_END), so this is the final
version.  The parts run side by side within each step; all of it takes some minutes with roof.py's
cache warm.
- stretches: roof.py for each stretch below: roof<tag>.json, roof_summary<tag>.txt.  One made after its
  stretch ended is left alone, unless --all is given.
- run: the scripts over the whole run: sky.py (fig6-9, sky_summary.txt), bg7_ubx.py (fig11,
  bg7_ubx.txt), offset_sweep.py (fig14, offset_sweep.json, offset_sweep.txt), unit_events.py
  (unit_events.txt, the evidence for GPSDO_QUIRKS.md); height_phase.py (fig19, height_phase.txt) over its
  own fixed windows; peacc_test.py (peacc_test.txt, peacc_test_c.txt, ...), PEACC's clock test
  (arXiv:2604.09859), stretch b and each later one; holdover.py (fig21, holdover.txt), the antennas
  unplugged at the end.
- figures: plot_roof.py for each stretch (fig1-5<tag>, fig12-13<tag>, fig15-18<tag>), lbe_fll.py
  (lbe_fll.txt), the top README's headline.py and temps_fig.py, and the board's floor under stretch e
  (../floor_compare_revb/).
Not rerun: nmea_check.py (fig10) and fig0 (the lock-in), whose windows are closed.

STRETCHES never cross a settings change (SETTINGS_TESTS.md, "never mix data across a change").
When the schedule moves, or a new change is made, edit them here.
"""
import calendar
import concurrent.futures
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
    # it ends at roof.RUN_END, 20:00 PST Dec 20, as the takedown began
    ("_e", "2026-12-16T01:02Z", roof.RUN_END, "all units as they came, after test 2, to the takedown"),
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


def plots(tag):
    """The figures of one stretch, from its JSON."""
    return ["plot_roof.py" + tag] if run(["plot_roof.py"], env=dict(ROOF_JSON="roof%s.json" % tag)) else []


def stretch(tag, start, end, force):
    """roof.py on one stretch, unless its JSON is final already -> the failures."""
    if final(tag, end) and not force:
        print("stretch %s: final, left alone" % (tag or "a"))
        return []
    js = "roof%s.json" % tag
    if run(["roof.py", "-", "-", start, end or "none", js], out="roof_summary%s.txt" % tag):
        return ["roof.py" + tag]
    # GitHub warns at 50 MB and refuses 100 MB (roof.trim keeps stretch e, 123 h, near 40 MB)
    mb = os.path.getsize(os.path.join(HERE, js)) / 1e6
    return ["%s is %.0f MB: split the stretch or trim more (GitHub warns at 50 MB)" % (js, mb)] if mb > 45 else []


def together(jobs):
    """Run the jobs (functions returning lists of failures) side by side."""
    with concurrent.futures.ThreadPoolExecutor(len(jobs)) as ex:
        return [f for r in ex.map(lambda j: j(), jobs) for f in r]


def script(args, out=os.devnull, env=None, then=None):
    """A job: one script (it writes its own files unless out is given), then another."""
    def job():
        bad = run(args, out=out, env=env) or (then is not None and run(then, out=os.devnull))
        return [" ".join(args)] if bad else []
    return job


def main():
    force = "--all" in sys.argv
    what = {a for a in sys.argv[1:] if a != "--all"} or {"stretches", "run", "figures"}
    fails = []
    # five stretches side by side: 6 workers each on bell's 32 cores
    os.environ["ROOF_WORKERS"] = "6"
    if "stretches" in what:
        fails += together([lambda t=tag, a=start, b=end: stretch(t, a, b, force) for tag, start, end, _ in STRETCHES])
    if "run" in what:
        fails += together(
            [script(["sky.py"], out="sky_summary.txt"), script(["bg7_ubx.py"]),
             script(["offset_sweep.py", "2026-12-10T23:40Z", roof.RUN_END], out="offset_sweep.txt",
                    then=["offset_sweep.py", "plot"]),
             script(["unit_events.py"], env=dict(ADD="1")), script(["height_phase.py"]), script(["holdover.py"])]
            + [script(["peacc_test.py", start, end, tag]) for tag, start, end, _ in STRETCHES[1:]])
    if "figures" in what:
        fails += together([lambda t=tag: plots(t) for tag, _, _, _ in STRETCHES]
                          + [script(["lbe_fll.py"]), script(["headline.py"]), script(["temps_fig.py"]),
                             script(["../floor_compare_revb/floor_revb.py", os.path.join(HERE, "roof_e.json")])])
    print("done; failed: %s" % (", ".join(fails) or "none"))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
