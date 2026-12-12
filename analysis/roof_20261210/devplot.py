"""Pieces shared by the ADEV/TDEV plots (plot_roof.py, ../baseline_20261210/plot_baseline.py).

Each unit's curve has two parts that meet at 1 s:
  - left: 10 ms phase bins, each 60 s chunk analysed alone and the results averaged (~50 Hz);
  - right: the whole stretch as one record of 100 ms means (~5 Hz).
Both exist from 1 to 10 s.  The left part is drawn bold to 1 s and carried on faintly to 10 s,
where it meets the right part: where a unit's noise is white phase noise the faint line sits
above (ADEV goes as the square root of the bandwidth), elsewhere the two lie on each other.
"""
import matplotlib.transforms as mtransforms
import numpy as np
from matplotlib.lines import Line2D

FAINT_ALPHA = 0.45


def split(ts, vs, tl, vl, long_ok):
    """(bold left to 1 s, faint left 1-10 s, bold right from 1 s), each (t, v) arrays."""
    ts, vs, tl, vl = (np.asarray(a, float) for a in (ts, vs, tl, vl))
    a = ts <= 1.0
    f = (ts >= 1.0) & (ts <= 10.0)
    b = (tl >= 1.0) if long_ok else np.zeros(len(tl), bool)
    return (ts[a], vs[a]), (ts[f], vs[f]), (tl[b], vl[b])


def draw_faint(ax, t, v, color, lw=1.1):
    m = np.isfinite(v)
    if m.sum() >= 2:
        ax.plot(t[m], v[m], color=color, lw=lw, alpha=FAINT_ALPHA, zorder=2, solid_capstyle="round")


def mark_split(ax, x, lt, rt, ink, muted, fontsize=8.0, y=0.955, span=3.2):
    """A change of method at data x: a short bar on a dotted line, an arrow away from it on each
    side, and a few words under each.  Returns the text artists (for labels.place to avoid)."""
    tr = mtransforms.blended_transform_factory(ax.transData, ax.transAxes)
    ax.axvline(x, color=muted, lw=0.6, ls=":", zorder=1)
    ax.plot([x, x], [y - 0.03, y + 0.025], transform=tr, color=ink, lw=1.2, zorder=4)
    ap = dict(arrowstyle="-|>,head_length=0.5,head_width=0.22", color=ink, lw=1.1, shrinkA=0, shrinkB=0)
    ax.annotate("", xy=(x / span, y), xytext=(x, y), xycoords=tr, textcoords=tr, arrowprops=ap, zorder=4)
    ax.annotate("", xy=(x * span, y), xytext=(x, y), xycoords=tr, textcoords=tr, arrowprops=ap, zorder=4)
    t1 = ax.text(x * 0.88, y - 0.02, lt, transform=tr, ha="right", va="top", fontsize=fontsize, color=ink,
                 linespacing=1.15, zorder=4)
    t2 = ax.text(x * 1.14, y - 0.02, rt, transform=tr, ha="left", va="top", fontsize=fontsize, color=ink,
                 linespacing=1.15, zorder=4)
    return [t1, t2]


def mark_1s(ax, ink, muted, fontsize=8.0, y=0.955, small=False):
    """The change of method at 1 s in an ADEV/TDEV plot."""
    if small:
        return mark_split(ax, 1.0, "10 ms bins\n(~50 Hz)", "100 ms\n(~5 Hz)", ink, muted, fontsize, y, 2.2)
    return mark_split(ax, 1.0, "10 ms bins, each\nminute alone (~50 Hz)", "100 ms means, the\nwhole stretch (~5 Hz)",
                      ink, muted, fontsize, y, 3.2)


def style_key(ax, styles, loc, ink, extra=(), fontsize=7.6, title=None):
    """A small key for what the line styles and markers mean (not for the units: they are
    labelled on their traces).  styles: [(label, linestyle)]; extra: [(label, Line2D kwargs)]."""
    h = [Line2D([], [], color=ink, lw=1.5, ls=ls) for _, ls in styles]
    t = [lab for lab, _ in styles]
    for lab, kw in extra:
        h.append(Line2D([], [], **kw))
        t.append(lab)
    lg = ax.legend(h, t, loc=loc, fontsize=fontsize, title=title, title_fontsize=fontsize,
                   frameon=True, framealpha=0.92, edgecolor="#d9d9d4", handlelength=2.6, borderpad=0.5)
    lg.set_zorder(5)
    return lg


def faint_key(ink):
    return ("10 ms bins carried on to 10 s", dict(color=ink, lw=1.1, alpha=FAINT_ALPHA))
