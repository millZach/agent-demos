"""Check the traces against each other through the solved cameras: does one name mean one line on the car?

usage: python tools/trace_check.py [--project DIR] [--out DIR] [--limit-mm N]

For every line traced in three or more views, points are built in 3D from pairs of views and projected into the
others. A line that no point of the car can explain in all of them is flagged: usually one view traced a
different edge, or used the name for something else. Lines ending _l and _r are each other's mirror image, so a
right-hand trace counts as another view of the left-hand line.

A view is named as the suspect only when the others agree once it is left out, which takes four views. Otherwise
the check says it cannot tell.

Writes <out>/trace_check.json (default evidence/trace-check) and one picture per flagged line: the suspect view
with its trace (magenta), where it disagrees (red) and where the other views put the line (orange), or, with no
suspect, every view's trace side by side.
It finds wrong names and wrong edges tens of millimetres out, not errors of a few pixels: its limit is never
below the cameras' own error. Exit 1 when a line is flagged, 2 on bad input.
"""
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trace_lines as T  # noqa: E402
from _common import (ArgParser, BadInput, EXIT_GATE, EXIT_OK, font, load_cameras, load_json, number,  # noqa: E402
                     open_image, run, save_json)

USAGE = 'python tools/trace_check.py [--project DIR] [--out DIR] [--limit-mm N]'
TOOLS = os.path.dirname(os.path.abspath(__file__))
FLIP = np.array([1.0, -1.0, 1.0])
DEPTHS = 300
PER_VIEW = 30


class Seen:
    """One observation of a line: a view's camera and trace pieces, mirrored for a right-hand name."""

    def __init__(self, view, mirrored, camera, offset, unit):
        self.view, self.mirrored, self.camera, self.offset, self.unit = view, mirrored, camera, offset, unit
        self.pieces, self.names = [], []

    def add(self, trace):
        p = np.asarray(trace['points'], float) - self.offset
        if trace.get('closed') and len(p) > 2:
            p = np.vstack([p, p[:1]])
        self.pieces.append((p, bool(trace.get('closed'))))
        self.names.append(trace['name'])

    def ready(self):
        dense, ends = [], []
        for p, closed in self.pieces:
            q, _ = T.resample(p, 1.0)
            e = np.zeros(len(q), bool)
            if not closed:
                e[0] = e[-1] = True
            dense.append(q)
            ends.append(e)
        self.tree = cKDTree(np.vstack(dense))
        self.is_end = np.concatenate(ends)
        self.a = np.vstack([p[:-1] for p, _ in self.pieces])
        self.b = np.vstack([p[1:] for p, _ in self.pieces])

    def label(self):
        return self.view + (' (mirrored: %s)' % ', '.join(sorted(set(self.names))) if self.mirrored else '')

    def project(self, X):
        X = X * FLIP if self.mirrored else X
        return self.camera.project(X), self.camera.depth(X)

    def ray(self, uv):
        o, d = self.camera.ray(uv)
        return (o * FLIP, d * FLIP) if self.mirrored else (o, d)

    def samples(self):
        total = sum(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() for p, _ in self.pieces)
        spacing = max(4.0, total / PER_VIEW)
        return np.vstack([T.resample(p, spacing)[0] for p, _ in self.pieces])

    def distance_mm(self, X):
        """(distance of each point's projection from the trace in mm, whether the trace reaches there)."""
        uv, depth = self.project(X)
        d, i = self.tree.query(np.nan_to_num(uv))
        covered = (depth > 0) & (~self.is_end[i] | (d < 8 * self.unit))
        return d * self.camera.mm_per_px(X * FLIP if self.mirrored else X), covered


def clip_to_box(o, d, lo, hi):
    with np.errstate(divide='ignore', invalid='ignore'):
        t0, t1 = (lo - o) / d, (hi - o) / d
    near = np.nanmax(np.minimum(t0, t1))
    far = np.nanmin(np.maximum(t0, t1))
    return (near, far) if far > max(near, 0) else None


def crossings(uv, X, other):
    """3D points where the projected ray (uv at the 3D points X) crosses another view's trace."""
    p, r = uv[:-1][:, None, :], (uv[1:] - uv[:-1])[:, None, :]
    q, s = other.a[None, :, :], (other.b - other.a)[None, :, :]
    den = r[..., 0] * s[..., 1] - r[..., 1] * s[..., 0]
    size = np.linalg.norm(r, axis=2) * np.linalg.norm(s, axis=2)
    with np.errstate(divide='ignore', invalid='ignore'):
        t = ((q - p)[..., 0] * s[..., 1] - (q - p)[..., 1] * s[..., 0]) / den
        u = ((q - p)[..., 0] * r[..., 1] - (q - p)[..., 1] * r[..., 0]) / den
    hit = (np.abs(den) > 0.14 * np.maximum(size, 1e-9)) & (t >= 0) & (t < 1) & (u >= 0) & (u < 1)
    i, j = np.nonzero(hit)
    return X[:-1][i] + t[i, j][:, None] * (X[1:] - X[:-1])[i]


def disagreement(table):
    """Per candidate, how badly the views that reach there disagree: the worst of them, or the second worst when
    four or more do, so that one bad view does not damn the good ones. nan where no further view reaches."""
    count = np.isfinite(table).sum(axis=1)
    ordered = -np.sort(-np.where(np.isfinite(table), table, -1.0), axis=1)
    out = ordered[:, 0]
    if table.shape[1] > 1:
        out = np.where(count >= 4, ordered[:, 1], out)
    # candidates that few views can judge must not win just for being untested
    return np.where(count >= min(2, count.max(initial=0)), np.where(count > 0, out, np.nan), np.nan)


def look(observations, lo, hi):
    """For sample points of every view: the 3D point on their ray that best agrees with the other views.

    Returns (per view: dict(points, alone: sample points that meet no other trace, residuals in mm, at: where
    on the trace each was taken)), (the best 3D points)."""
    stats, points, loose = [], [], []
    for i, obs in enumerate(observations):
        rec = dict(points=0, alone=0, residuals=[], at=[])
        stats.append(rec)
        for q in obs.samples():
            rec['points'] += 1
            o, d = obs.ray(q)
            span = clip_to_box(o, d, lo, hi)
            if span is None:
                rec['alone'] += 1
                continue
            X = o + np.linspace(max(span[0], 1.0), span[1], DEPTHS)[:, None] * d
            candidates, source = [], []
            for j, other in enumerate(observations):
                if j == i:
                    continue
                uv, depth = other.project(X)
                if (depth <= 0).any():
                    continue
                hits = crossings(uv, X, other)
                candidates.extend(hits)
                source.extend([j] * len(hits))
            if not candidates:
                rec['alone'] += 1
                continue
            C, source = np.array(candidates), np.array(source)
            table = np.full((len(C), len(observations)), np.nan)
            for k, other in enumerate(observations):
                if k == i:
                    continue
                dist, covered = other.distance_mm(C)
                table[:, k] = np.where(covered & (source != k), dist, np.nan)
            score = disagreement(table)
            if not np.isfinite(score).any():
                loose.extend(C)                      # only two views reach here: nothing to judge by
                continue
            best = int(np.nanargmin(score))
            rec['residuals'].append(float(score[best]))
            rec['at'].append(q)
            points.append(C[best])
    return stats, np.array(points or loose).reshape(-1, 3)


def verdict(stats, limit):
    """What is wrong with a line seen in three or more views, as fields for its record; {} when nothing is."""
    lonely = [(st['alone'] / st['points'] if st['points'] >= 8 else 0.0) for st in stats]
    off = [float(np.median(st['residuals'])) if len(st['residuals']) >= 8 else 0.0 for st in stats]
    beyond = [sum(r > limit for r in st['residuals']) for st in stats]
    part = [b / len(st['residuals']) if b >= 6 else 0.0 for b, st in zip(beyond, stats)]
    if max(off) > limit:
        return dict(off_mm=round(max(off), 1), why='the views disagree')
    if max(lonely) >= 0.85:
        return dict(why='a view never meets the others in 3D')
    if max(part) >= 0.25:
        return dict(share_beyond=round(max(part), 2), why='part of the line disagrees between views')
    return {}


def blame(seen, lo, hi, limit):
    """The view without which the others agree, or None when that cannot be told. Always None for three views:
    the two left over have nothing to be judged against."""
    if len(seen) < 4:
        return None
    trials = []
    for k in range(len(seen)):
        stats, _ = look(seen[:k] + seen[k + 1:], lo, hi)
        res = np.array([r for st in stats for r in st['residuals']])
        if len(res) >= 5:
            trials.append((float(np.mean(res > limit)), float(np.median(res)), k))
    trials.sort()
    if not trials or (len(trials) > 1 and trials[1][0] - trials[0][0] < 0.1):
        return None
    return trials[0][2]


def split_name(name, names_in_view):
    """(line, side) with a trailing segment letter removed when the view also has the name without it."""
    m = re.fullmatch(r'(.+)_([b-z])', name)
    if m and m.group(1) in names_in_view:
        name = m.group(1)
    tokens = name.split('_')
    side = None
    for i in range(len(tokens) - 1, 0, -1):
        if tokens[i] in ('l', 'r'):
            side = tokens.pop(i)
            break
    return '_'.join(tokens), side


def gather(project, traces, cameras, defs):
    entries = {e['view']: e for e in load_json(os.path.join(project, 'data', 'landmarks.json'), 'landmarks.json')}
    names = {}
    for t in traces:
        names.setdefault(t['view'], set()).add(t['name'])
    lines, units, sided = {}, {}, set()
    steer = {v: float(entries[v].get('steer_deg', 0)) for v in entries}
    steering_set = any(abs(a) > 0.5 for a in steer.values())
    for t in traces:
        view, name = t.get('view'), t.get('name')
        if view not in cameras:
            continue
        d = T.definition(name, defs)
        if d.get('view_dependent') or (d.get('steers') and (not steering_set or abs(steer[view]) > 1.5)):
            continue
        e = entries[view]
        crop = e.get('crop')
        if view not in units:
            units[view] = T.Picture.unit_of(project, e)
        line, side = split_name(name, names[view])
        if side:
            sided.add(line)
        key = (view, side == 'r')
        seen = lines.setdefault(line, {})
        if key not in seen:
            seen[key] = Seen(view, side == 'r', cameras[view], np.array((crop or [0, 0])[:2], float), units[view])
        seen[key].add(t)
    for seen in lines.values():
        for obs in seen.values():
            obs.ready()
    return {k: list(v.values()) for k, v in lines.items()}, sided, entries


def envelope(project, one_sided):
    d = load_json(os.path.join(project, 'data', 'vehicle.json'), 'vehicle.json').get('dimensions', {})
    for key in ('length', 'width', 'height', 'wheelbase'):
        if key not in d:
            raise BadInput('vehicle.json dimensions need %r' % key)
    front = float(d.get('overhang_front', (d['length'] - d['wheelbase']) / 2.0))
    half = d['width'] / 2.0 + 300.0
    return (np.array([-front - 150.0, -half, -60.0]),
            np.array([d['length'] - front + 150.0, 80.0 if one_sided else half, d['height'] + 120.0]))


def picture_of(project, entry, obs, points=(), bad=()):
    """One view with its trace, the places on it that disagree (red) and where the other views put it (orange)."""
    file = entry['file'] if os.path.isabs(entry['file']) else os.path.join(project, entry['file'])
    im = open_image(file, 'file of view %r' % obs.view).convert('RGB')
    d = ImageDraw.Draw(im)
    marks = [p + obs.offset for p, _ in obs.pieces]
    width = max(2, int(round(3 * obs.unit)))
    for p in marks:
        d.line([tuple(x) for x in p], fill=(255, 0, 220), width=width)
    every = np.vstack(marks)
    r = max(4.0, 6 * obs.unit)
    for x, y in (np.asarray(bad, float).reshape(-1, 2) + obs.offset):
        d.ellipse([x - r, y - r, x + r, y + r], outline=(255, 0, 0), width=width)
    if len(points):
        uv, depth = obs.project(points)
        uv = uv[depth > 0] + obs.offset
        r = max(3.0, 4 * obs.unit)
        for x, y in uv:
            d.ellipse([x - r, y - r, x + r, y + r], outline=(255, 130, 0), width=width)
        inside = uv[(uv[:, 0] > 0) & (uv[:, 1] > 0) & (uv[:, 0] < im.width) & (uv[:, 1] < im.height)]
        every = np.vstack([every, inside]) if len(inside) else every
    pad = 80 * obs.unit
    box = [max(0, every[:, 0].min() - pad), max(0, every[:, 1].min() - pad),
           min(im.width, every[:, 0].max() + pad), min(im.height, every[:, 1].max() + pad)]
    crop = im.crop(tuple(int(v) for v in box))
    scale = min(3.0, 1500.0 / max(crop.size))
    crop = crop.resize((max(1, int(crop.width * scale)), max(1, int(crop.height * scale))), Image.LANCZOS)
    ImageDraw.Draw(crop).text((6, 4), obs.label(), fill=(255, 255, 255), font=font(18), stroke_width=3,
                              stroke_fill=(0, 0, 0))
    return crop


def side_by_side(tiles, cell=750):
    for tile in tiles:
        tile.thumbnail((cell, cell), Image.LANCZOS)
    columns = min(len(tiles), 3 if len(tiles) > 4 else 2)
    rows = (len(tiles) + columns - 1) // columns
    sheet = Image.new('RGB', (columns * cell, rows * cell), (40, 40, 40))
    for i, tile in enumerate(tiles):
        sheet.paste(tile, (i % columns * cell, i // columns * cell))
    return sheet.crop((0, 0, columns * cell, (rows - 1) * cell + max(t.height for t in tiles[(rows - 1) * columns:])))


def main(argv):
    ap = ArgParser(usage_line=USAGE)
    ap.add_argument('--project', default=os.path.dirname(TOOLS))
    ap.add_argument('--out')
    ap.add_argument('--limit-mm', type=float)
    a = ap.parse(argv)
    project = os.path.abspath(a.project)
    doc, cameras = load_cameras(os.path.join(project, 'data', 'cameras.json'))
    traces = load_json(os.path.join(project, 'data', 'traces.json'), 'traces.json').get('traces', [])
    if not traces:
        raise BadInput('data/traces.json has no traces')
    defs = T.load_definitions(project)
    lines, sided, entries = gather(project, traces, cameras, defs)
    rms = [number(c.get('rms_mm', 0), 'rms_mm') for c in doc['cameras'].values() if c.get('grade') == 'precise']
    limit = a.limit_mm or max(20.0, 3.0 * float(np.median(rms)) if rms else 20.0)
    rough = {v for v, c in doc['cameras'].items() if c.get('grade', 'precise') != 'precise'}
    out = a.out or os.path.join(project, 'evidence', 'trace-check')
    os.makedirs(out, exist_ok=True)

    report = []
    for line in sorted(lines):
        seen = lines[line]
        rec = dict(line=line, views=[o.label() for o in seen], flagged=False)
        report.append(rec)
        if len(seen) < 2:
            rec['status'] = 'one view: cannot be checked'
            continue
        lo, hi = envelope(project, line in sided)
        stats, _ = look(seen, lo, hi)
        per_view = {}
        for o, st in zip(seen, stats):
            per_view[o.label()] = dict(
                alone=round(st['alone'] / max(1, st['points']), 2), compared=len(st['residuals']),
                median_mm=round(float(np.median(st['residuals'])), 1) if st['residuals'] else None,
                beyond=int(sum(r > limit for r in st['residuals'])))
        rec['per_view'] = per_view
        every = [r for st in stats for r in st['residuals']]
        lonely = [(st['alone'] / st['points'] if st['points'] >= 8 else 0.0) for st in stats]
        if len(seen) == 2:
            rec['status'] = 'two views: only checked that they can meet'
            if min(v['alone'] for v in per_view.values()) >= 0.85:
                rec.update(flagged=True, why='the two traces never meet in 3D')
        elif len(every) < 5:
            rec['status'] = 'the views hardly overlap: cannot be checked'
        else:
            rec.update(status='checked', median_mm=round(float(np.median(every)), 1))
            found = verdict(stats, limit)
            if found:
                rec.update(flagged=True, **found)
        if rec['flagged'] and any(o.view in rough for o in seen):
            firm = [o for o in seen if o.view not in rough]
            names = ', '.join(sorted({o.view for o in seen if o.view in rough}))
            if len(firm) < 3:
                rec['note'] = 'cannot be checked without %s, whose camera is not precise' % names
            else:
                again = look(firm, lo, hi)[0]
                if sum(len(s['residuals']) for s in again) >= 5 and not verdict(again, limit):
                    rec['note'] = 'passes without %s, whose camera is not precise: that trace or that camera' % names
        if rec['flagged']:
            worst = blame(seen, lo, hi, limit)
            if worst is None and len(seen) > 2 and sum(v >= 0.85 for v in lonely) == 1:
                worst = int(np.argmax(lonely))
            if worst is None:
                rec['suspect'] = 'cannot tell'
                picture = side_by_side([picture_of(project, entries[o.view], o) for o in seen])
                name = '%s-all-views.jpg' % line
            else:
                obs = seen[worst]
                rec['suspect'] = obs.label()
                others = seen[:worst] + seen[worst + 1:]
                points = look(others, lo, hi)[1] if len(others) > 1 else np.zeros((0, 3))
                bad = [q for q, r in zip(stats[worst]['at'], stats[worst]['residuals']) if r > limit]
                picture = picture_of(project, entries[obs.view], obs, points, bad)
                name = '%s-%s%s.jpg' % (line, obs.view, '-mirrored' if obs.mirrored else '')
            picture.save(os.path.join(out, name), quality=92)
            rec['picture'] = name
    flagged = sorted([r for r in report if r['flagged']], key=lambda r: -r.get('off_mm', 1e9))
    checked = sum(r.get('status') == 'checked' for r in report)
    save_json(os.path.join(out, 'trace_check.json'),
              dict(limit_mm=round(limit, 1), lines=flagged + [r for r in report if not r['flagged']]))
    print('%d lines: %d checked in three or more views, %d flagged (limit %.0f mm)'
          % (len(report), checked, len(flagged), limit))
    for r in flagged:
        size = ('%.0f mm' % r['off_mm']) if 'off_mm' in r else (
            'part %d%%' % round(100 * r['share_beyond']) if 'share_beyond' in r else 'no meet')
        print('  %-30s %-9s suspect: %s%s' % (r['line'], size, r.get('suspect', ''),
                                              '  [%s]' % r['note'] if r.get('note') else ''))
    return EXIT_GATE if flagged else EXIT_OK


if __name__ == '__main__':
    run(main)
