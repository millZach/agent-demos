"""Trace a vehicle's lines on its reference pictures: the agent chooses the edge, the script places the pixels.

usage: python tools/trace_lines.py candidates|build [--project DIR] [--view NAME] [--line NAME,NAME]
       python tools/trace_lines.py at --view NAME --line NAME u,v [u,v ...] [--project DIR]

1. Write data/trace_spec/<view>.json with a few rough anchor points along each line (TRACING.md has the format).
2. `candidates` draws evidence/trace-picks/<view>/<line>-<run>-<chunk>.jpg for each line: the photo, and the line
   unrolled into a straight strip, magnified across the line, with the edges found there numbered 1, 2, 3.
3. Look at every sheet and write "pick" into the spec.
4. `build` follows the picked edge to sub-pixel accuracy and writes data/traces.json, marking doubtful stretches.
`at` says where each numbered edge lies beside a point of the picture, and how far along its run that is.

Every line needs a definition of which edge it means (tools/trace_names.json, data/trace_names.json).
Exit 0; 1 from build while any line has no pick; 2 on bad input.
"""
import fnmatch
import os
import re
import sys

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import (ArgParser, BadInput, EXIT_GATE, EXIT_OK, font, load_json, open_image, run,  # noqa: E402
                     save_json)

USAGE = ('python tools/trace_lines.py candidates|build [--project DIR] [--view NAME] [--line NAME,NAME]\n'
         '       python tools/trace_lines.py at --view NAME --line NAME u,v [u,v ...] [--project DIR]')
TOOLS = os.path.dirname(os.path.abspath(__file__))
KINDS = ('gap', 'bright', 'edge', 'outline')
OSTEP = 0.5                     # px between samples across the line
SHOWN = 6                       # most candidates offered for one run
BAND = 28.0                     # px searched either side of the anchors, on a 4000 px picture
SMOOTH = 0.2                    # what a candidate path pays for each pixel squared it moves sideways in one sample
PULL = 0.35                     # what a sample pays for lying a whole band away from the anchors
RANK_PULL = 0.5                 # the same, when the candidates are put in order
RIVAL = 1.0                     # another edge of the same kind this strong beside the pick makes it doubtful
JOIN = 10.0                     # a switch is joined over this many px either side, on a 4000 px picture
STEP = 4.0                      # a sideways change this big within 12 px of line is a step to look at
COLOURS = [(255, 0, 220), (0, 230, 255), (255, 230, 0), (40, 255, 60), (255, 130, 0), (150, 150, 255)]


# ------------------------------------------------------------------ line definitions

def load_definitions(project):
    defs = {}
    for path in (os.path.join(TOOLS, 'trace_names.json'), os.path.join(project, 'data', 'trace_names.json')):
        if not os.path.isfile(path):
            continue
        for name, d in load_json(path, 'line definitions').items():
            if name.startswith('_'):
                continue
            if not isinstance(d, dict) or not d.get('means') or d.get('kind') not in KINDS:
                raise BadInput('%s: %r needs "means" and a "kind" of %s' % (path, name, ', '.join(KINDS)))
            defs[name] = d
    return defs


def plain_names(name):
    """The name as written, then without side and number, then also without a segment letter."""
    tokens = [t for t in name.split('_') if t not in ('l', 'r') and not t.isdigit()]
    out = [name, '_'.join(tokens)]
    if len(tokens) > 1 and re.fullmatch('[a-z]', tokens[-1]):
        out.append('_'.join(tokens[:-1]))
    return out


def definition(name, defs):
    for key in plain_names(name):
        if key in defs:
            return defs[key]
    for pattern, d in defs.items():
        if '*' in pattern and fnmatch.fnmatchcase(name, pattern):
            return d
    raise BadInput('line %r has no definition: add it to data/trace_names.json, saying which edge it means' % name)


# ------------------------------------------------------------------ curves

def catmull(p0, p1, p2, p3, n):
    def knot(t, a, b):
        return t + max(np.linalg.norm(b - a), 1e-6) ** 0.5

    t1 = knot(0.0, p0, p1)
    t2 = knot(t1, p1, p2)
    t3 = knot(t2, p2, p3)
    t = np.linspace(t1, t2, n + 1)[:, None]
    a1 = (t1 - t) / t1 * p0 + t / t1 * p1
    a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
    a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
    b1 = (t2 - t) / t2 * a1 + t / t2 * a2
    b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
    return (t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2


def spline(pts, closed=False):
    """A centripetal Catmull-Rom curve through the points, sampled about every pixel."""
    keep = [pts[0]] + [b for a, b in zip(pts[:-1], pts[1:]) if np.linalg.norm(b - a) > 0.3]
    p = np.array(keep, float)
    if closed and np.linalg.norm(p[0] - p[-1]) > 0.5:
        p = np.vstack([p, p[:1]])
    n = len(p)
    if n < 2:
        return p
    out = [p[:1]]
    for i in range(n - 1):
        m = max(1, int(np.ceil(np.linalg.norm(p[i + 1] - p[i]))))
        if n == 2:
            seg = p[i] + (p[i + 1] - p[i]) * (np.arange(m + 1) / m)[:, None]
        else:
            before = p[i - 1] if i > 0 else (p[-2] if closed else 2 * p[0] - p[1])
            after = p[i + 2] if i + 2 < n else (p[1] if closed else 2 * p[-1] - p[-2])
            seg = catmull(before, p[i], p[i + 1], after, m)
        out.append(seg[1:])
    return np.vstack(out)


def resample(poly, spacing, closed=False):
    """Points every `spacing` pixels along a polyline, with their arc lengths."""
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(poly, axis=0), axis=1))])
    length = s[-1]
    n = max(2, int(round(length / spacing)) + (0 if closed else 1))
    at = np.arange(n) * (length / n) if closed else np.linspace(0, length, n)
    return np.stack([np.interp(at, s, poly[:, k]) for k in range(2)], 1), at


def normals(p, closed=False):
    if closed:
        t = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    else:
        t = np.gradient(p, axis=0)
    if len(p) > 6:
        t = ndimage.gaussian_filter1d(t, 1.5, axis=0, mode='wrap' if closed else 'nearest')
    t = t / np.maximum(np.linalg.norm(t, axis=1)[:, None], 1e-9)
    return np.stack([-t[:, 1], t[:, 0]], 1)


def fit_ellipse(p):
    """Direct least squares ellipse fit. Returns (centre, semi-axes, angle)."""
    m = p.mean(0)
    s = max(p.std(0).max(), 1.0)
    x, y = ((p - m) / s).T
    d1 = np.stack([x * x, x * y, y * y], 1)
    d2 = np.stack([x, y, np.ones_like(x)], 1)
    s1, s2, s3 = d1.T @ d1, d1.T @ d2, d2.T @ d2
    t = -np.linalg.solve(s3, s2.T)
    mm = s1 + s2 @ t
    mm = np.array([mm[2] / 2, -mm[1], mm[0] / 2])
    _, v = np.linalg.eig(mm)
    v = np.real(v)
    a1 = v[:, np.where(4 * v[0] * v[2] - v[1] ** 2 > 0)[0][0]]
    a, b, c = a1
    d, e, f = t @ a1
    den = b * b - 4 * a * c
    x0, y0 = (2 * c * d - b * e) / den, (2 * a * e - b * d) / den
    num = 2 * (a * e * e + c * d * d - b * d * e + den * f)
    root = np.hypot(a - c, b)
    r1 = -np.sqrt(num * ((a + c) + root)) / den
    r2 = -np.sqrt(num * ((a + c) - root)) / den
    return np.array([x0, y0]) * s + m, np.array([r1, r2]) * s, 0.5 * np.arctan2(-b, c - a)


def ellipse_points(centre, axes, angle, t):
    ca, sa = np.cos(angle), np.sin(angle)
    x, y = axes[0] * np.cos(t), axes[1] * np.sin(t)
    return np.stack([centre[0] + x * ca - y * sa, centre[1] + x * sa + y * ca], 1)


def on_arc(points, centre, arc):
    """Which points lie on the screen arc [a0, a1] in degrees: 0 = right of the centre, 90 = below it."""
    th = np.degrees(np.arctan2(points[:, 1] - centre[1], points[:, 0] - centre[0]))
    return ((th - arc[0]) % 360) <= ((arc[1] - arc[0]) % 360 or 360)


def simplify(p, eps, max_len):
    keep = np.zeros(len(p), bool)
    keep[0] = keep[-1] = True
    stack = [(0, len(p) - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        ab = p[j] - p[i]
        length = np.linalg.norm(ab)
        q = p[i + 1:j] - p[i]
        dist = np.linalg.norm(q, axis=1) if length < 1e-9 else np.abs(q[:, 0] * ab[1] - q[:, 1] * ab[0]) / length
        k = int(np.argmax(dist))
        if dist[k] > eps or length > max_len:
            if dist[k] <= eps:
                k = (j - i - 1) // 2
            keep[i + 1 + k] = True
            stack += [(i, i + 1 + k), (i + 1 + k, j)]
    return p[keep]


# ------------------------------------------------------------------ the picture across a line

class Picture:
    """A view's file with the sizes of everything the search uses, all in proportion to the picture's size."""

    def __init__(self, project, entry):
        path = entry['file'] if os.path.isabs(entry['file']) else os.path.join(project, entry['file'])
        self.image = open_image(path, 'file of view %r' % entry['view']).convert('RGB')
        crop = entry.get('crop') or [0, 0, self.image.width, self.image.height]
        self.unit = float(np.clip(max(crop[2] - crop[0], crop[3] - crop[1]) / 4000.0, 0.35, 2.5))
        raw = np.asarray(self.image, np.float32)
        self.raw = raw
        self.soft = ndimage.gaussian_filter(raw, (0.7 * self.unit, 0.7 * self.unit, 0))
        u = self.unit
        self.band = max(10.0, BAND * u)          # how far either side of the anchors an edge is looked for
        self.step = max(1.0, 2.0 * u)            # spacing of samples along the line
        self.apart = max(2.0, 3.0 * u)           # two candidates are at least this far apart
        self.far = max(5.0, 12.0 * u)            # a followed edge this far from the anchors is doubtful
        self.rival = max(6.0, 12.0 * u)          # a like edge this close makes the choice doubtful

    @staticmethod
    def unit_of(project, entry):
        """The same size unit without loading the picture's pixels."""
        crop = entry.get('crop')
        if not crop:
            path = entry['file'] if os.path.isabs(entry['file']) else os.path.join(project, entry['file'])
            if not os.path.isfile(path):
                raise BadInput('file of view %r not found: %s' % (entry['view'], path))
            with Image.open(path) as im:
                crop = [0, 0, im.width, im.height]
        return float(np.clip(max(crop[2] - crop[0], crop[3] - crop[1]) / 4000.0, 0.35, 2.5))

    def strip(self, p, n, offsets, soft=True):
        """Colours at p + offset * n: array (len(p), len(offsets), 3)."""
        q = p[:, None, :] + offsets[None, :, None] * n[:, None, :]
        c = [q[..., 1].ravel(), q[..., 0].ravel()]
        src = self.soft if soft else self.raw
        out = np.stack([ndimage.map_coordinates(src[..., k], c, order=1, mode='nearest') for k in range(3)], -1)
        return out.reshape(q.shape[:2] + (3,))


def scores(strip, kind, unit):
    """Edge strength across the line, per family: {name: (0..1 strength, raw strength, weak below)}."""
    r, g, b = strip[..., 0], strip[..., 1], strip[..., 2]
    light = 40.0 * np.log(0.3 * r + 0.59 * g + 0.11 * b + 6.0)
    sigma = max(0.7, 1.0 * unit) / OSTEP

    def slope(x):
        return ndimage.gaussian_filter1d(x, sigma, axis=1, order=1) / OSTEP

    if kind in ('gap', 'bright'):
        narrow = ndimage.gaussian_filter1d(light, max(0.5, 0.8 * unit) / OSTEP, axis=1)
        wide = ndimage.gaussian_filter1d(light, max(3.0, 5.0 * unit) / OSTEP, axis=1)
        raw = {'dark' if kind == 'gap' else 'bright': np.maximum((wide - narrow) if kind == 'gap' else
                                                                  (narrow - wide), 0)}
        floor, weak = 3.0, 0.8
    else:
        dl = slope(light)
        colour = 0.5 * np.hypot(slope(0.5 * (r - g)), slope(0.5 * (b - 0.5 * (r + g))))
        if kind == 'outline':
            raw = {'outline': np.hypot(dl, colour)}
        else:                       # the two directions of a step are different lines (the two sides of a seal)
            raw = {'rising': np.maximum(dl, 0) + 0.5 * colour, 'falling': np.maximum(-dl, 0) + 0.5 * colour}
        floor, weak = 1.5, 0.6
    return {k: (np.clip(v / max(float(np.percentile(v, 99)), floor), 0, 1), v, weak) for k, v in raw.items()}


def best_path(score, max_shift, penalty, closed=False):
    """The offset index per sample giving the largest total score with a smooth, continuous path."""
    n, m = score.shape
    if closed:
        pad = min(n, 120)
        ring = np.concatenate([score[-pad:], score, score[:pad]])
        return best_path(ring, max_shift, penalty)[pad:pad + n]
    shifts = np.arange(-max_shift, max_shift + 1)
    pen = penalty * (shifts * OSTEP) ** 2
    cost = score[0].copy()
    back = np.zeros((n, m), np.int32)
    k = np.arange(m)
    for i in range(1, n):
        windows = sliding_window_view(np.pad(cost, max_shift, constant_values=-1e18), 2 * max_shift + 1) - pen
        j = np.argmax(windows, axis=1)
        back[i] = k + j - max_shift
        cost = windows[k, j] + score[i]
    path = np.zeros(n, np.int32)
    path[-1] = int(np.argmax(cost))
    for i in range(n - 1, 0, -1):
        path[i - 1] = back[i, path[i]]
    return path


def find_candidates(families, offsets, picture, band, closed):
    """The distinct continuous edges along a run, best first."""
    found = []
    max_shift = max(1, int(round(picture.step / OSTEP)))
    gap = max(1, int(round(picture.apart / OSTEP)))
    for family, (score, raw, weak) in families.items():
        work = score - PULL * (offsets / band) ** 2
        rows = np.arange(len(score))
        for _ in range(SHOWN):
            path = best_path(work, max_shift, SMOOTH, closed)
            quality = float(score[rows, path].mean())
            support = float((raw[rows, path] >= weak).mean())
            if quality < 0.08 or support < 0.25:
                break
            off = offsets[path]
            rank = quality * (0.5 + 0.5 * support) - RANK_PULL * float(np.mean((off / band) ** 2))
            found.append(dict(family=family, path=path, offset=off, quality=quality, support=support, rank=rank))
            for i, c in enumerate(path):
                work[i, max(0, c - gap):c + gap + 1] = -1.0
    out = []
    for c in sorted(found, key=lambda c: -c['rank']):
        if all(np.median(np.abs(c['offset'] - o['offset'])) >= 0.8 * picture.apart for o in out):
            out.append(c)
    return out[:SHOWN]


# ------------------------------------------------------------------ lines

def read_spec(path, defs):
    doc = load_json(path, 'trace spec')
    lines = doc.get('lines') if isinstance(doc, dict) else None
    if not isinstance(lines, list) or not lines:
        raise BadInput('%s needs a list "lines"' % path)
    seen = set()
    for i, ln in enumerate(lines):
        name = ln.get('name') if isinstance(ln, dict) else None
        if not name:
            raise BadInput('%s: line %d needs a "name"' % (path, i))
        if name in seen:
            raise BadInput('%s: line name %r is used twice (use _b, _c for further pieces)' % (path, name))
        seen.add(name)
        a = np.asarray(ln.get('anchors', []), float)
        need = 5 if ln.get('ellipse') else 2
        if a.ndim != 2 or a.shape[1:] != (2,) or len(a) < need:
            raise BadInput('%s: line %r needs %d or more [u, v] anchors' % (path, name, need))
        d = definition(name, defs)
        kind = ln.get('kind', d['kind'])
        kinds = kind if isinstance(kind, list) else [kind]      # a list gives one kind per run
        if not kinds or any(k not in KINDS for k in kinds):
            raise BadInput('%s: line %r: kind must be one of %s' % (path, name, ', '.join(KINDS)))
        ln['_anchors'], ln['_kind'], ln['_means'] = a, kinds[0], d['means']
        ln['_kinds'] = kinds if isinstance(kind, list) else None
    return lines


def anchor_warnings(ln, unit):
    """Anchors that will make a poor strip: said before anyone reads a sheet."""
    a = ln['_anchors']
    out = []
    if ln.get('ellipse'):
        return out
    corners = {int(c) for c in ln.get('corners', [])}
    v = np.diff(a, axis=0)
    size = np.linalg.norm(v, axis=1)
    for i in range(1, len(v)):
        if i not in corners and size[i - 1] > 1 and size[i] > 1 and v[i - 1] @ v[i] < -0.5 * size[i - 1] * size[i]:
            out.append('the anchors turn back at anchor %d: mark it a corner or fix their order' % i)
    gap = float(np.linalg.norm(a[0] - a[-1]))
    if not ln.get('closed') and len(a) > 3 and gap < 30 * unit and size.sum() > 6 * max(gap, 5 * unit):
        out.append('its ends are %d px apart: add "closed": true if it is a loop' % round(gap))
    return out


def runs_of(ln):
    """Split a line into runs at its corners. Returns [(base curve about 1 px apart, closed)]."""
    a = ln['_anchors']
    if ln.get('ellipse'):
        centre, axes, angle = fit_ellipse(a)
        n = max(90, int(2 * np.pi * axes.max()))
        q = ellipse_points(centre, axes, angle, np.linspace(0, 2 * np.pi, n, endpoint=False))
        if not ln.get('arc'):
            return [(np.vstack([q, q[:1]]), True)]
        mask = on_arc(q, centre, ln['arc'])
        start = int(np.argmax(~mask))           # rotate so that the arc is one run
        q, mask = np.roll(q, -start, 0), np.roll(mask, -start)
        return [(q[mask], False)]
    closed = bool(ln.get('closed'))
    corners = sorted({int(c) for c in ln.get('corners', [])})
    if any(not 0 <= c < len(a) for c in corners):
        raise BadInput('line %r: "corners" are anchor numbers from 0 to %d' % (ln['name'], len(a) - 1))
    if closed and not corners:
        return [(spline(list(a), closed=True), True)]
    if closed:
        first = corners[0]
        order = list(range(first, len(a))) + list(range(first + 1))
        cuts = [k for k, i in enumerate(order) if i in corners]
        if cuts[-1] != len(order) - 1:
            cuts.append(len(order) - 1)
    else:
        order = list(range(len(a)))
        cuts = sorted({0, len(a) - 1} | set(corners))
    return [(spline([a[order[k]] for k in range(i, j + 1)]), False) for i, j in zip(cuts[:-1], cuts[1:])]


def search_run(picture, ln, base, closed, kind=None):
    band = float(ln.get('band') or picture.band)
    p, s = resample(base, picture.step, closed)
    n = normals(p, closed)
    offsets = np.arange(-band, band + 1e-6, OSTEP)
    kind = kind or ln['_kind']
    families = scores(picture.strip(p, n, offsets), kind, picture.unit)
    return dict(p=p, s=s, n=n, offsets=offsets, band=band, closed=closed, base=base, families=families, kind=kind,
                candidates=find_candidates(families, offsets, picture, band, closed))


def search(picture, ln):
    """Every run of a line, searched."""
    parts = runs_of(ln)
    kinds = ln.get('_kinds')
    if kinds and len(kinds) != len(parts):
        raise BadInput('line %r: "kind" as a list needs one per run (%d)' % (ln['name'], len(parts)))
    return [search_run(picture, ln, base, closed, kinds[i] if kinds else None)
            for i, (base, closed) in enumerate(parts)]


def picked(ln, run_index, n_runs, found):
    """The candidate number wanted at each sample of a run (0 = keep the anchors' curve), or None if unpicked."""
    pick = ln.get('pick')
    if isinstance(pick, list):
        if len(pick) != n_runs:
            raise BadInput('line %r: "pick" as a list needs one number per run (%d)' % (ln['name'], n_runs))
        pick = pick[run_index]
    if pick is None:
        return None
    want = np.full(len(found['p']), int(pick))
    switches = ln.get('switch', [])
    if any(len(sw) != 3 for sw in switches):
        raise BadInput('line %r: each "switch" is [run, from_px, number]' % ln['name'])
    # by distance, not as listed: each switch holds from its distance on, so one written late must not undo the rest
    for sw in sorted(switches, key=lambda sw: float(sw[1])):
        if int(sw[0]) == run_index:
            want[found['s'] >= float(sw[1])] = int(sw[2])
    bad = sorted(set(want) - set(range(len(found['candidates']) + 1)))
    if bad:
        raise BadInput('line %r run %d: there is no candidate %d (0 to %d)'
                       % (ln['name'], run_index, bad[0], len(found['candidates'])))
    return want


def follow(picture, found, want):
    """Offsets along a run following the wanted candidates, and which samples are doubtful and why."""
    n = len(found['p'])
    rows = np.arange(n)
    cands, offsets = found['candidates'], found['offsets']
    unreviewed = want is None
    if want is None:
        want = np.full(n, 1 if cands else 0)
    off = np.zeros(n)
    flags = {k: np.zeros(n, bool) for k in ('weak', 'rival', 'far', 'as_clicked', 'unreviewed')}
    flags['unreviewed'][:] = unreviewed
    flags['as_clicked'][:] = want == 0
    for number, c in enumerate(cands, 1):
        here = want == number
        if not here.any():
            continue
        score, raw, weak = found['families'][c['family']]
        k = c['path']
        km, kp = np.maximum(k - 1, 0), np.minimum(k + 1, len(offsets) - 1)
        a, b, d = raw[rows, km], raw[rows, k], raw[rows, kp]
        den = a - 2 * b + d
        sub = np.where(den < 0, 0.5 * (a - d) / np.where(den == 0, 1, den), 0)
        exact = offsets[k] + np.clip(sub, -1, 1) * OSTEP
        off[here] = exact[here]
        flags['weak'] |= here & (b < weak)
        for other in cands:
            if other is not c and other['family'] == c['family']:
                near = np.abs(other['offset'] - c['offset']) <= picture.rival
                flags['rival'] |= here & near & (raw[rows, other['path']] >= RIVAL * np.maximum(b, weak))
    good = ~flags['weak'] & (want > 0)
    fill = flags['weak'] & (want > 0)
    if good.sum() >= 2 and fill.any():
        off[fill] = np.interp(rows[fill], rows[good], off[good])
    off = ndimage.gaussian_filter1d(off, 1.2, mode='wrap' if found['closed'] else 'nearest')
    off[want == 0] = 0
    reach = max(2, int(round(JOIN * picture.unit / picture.step)))
    for i in np.flatnonzero(np.diff(want)) + 1:             # a switch is joined over a short length, not jumped
        a, b = max(0, i - reach), min(n - 1, i + reach)
        off[a:b + 1] = np.linspace(off[a], off[b], b - a + 1)
    flags['step'] = np.zeros(n, bool)
    k = max(2, int(round(6.0 * picture.unit / picture.step)))
    if n > 2 * k:
        for i in np.flatnonzero(np.abs(off[2 * k:] - off[:-2 * k]) > max(3.0, STEP * picture.unit)) + k:
            flags['step'][max(0, i - k):i + k + 1] = True
    flags['far'] = np.abs(off) > picture.far
    return off, flags


def stretches(points, s, mask, least):
    """Contiguous true stretches of a mask as records with a few points of each for drawing."""
    out, i, n = [], 0, len(mask)
    while i < n:
        if not mask[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and mask[j + 1]:
            j += 1
        if s[j] - s[i] >= least or (i == 0 and j == n - 1):
            keep = list(range(i, j + 1, 5))
            keep += [j] if keep[-1] != j else []
            out.append(dict(length_px=round(float(s[j] - s[i]), 1),
                            points=[[round(float(u), 1), round(float(v), 1)] for u, v in points[keep]]))
        i = j + 1
    return out


def build_line(picture, ln):
    parts = runs_of(ln)
    found = search(picture, ln)
    pieces, doubt, unreviewed = [], [], False
    for r, f in enumerate(found):
        want = picked(ln, r, len(found), f)
        unreviewed |= want is None
        off, flags = follow(picture, f, want)
        q = f['p'] + off[:, None] * f['n']
        for why, mask in flags.items():
            least = 0 if why == 'step' else 12 * picture.unit
            doubt += [dict(why=why, run=r, **rec) for rec in stretches(q, f['s'], mask, least)]
        pieces.append(q)
    eps, longest = 0.5 * max(1.0, picture.unit), 60 * max(1.0, picture.unit)
    if ln.get('ellipse'):
        pick = ln.get('pick')
        q = pieces[0]
        if pick is not None and not np.any(np.asarray(pick) != 0):
            q = ln['_anchors']                      # kept as clicked
        else:
            for _ in range(4):                      # fit the ellipse to the followed edge, dropping outliers
                c, ax, ang = fit_ellipse(q)
                dense = ellipse_points(c, ax, ang, np.linspace(0, 2 * np.pi, 2880, endpoint=False))
                d = cKDTree(dense).query(q)[0]
                keep = d <= max(1.2, 2.0 * float(np.median(d)))
                if keep.sum() < max(20, 0.4 * len(q)) or keep.all():
                    break
                q = q[keep]
        c, ax, ang = fit_ellipse(q)
        n = max(90, int(2 * np.pi * ax.max() / 2.0))
        full = ellipse_points(c, ax, ang, np.linspace(0, 2 * np.pi, n, endpoint=False))
        if ln.get('arc'):
            m = on_arc(full, c, ln['arc'])
            start = int(np.argmax(~m))
            full, m = np.roll(full, -start, 0), np.roll(m, -start)
            out, closed = simplify(full[m], eps, longest), False
        else:
            out, closed = simplify(np.vstack([full, full[:1]]), eps, longest)[:-1], True
    else:
        closed = bool(ln.get('closed'))
        out = []
        for q, (_, loop) in zip(pieces, parts):
            sm = simplify(np.vstack([q, q[:1]]) if loop else q, eps, longest)
            if out:                                  # runs meet at a corner: join them halfway
                out[-1] = 0.5 * (out[-1] + sm[0])
                sm = sm[1:]
            out.extend(sm)
        out = np.array(out)
        if closed and np.linalg.norm(out[0] - out[-1]) < 6 * picture.unit:
            out = out[:-1]
        # a doubling back that is not a marked corner
        v = np.diff(out, axis=0)
        length = np.linalg.norm(v, axis=1)
        marked = ln['_anchors'][[int(c) for c in ln.get('corners', [])]] if ln.get('corners') else np.zeros((0, 2))
        for i in range(len(v) - 1):
            if length[i] > 1 and length[i + 1] > 1 and v[i] @ v[i + 1] < -0.2 * length[i] * length[i + 1]:
                at = out[i + 1]
                if not len(marked) or np.linalg.norm(marked - at, axis=1).min() > picture.band:
                    doubt.append(dict(why='doubles_back', run=0, length_px=0,
                                      points=[[round(float(u), 1), round(float(v_), 1)] for u, v_ in out[i:i + 3]]))
    W, H = picture.image.size
    out = np.clip(out, [0, 0], [W - 1, H - 1])
    trace = dict(name=ln['name'], points=[[round(float(u), 1), round(float(v), 1)] for u, v in out],
                 closed=bool(closed), kind=ln['_kind'])
    for key in ('note', 'curve'):
        if ln.get(key):
            trace[key] = ln[key]
    if doubt:
        trace['doubt'] = doubt
    return trace, unreviewed, found


# ------------------------------------------------------------------ pick sheets

def numbered(draw, xy, number, colour, size):
    draw.text(xy, str(number), fill=colour, font=font(size), stroke_width=3, stroke_fill=(0, 0, 0))


def labels(draw, at, size):
    """Numbers where candidates pass one place, moved sideways where they would sit on each other. at: [(x, y, n)]"""
    placed = []
    for x, y, number in sorted(at, key=lambda t: t[1]):
        shift = 0
        while any(abs(y - v) < size and abs(x + shift - u) < size for u, v in placed):
            shift += size
        placed.append((x + shift, y))
        if shift:
            draw.line([(x, y), (x + shift + 4, y - 4)], fill=COLOURS[number - 1], width=1)
        draw.ellipse([x - 1.5, y - 1.5, x + 1.5, y + 1.5], fill=COLOURS[number - 1])
        numbered(draw, (x + shift + 2, y - size - 1), number, COLOURS[number - 1], size)


def lifted(arr):
    """Dark or flat pixels stretched so that their edges can be seen."""
    lo, hi = np.percentile(arr, [1, 99])
    return np.clip((arr - lo) / max(hi - lo, 20.0), 0, 1) ** 0.7 * 255


def hard_to_see(arr):
    lo, third, hi = np.percentile(arr, [2, 35, 98])
    return third < 60 or hi - lo < 80       # a third of it is dark (whatever else is bright), or it is all flat


def mark_ticks(length, lo, hi):
    """The distances along a run that are marked, for a chunk from lo to hi."""
    step = 50 if hi - lo <= 700 else 100
    return range(int(np.ceil(lo / step)) * step, int(min(hi, length)) + 1, step)


def context_pair(picture, base, found, lo, hi, side=690):
    """The photo round one chunk of a run: clean, and with the candidates and distances along it drawn."""
    inside = (found['s'] >= lo) & (found['s'] <= hi)
    p, n = found['p'][inside], found['n'][inside]
    pad = found['band'] + 20 * picture.unit
    u0, v0 = p.min(0) - pad
    u1, v1 = p.max(0) + pad
    need = 0.3 * max(u1 - u0, v1 - v0)              # a long straight part is not shown as a sliver
    if u1 - u0 < need:
        u0, u1 = (u0 + u1 - need) / 2, (u0 + u1 + need) / 2
    if v1 - v0 < need:
        v0, v1 = (v0 + v1 - need) / 2, (v0 + v1 + need) / 2
    scale = min(4.0, side / max(u1 - u0, v1 - v0))
    size = (max(1, int((u1 - u0) * scale)), max(1, int((v1 - v0) * scale)))
    clean = picture.image.crop((int(u0), int(v0), int(np.ceil(u1)), int(np.ceil(v1)))).resize(size, Image.LANCZOS)
    marked = clean.copy()
    pixels = np.asarray(clean, np.float32)
    if hard_to_see(pixels):
        marked = Image.fromarray(lifted(pixels).astype(np.uint8))
    d = ImageDraw.Draw(marked)
    origin = np.array([int(u0), int(v0)])
    count = max(1, len(found['candidates']))
    for number, c in enumerate(found['candidates'], 1):
        q = (p + c['offset'][inside][:, None] * n - origin) * scale
        d.line([tuple(x) for x in q], fill=COLOURS[number - 1], width=1)
        x, y = q[int(len(q) * (number - 0.5) / count)]
        numbered(d, (x + 2, y - 8), number, COLOURS[number - 1], 16)
    for at in mark_ticks(found['s'][-1], lo, hi):  # on the side that is the top of the strip
        i = int(np.argmin(np.abs(found['s'] - at)))
        x, y = (found['p'][i] - (found['band'] + 8 * picture.unit) * found['n'][i] - origin) * scale
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(255, 255, 255), outline=(0, 0, 0))
        d.text((x + 3, y - 6), str(at), fill=(255, 255, 255), font=font(11), stroke_width=2, stroke_fill=(0, 0, 0))
    return clean, marked


def strip_images(picture, found, lo, hi, width=1400, height=380):
    """The chunk unrolled: along the line left to right, across it top to bottom, magnified across. Returns the
    clean strip, a brightened one when the clean one is hard to see, and the one with the candidates drawn."""
    p, s = resample(found['base'], 1.0, found['closed'])
    keep = (s >= lo) & (s <= hi)
    n = normals(p, found['closed'])[keep]
    p, s = p[keep], s[keep]
    offsets = found['offsets']
    arr = picture.strip(p, n, offsets, soft=False).transpose(1, 0, 2)
    sx = min(width / max(1, len(p)), max(3.0, 500.0 / max(1, len(p))))     # a short run is magnified more
    sy = min(8.0, height / len(offsets))
    size = (max(1, int(len(p) * sx)), max(1, int(len(offsets) * sy)))

    def picture_of(a):
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize(size, Image.BICUBIC)

    clean = picture_of(arr)
    bright = picture_of(lifted(arr)) if hard_to_see(arr) else None
    marked = Image.new('RGB', (size[0], size[1] + 18), (24, 24, 24))
    marked.paste(bright or clean, (0, 0))
    d = ImageDraw.Draw(marked)

    def xy(at, off):
        return (at - lo) * sx, (off - offsets[0]) / OSTEP * sy

    for x in range(0, size[0], 14):                 # the anchors' curve, dashed
        y = xy(lo, 0)[1]
        d.line([(x, y), (x + 5, y)], fill=(150, 150, 150), width=1)
    inside = (found['s'] >= lo) & (found['s'] <= hi)
    lines = []
    for number, c in enumerate(found['candidates'], 1):
        q = [xy(a, o) for a, o in zip(found['s'][inside], c['offset'][inside])]
        if len(q) < 2:
            continue
        d.line(q, fill=COLOURS[number - 1], width=1)
        lines.append((number, q))
    stations = max(3, int(size[0] // 230))
    for k in range(stations):
        frac = (k + 0.3) / stations
        labels(d, [(*q[int(frac * (len(q) - 1))], number) for number, q in lines], 14)
    for at in mark_ticks(found['s'][-1], lo, hi):
        x = (at - lo) * sx
        d.line([(x, size[1]), (x, size[1] + 4)], fill=(255, 255, 255))
        d.text((x + 2, size[1] + 3), str(at), fill=(255, 255, 255), font=font(11))
    return [clean] + ([bright] if bright else []) + [marked]


def wrapped(draw, text, width, size):
    f, out = font(size), ['']
    for word in text.split():
        trial = (out[-1] + ' ' + word).strip()
        if out[-1] and draw.textlength(trial, font=f) > width:
            out.append(word)
        else:
            out[-1] = trial
    return out


def sheets(picture, view, ln, found, folder):
    """Write the pick sheets of one line; returns their file names."""
    names = []
    chunk = max(300.0, 780.0 * picture.unit)
    for r, f in enumerate(found):
        length = float(f['s'][-1])
        count = max(1, int(np.ceil(length / chunk)))
        for k in range(count):
            lo, hi = length * k / count, length * (k + 1) / count
            clean, marked = context_pair(picture, f['base'], f, lo, hi)
            strips = strip_images(picture, f, lo, hi)
            title = '%s  %s   run %d of %d, part %d of %d   (distances on the photo mark the side at the top of the' \
                    ' strip)' % (view, ln['name'], r, len(found), k + 1, count)
            means = '%s  [%s]' % (ln['_means'], f['kind'])
            offered = ';  '.join('%d: %s, seen on %d%%' % (i, c['family'], round(100 * c['support']))
                                 for i, c in enumerate(f['candidates'], 1)) or 'no edge found: pick 0 or move anchors'
            width = max(strips[0].width, 2 * clean.width + 8, 900)
            measure = ImageDraw.Draw(Image.new('RGB', (1, 1)))
            header = [(text, colour) for whole, colour in ((title, (255, 255, 255)), (means, (255, 220, 120)),
                                                           (offered, (200, 200, 200)))
                      for text in wrapped(measure, whole, width - 12, 14)]
            top = 6 + 19 * len(header)
            height = top + clean.height + sum(s.height + 8 for s in strips)
            sheet = Image.new('RGB', (width, height), (60, 60, 60))
            d = ImageDraw.Draw(sheet)
            for i, (text, colour) in enumerate(header):
                d.text((6, 3 + 19 * i), text, fill=colour, font=font(14))
            sheet.paste(clean, (0, top))
            sheet.paste(marked, (clean.width + 8, top))
            y = top + clean.height + 8
            for s in strips:
                sheet.paste(s, (0, y))
                y += s.height + 8
            fn = '%s-r%d-%d.jpg' % (ln['name'], r, k + 1)
            sheet.save(os.path.join(folder, fn), quality=92)
            names.append(fn)
    return names


# ------------------------------------------------------------------ commands

def look_at(found, text):
    """Say where each candidate lies beside one point of the picture."""
    try:
        q = np.array([float(x) for x in text.split(',')])
        assert q.shape == (2,)
    except (ValueError, AssertionError):
        raise BadInput('point %r is not u,v' % text)
    away = [np.linalg.norm(f['p'] - q, axis=1) for f in found]
    r = int(np.argmin([d.min() for d in away]))
    i, f = int(np.argmin(away[r])), found[r]
    print('%s: run %d, %d px along it; the anchors\' curve is %.1f px away' % (text, r, round(f['s'][i]), away[r][i]))
    for number, c in enumerate(f['candidates'], 1):
        x = f['p'][i] + c['offset'][i] * f['n'][i]
        print('  %d  %-8s at %.1f,%.1f   %.1f px from the point' % (number, c['family'], x[0], x[1],
                                                                  np.linalg.norm(x - q)))


def main(argv):
    ap = ArgParser(usage_line=USAGE)
    ap.add_argument('command', choices=['candidates', 'build', 'at'])
    ap.add_argument('points', nargs='*')
    ap.add_argument('--project', default=os.path.dirname(TOOLS))
    ap.add_argument('--view')
    ap.add_argument('--line', default='')
    a = ap.parse_intermixed_args(argv) if argv else ap.parse(argv)
    if a.command == 'at' and (not a.view or not a.line or ',' in a.line or not a.points):
        raise BadInput('"at" needs --view, one --line and one or more u,v points')
    if a.command != 'at' and a.points:
        raise BadInput('only "at" takes points')
    project = os.path.abspath(a.project)
    lm = load_json(os.path.join(project, 'data', 'landmarks.json'), 'landmarks.json')
    entries = {e['view']: e for e in lm}
    spec_dir = os.path.join(project, 'data', 'trace_spec')
    if a.view:
        views = [a.view]
    else:
        views = [v for v in entries if os.path.isfile(os.path.join(spec_dir, v + '.json'))]
    if not views:
        raise BadInput('no trace spec in %s' % spec_dir)
    defs = load_definitions(project)
    only = {n for n in a.line.split(',') if n}
    tpath = os.path.join(project, 'data', 'traces.json')
    traces = load_json(tpath, 'traces.json').get('traces', []) if os.path.isfile(tpath) else []
    missing_total = 0
    for view in views:
        if view not in entries:
            raise BadInput('view %r is not in landmarks.json' % view)
        lines = read_spec(os.path.join(spec_dir, view + '.json'), defs)
        wanted = [ln for ln in lines if not only or ln['name'] in only]
        unknown = only - {ln['name'] for ln in lines}
        if a.view and unknown:
            raise BadInput('no line %s in the spec of %s' % (', '.join(sorted(unknown)), view))
        picture = Picture(project, entries[view])
        if a.command == 'at':
            if not wanted:
                raise BadInput('no line %s in the spec of %s' % (a.line, view))
            found = search(picture, wanted[0])
            for text in a.points:
                look_at(found, text)
            return EXIT_OK
        warned = ['  check %s: %s' % (ln['name'], w) for ln in wanted for w in anchor_warnings(ln, picture.unit)]
        if a.command == 'candidates':
            folder = os.path.join(project, 'evidence', 'trace-picks', view)
            os.makedirs(folder, exist_ok=True)
            listing = os.path.join(project, 'evidence', 'trace-picks', view + '.json')
            summary = load_json(listing, 'pick listing') if only and os.path.isfile(listing) else {}
            for ln in wanted:
                found = search(picture, ln)
                summary[ln['name']] = dict(
                    means=ln['_means'], kind=ln['_kind'], sheets=sheets(picture, view, ln, found, folder),
                    runs=[dict(length_px=round(float(f['s'][-1]), 1),
                               candidates=[dict(number=i, family=c['family'], support=round(c['support'], 2),
                                                quality=round(c['quality'], 2),
                                                median_offset_px=round(float(np.median(c['offset'])), 1))
                                           for i, c in enumerate(f['candidates'], 1)]) for f in found])
            save_json(listing, summary)
            print('%-18s %d lines, %d pick sheets in %s'
                  % (view, len(wanted), sum(len(summary[ln['name']]['sheets']) for ln in wanted), folder))
            for text in warned:
                print(text)
            continue
        new, missing, counts = [], [], {}
        for ln in wanted:
            trace, unreviewed, _ = build_line(picture, ln)
            trace['view'] = view
            new.append(trace)
            missing += [ln['name']] if unreviewed else []
            for rec in trace.get('doubt', []):
                counts[rec['why']] = counts.get(rec['why'], 0) + 1
                if rec['why'] == 'step':
                    u, v = rec['points'][len(rec['points']) // 2]
                    warned.append('  check %s: steps sideways near %d,%d' % (ln['name'], u, v))
        built = {t['name'] for t in new}
        traces = [t for t in traces if not (t.get('view') == view and t.get('name') in built)] + new
        missing_total += len(missing)
        print('%-18s %d lines built; doubtful stretches: %s%s' % (
            view, len(new), ', '.join('%s %d' % kv for kv in sorted(counts.items())) or 'none',
            '; NO PICK: %s' % ', '.join(missing) if missing else ''))
        for text in warned:
            print(text)
    if a.command == 'build':
        order = {v: i for i, v in enumerate(entries)}
        traces.sort(key=lambda t: order.get(t.get('view'), len(order)))
        save_json(tpath, {'traces': traces})
    return EXIT_GATE if missing_total else EXIT_OK


if __name__ == '__main__':
    run(main)
