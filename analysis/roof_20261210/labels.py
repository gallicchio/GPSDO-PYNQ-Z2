#!/usr/bin/env python3
"""Direct labels for many traces on one axes: a text box per trace, with a line to its trace.

Jason (2026-12-12): one plot with every unit, "the labels as text boxes that point to the traces
rather than a legend box ... where the traces are most separated ... such that the labels don't
overlap the traces or each other, and such that the labels are placed near their traces so
that their arrows cross as few lines as possible."

    place(ax, curves, texts, colors)     # after the axes' limits, scales and layout are final

How it chooses, in display pixels (so log axes are handled as drawn):
- anchors: points every ~12 px along each trace, inside the axes (or in a range of x given per
  trace);
- for each anchor, boxes at 7 distances and 24 directions;
- hard: inside the axes, not on another label, not on another label's line;
- cost: each trace the box covers (heavy), each trace the line crosses, the line's length, a
  line through another label's line, and a bonus for an anchor far from every other trace
  (where the traces are most separated);
- the most constrained label is placed first, then every label is re-placed against all the
  others until none moves (at most 6 rounds).
obstacles=[(x, y), ...]: markers (not labelled) the boxes and lines keep clear of.
avoid=[artist, ...]: drawn things (a note, a key) no box may cover; their edges count as traces.
fix={key: (x_anchor, dx_px, dy_px)} pins a label by hand: the anchor at that x on its trace, the
box's centre that far from it (dy up).
"""
import numpy as np

W_COVER, W_CROSS, W_LEN, W_SEP, W_ARROWS = 40.0, 6.0, 1.0 / 25, 6.0, 8.0
SEP_CAP = 70.0                         # px: an anchor this far from every other trace gets the whole bonus
DISTS = (14, 24, 36, 52, 72, 96, 128, 170)
ANGLES = np.radians(np.arange(0, 360, 15))


def _segs(xy):
    a, b = xy[:-1], xy[1:]
    ok = np.isfinite(a).all(1) & np.isfinite(b).all(1)
    return np.hstack([a[ok], b[ok]]) if ok.any() else np.zeros((0, 4))


def _rect_hits(S, R):
    """For rects R (C,4: x0,y0,x1,y1), how many segments S (M,4) touch each (Liang-Barsky)."""
    if len(S) == 0 or len(R) == 0:
        return np.zeros(len(R), int)
    x0, y0, x1, y1 = (S[:, i][None, :] for i in range(4))
    dx, dy = x1 - x0, y1 - y0
    rx0, ry0, rx1, ry1 = (R[:, i][:, None] for i in range(4))
    shape = (len(R), len(S))
    u0, u1 = np.zeros(shape), np.ones(shape)
    hit = np.ones(shape, bool)
    for p, q in ((-dx, x0 - rx0), (dx, rx1 - x0), (-dy, y0 - ry0), (dy, ry1 - y0)):
        p, q = np.broadcast_to(p, shape), np.broadcast_to(q, shape)
        hit &= ~((p == 0) & (q < 0))
        with np.errstate(divide="ignore", invalid="ignore"):
            r = q / p
        u0 = np.where(p < 0, np.maximum(u0, r), u0)
        u1 = np.where(p > 0, np.minimum(u1, r), u1)
    return (hit & (u0 <= u1)).sum(1)


def _crossings(A, S):
    """For segments A (C,4), how many of the segments S (M,4) each one properly crosses."""
    if len(S) == 0 or len(A) == 0:
        return np.zeros(len(A), int)
    p1x, p1y, p2x, p2y = (A[:, i][:, None] for i in range(4))
    q1x, q1y, q2x, q2y = (S[:, i][None, :] for i in range(4))
    o = lambda ax, ay, bx, by, cx, cy: (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
    d1, d2 = o(q1x, q1y, q2x, q2y, p1x, p1y), o(q1x, q1y, q2x, q2y, p2x, p2y)
    d3, d4 = o(p1x, p1y, p2x, p2y, q1x, q1y), o(p1x, p1y, p2x, p2y, q2x, q2y)
    return ((d1 * d2 < 0) & (d3 * d4 < 0)).sum(1)


def _dist(P, S):
    """Distance from each point P (N,2) to the nearest segment of S (M,4)."""
    if len(S) == 0:
        return np.full(len(P), 1e9)
    ax, ay, bx, by = (S[:, i][None, :] for i in range(4))
    px, py = P[:, 0][:, None], P[:, 1][:, None]
    vx, vy = bx - ax, by - ay
    t = np.clip(((px - ax) * vx + (py - ay) * vy) / np.maximum(vx * vx + vy * vy, 1e-9), 0, 1)
    return np.hypot(px - ax - t * vx, py - ay - t * vy).min(1)


def _anchors(xy, box, step=12.0):
    """Points every ~step px along a polyline (display coords), inside box."""
    out = []
    for s in _segs(xy):
        L = np.hypot(s[2] - s[0], s[3] - s[1])
        n = max(1, int(L // step))
        f = (np.arange(n) + 0.5) / n
        out.append(np.c_[s[0] + f * (s[2] - s[0]), s[1] + f * (s[3] - s[1])])
    if not out:
        return np.zeros((0, 2))
    P = np.vstack(out)
    x0, y0, x1, y1 = box
    return P[(P[:, 0] > x0 + 4) & (P[:, 0] < x1 - 4) & (P[:, 1] > y0 + 4) & (P[:, 1] < y1 - 4)]


def place(ax, curves, texts, colors, fontsize=7.8, ranges=None, fix=None, text_color="#0b0b0b",
          face="#fcfcfb", rounds=6, obstacles=None, avoid=None):
    """Draw a labelled box for each curve.  curves: key -> (x, y) in data coordinates (NaN breaks
    a trace); texts, colors: key -> str.  ranges: key -> (xmin, xmax) of the data x where its
    anchor may sit.  Returns key -> (anchor (x, y) data, box centre (x, y) data)."""
    fig = ax.figure
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    T = ax.transData
    abox = ax.get_window_extent(rend)
    box = (abox.x0, abox.y0, abox.x1, abox.y1)
    keys = list(curves)
    disp, segs = {}, {}
    for k in keys:
        x, y = (np.asarray(v, float) for v in curves[k])
        ok = np.isfinite(x) & np.isfinite(y) & (y > 0 if ax.get_yscale() == "log" else True) & \
            (x > 0 if ax.get_xscale() == "log" else True)
        xy = np.full((len(x), 2), np.nan)
        xy[ok] = T.transform(np.c_[x[ok], y[ok]])
        disp[k], segs[k] = xy, _segs(xy)
    obst = []                                             # unlabelled markers: small crosses to keep clear of
    for x, y in (obstacles or []):
        x, y = np.asarray(x, float), np.asarray(y, float)
        if len(x) == 0:
            continue
        P = T.transform(np.c_[x, y])
        for px, py in P[np.isfinite(P).all(1)]:
            obst += [[px - 4, py, px + 4, py], [px, py - 4, px, py + 4]]
    obst = np.array(obst).reshape(-1, 4)
    keep_out = []                                         # other artists (text, a key): no box on them
    for art in (avoid or []):
        e = art.get_window_extent(rend)
        keep_out.append((e.x0 - 3, e.y0 - 3, e.x1 + 3, e.y1 + 3))
        obst = np.vstack([obst, [[e.x0, e.y0, e.x1, e.y0], [e.x1, e.y0, e.x1, e.y1],
                                 [e.x1, e.y1, e.x0, e.y1], [e.x0, e.y1, e.x0, e.y0]]])
    allsegs = np.vstack([segs[k] for k in keys] + [obst]) if keys else obst
    size = {}
    for k in keys:                                        # each box's size, as it will be drawn
        t = ax.text(0, 0, texts[k], fontsize=fontsize, bbox=dict(boxstyle="round,pad=0.25", lw=1.0))
        fig.canvas.draw()
        bb = t.get_bbox_patch().get_window_extent(rend)
        size[k] = (bb.width + 4, bb.height + 4)          # 2 px clear all round
        t.remove()
    # candidates per key: (cost terms that do not depend on the other labels), rects, lines
    cand = {}
    for k in keys:
        lo, hi = (ranges or {}).get(k, (None, None))
        A = _anchors(disp[k], box)
        if lo is not None or hi is not None:
            ax_lo = T.transform((lo, 1))[0] if lo is not None else -np.inf
            ax_hi = T.transform((hi, 1))[0] if hi is not None else np.inf
            A = A[(A[:, 0] >= ax_lo) & (A[:, 0] <= ax_hi)]
        others = np.vstack([segs[j] for j in keys if j != k] + [obst])
        sep = _dist(A, others) if len(A) else np.zeros(0)
        w, h = size[k]
        rows = []
        for d in DISTS:
            c, s = np.cos(ANGLES), np.sin(ANGLES)
            r = np.minimum(w / 2 / np.maximum(np.abs(c), 1e-9), h / 2 / np.maximum(np.abs(s), 1e-9))
            for i, a in enumerate(A):
                cx, cy = a[0] + (d + r) * c, a[1] + (d + r) * s
                ex, ey = a[0] + d * c, a[1] + d * s
                R = np.c_[cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2]
                inside = (R[:, 0] > box[0]) & (R[:, 2] < box[2]) & (R[:, 1] > box[1]) & (R[:, 3] < box[3])
                for q in keep_out:
                    inside &= (R[:, 2] < q[0]) | (R[:, 0] > q[2]) | (R[:, 3] < q[1]) | (R[:, 1] > q[3])
                if not inside.any():
                    continue
                R = R[inside]
                L = np.c_[np.full(inside.sum(), a[0]), np.full(inside.sum(), a[1]), ex[inside], ey[inside]]
                # the line starts 2 px off its own trace, so its own trace does not count
                Ls = L.copy()
                f = 2.0 / max(d, 2.0)
                Ls[:, 0] += (Ls[:, 2] - Ls[:, 0]) * f
                Ls[:, 1] += (Ls[:, 3] - Ls[:, 1]) * f
                cover = _rect_hits(allsegs, R)
                cross = _crossings(Ls, others)
                base = W_COVER * cover + W_CROSS * cross + W_LEN * d - W_SEP * np.minimum(sep[i], SEP_CAP) / SEP_CAP
                rows.append((base, R, L))
        if rows:
            cand[k] = (np.concatenate([r[0] for r in rows]), np.vstack([r[1] for r in rows]),
                       np.vstack([r[2] for r in rows]))
        else:
            cand[k] = (np.zeros(0), np.zeros((0, 4)), np.zeros((0, 4)))
    chosen = {}
    for k, (xa, dx, dy) in (fix or {}).items():
        xs, ys = _interp_xy(ax, curves[k])
        yq = np.interp(np.log10(xa) if ax.get_xscale() == "log" else xa, xs, ys)
        a = T.transform((xa, 10 ** yq if ax.get_yscale() == "log" else yq))
        w, h = size[k]
        cx, cy = a[0] + dx, a[1] + dy
        R = np.array([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2])
        ex, ey = _edge_point(a, R)
        chosen[k] = (0.0, R, np.array([a[0], a[1], ex, ey]))

    def cost_with(k, others):
        base, R, L = cand[k]
        if len(base) == 0:
            return None
        c = base.copy()
        for j in others:
            _, Rj, Lj = chosen[j]
            ov = ~((R[:, 2] < Rj[0] - 2) | (R[:, 0] > Rj[2] + 2) | (R[:, 3] < Rj[1] - 2) | (R[:, 1] > Rj[3] + 2))
            c[ov] = np.inf
            c[_rect_hits(Lj[None, :], R) > 0] = np.inf                   # on j's line
            c += W_ARROWS * _crossings(L, Lj[None, :])                   # lines crossing
            c[_crossings(L, _rect_edges(Rj)) > 0] += W_COVER              # my line through j's box
        return c

    free = [k for k in keys if k not in chosen]
    # most constrained first: the fewest cheap candidates
    order = sorted(free, key=lambda k: (np.sum(cand[k][0] < 5) if len(cand[k][0]) else -1))
    for k in order:
        c = cost_with(k, [j for j in chosen])
        if c is None or not np.isfinite(c).any():
            continue
        i = int(np.argmin(c))
        chosen[k] = (c[i], cand[k][1][i], cand[k][2][i])
    for _ in range(rounds):
        moved = False
        for k in free:
            if k not in chosen:
                continue
            c = cost_with(k, [j for j in chosen if j != k])
            if c is None or not np.isfinite(c).any():
                continue
            i = int(np.argmin(c))
            if c[i] < chosen[k][0] - 1e-6 and not np.array_equal(cand[k][1][i], chosen[k][1]):
                chosen[k] = (c[i], cand[k][1][i], cand[k][2][i])
                moved = True
        if not moved:
            break
    inv = T.inverted()
    out = {}
    for k, (_, R, L) in chosen.items():
        a = inv.transform(L[:2])
        cxy = inv.transform(((R[0] + R[2]) / 2, (R[1] + R[3]) / 2))
        ax.annotate(texts[k], xy=a, xytext=cxy, textcoords="data", ha="center", va="center",
                    fontsize=fontsize, color=text_color, zorder=6,
                    bbox=dict(boxstyle="round,pad=0.25", fc=face, ec=colors[k], lw=1.0),
                    arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.18", color=colors[k],
                                    lw=0.9, shrinkA=0, shrinkB=0.5))
        out[k] = (tuple(a), tuple(cxy))
    return out


def _rect_edges(R):
    x0, y0, x1, y1 = R
    return np.array([[x0, y0, x1, y0], [x1, y0, x1, y1], [x1, y1, x0, y1], [x0, y1, x0, y0]])


def _edge_point(a, R):
    cx, cy = (R[0] + R[2]) / 2, (R[1] + R[3]) / 2
    w, h = R[2] - R[0], R[3] - R[1]
    vx, vy = a[0] - cx, a[1] - cy
    s = min(w / 2 / max(abs(vx), 1e-9), h / 2 / max(abs(vy), 1e-9))
    return cx + s * vx, cy + s * vy


def _interp_xy(ax, xy):
    x, y = (np.asarray(v, float) for v in xy)
    ok = np.isfinite(x) & np.isfinite(y) & (x > 0) & (y > 0)
    xs = np.log10(x[ok]) if ax.get_xscale() == "log" else x[ok]
    ys = np.log10(y[ok]) if ax.get_yscale() == "log" else y[ok]
    o = np.argsort(xs)
    return xs[o], ys[o]
