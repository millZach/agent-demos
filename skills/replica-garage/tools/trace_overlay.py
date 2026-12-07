"""Draw every trace over its reference picture so it can be checked by eye and by number.

usage: python tools/trace_overlay.py --view NAME|all [--project DIR] [--out DIR] [--curves FILE ...]
                                     [--max-px N] [--zoom N] [--tile N]

Reads data/landmarks.json (clicked "points" and "features"), data/cameras.json and data/features-solved.json
(when solved), data/traces.json (edges traced on the pictures), refs/masks/<view>.png (when made) and any
--curves file of 3D model curves.

data/traces.json:  { "traces": [ { "name": str, "view": str, "points": [[u, v], ...]  (whole-file pixels),
                     "closed": bool (optional), "curve": str (optional: name of the 3D model curve it must match),
                     "note": str (optional) } ] }
--curves files:    { "curves": { name: [[x, y, z], ...] } }   vehicle millimetres, ordered polylines

Writes, per view, into --out (default evidence/traces):
  <view>-overlay.jpg  the whole picture with everything drawn on it
  <view>-crops.jpg    zoomed pairs (clean picture | same crop with the marks) at every landmark and along every
                      trace, so each can be checked against the edge in the photograph
  <view>-trace.json   landmark click-to-reprojection errors, and for each trace with a "curve", the distance from
                      the traced edge to the projected model curve in px and mm
Colours: yellow cross = clicked landmark, cyan circle = where the solved camera puts it, magenta = traced edge,
green = mask edge, orange = projected model curve, red = a stretch trace_lines.py marked far, step, doubles_back,
as_clicked or unreviewed, violet = its weaker hints (rival, weak).
Exit 0 on success, 1 when --max-px is given and any trace-to-curve 95th percentile exceeds it, 2 on bad input.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import solve_cameras as SC  # noqa: E402
from _common import (ArgParser, BadInput, Camera, EXIT_GATE, EXIT_OK, font, load_json, mask_boundary,  # noqa: E402
                     open_image, run, save_json)

USAGE = ('python tools/trace_overlay.py --view NAME|all [--project DIR] [--out DIR] [--curves FILE ...] '
         '[--max-px N] [--zoom 4] [--tile 120]')
TOOLS = os.path.dirname(os.path.abspath(__file__))
YELLOW, CYAN, MAGENTA, GREEN, ORANGE = (255, 230, 0), (0, 230, 255), (255, 0, 220), (40, 255, 60), (255, 130, 0)
RED, VIOLET = (255, 40, 40), (150, 130, 255)


def densify(pts, closed=False, step=1.0):
    p = np.asarray(pts, float)
    if closed and len(p) > 2:
        p = np.vstack([p, p[:1]])
    out = [p[:1]]
    for a, b in zip(p[:-1], p[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / step)))
        out.append(a + (b - a) * (np.arange(1, n + 1) / n)[:, None])
    return np.vstack(out)


def draw_marks(im, scale, off, marks, width, labels=True, arm=0):
    """Draw marks onto `im`, whose pixel (0, 0) is whole-file pixel `off`, magnified by `scale`."""
    d = ImageDraw.Draw(im)
    f = font(max(12, int(width * 7)))

    def tr(q):
        q = np.asarray(q, float)
        return (q - np.asarray(off, float) + 0.5) * scale - 0.5

    for pts, colour, label, closed, dots in marks['lines']:
        q = tr(pts)
        if closed and len(q) > 2:
            q = np.vstack([q, q[:1]])
        d.line([tuple(x) for x in q], fill=colour, width=width)
        if dots:
            for x, y in tr(pts):
                d.ellipse([x - width - 1, y - width - 1, x + width + 1, y + width + 1], outline=colour)
        if labels and label:
            x, y = q[len(q) // 2]
            d.text((x + 4, y + 4), label, fill=colour, font=f, stroke_width=2, stroke_fill=(0, 0, 0))
    # in the zoomed crops the cross is long, dark-edged and open in the middle so the clicked pixel stays visible
    r = arm if arm else 7 * width + 6
    gap = max(3, r // 6)
    for name, click, proj in marks['points']:
        x, y = tr(click)
        for a, b in (((x - r, y), (x - gap, y)), ((x + gap, y), (x + r, y)),
                     ((x, y - r), (x, y - gap)), ((x, y + gap), (x, y + r))):
            d.line([a, b], fill=(0, 0, 0), width=width + 2)
            d.line([a, b], fill=YELLOW, width=width)
        if proj is not None:
            px, py = tr(proj)
            q = max(4, r // 3)
            d.ellipse([px - q - 1, py - q - 1, px + q + 1, py + q + 1], outline=(0, 0, 0), width=width + 2)
            d.ellipse([px - q, py - q, px + q, py + q], outline=CYAN, width=width)
            d.line([(x, y), (px, py)], fill=CYAN, width=1)
        if labels:
            d.text((x + r, y - r), name, fill=YELLOW, font=f, stroke_width=2, stroke_fill=(0, 0, 0))


def crop_pair(base, centre, tile, zoom, marks, title):
    """Clean crop beside the same crop with the marks, magnified `zoom` times, centred on a whole-file pixel."""
    u0 = int(round(centre[0] - tile / 2))
    v0 = int(round(centre[1] - tile / 2))
    clean = base.crop((u0, v0, u0 + tile, v0 + tile)).resize((tile * zoom, tile * zoom), Image.LANCZOS)
    marked = clean.copy()
    draw_marks(marked, zoom, (u0, v0), marks, 1, labels=False, arm=40)
    out = Image.new('RGB', (2 * tile * zoom + 6, tile * zoom + 22), (24, 24, 24))
    out.paste(clean, (0, 22))
    out.paste(marked, (tile * zoom + 6, 22))
    ImageDraw.Draw(out).text((4, 3), title, fill=(255, 255, 255), font=font(14))
    return out


def sheet(tiles, cols=2):
    if not tiles:
        return None
    w, h = tiles[0].size
    rows = (len(tiles) + cols - 1) // cols
    out = Image.new('RGB', (cols * w + 8 * (cols - 1), rows * h + 8 * (rows - 1)), (90, 90, 90))
    for i, t in enumerate(tiles):
        out.paste(t, ((i % cols) * (w + 8), (i // cols) * (h + 8)))
    return out


def one_view(project, entry, cams_doc, traces, curves, outdir, zoom, tile):
    view = entry['view']
    path = entry['file'] if os.path.isabs(entry['file']) else os.path.join(project, entry['file'])
    base = open_image(path, 'file of view %r' % view).convert('RGB')
    off = np.array((entry.get('crop') or [0, 0, 0, 0])[:2], float)
    cam, solved = None, {}
    if cams_doc and view in cams_doc.get('cameras', {}):
        cam = Camera.from_dict(cams_doc['cameras'][view])
        solved = cams_doc.get('solved_points', {})
    full, dims = {}, {}
    vpath = os.path.join(project, 'data', 'vehicle.json')
    if os.path.isfile(vpath):
        full, _, _, dims = SC.named_points(load_json(vpath, 'vehicle.json'))

    report = {'view': view, 'file': entry['file'], 'landmarks': {}, 'traces': {}}
    points = []
    spath = os.path.join(project, 'data', 'features-solved.json')
    features = load_json(spath, 'features-solved.json') if os.path.isfile(spath) else {}
    marked = list(entry.get('points', {}).items()) + list(entry.get('features', {}).items())
    for name, uv in marked:
        proj = None
        X = None
        if name in full:
            X = SC.steered(name, full[name], entry.get('steer_deg', 0), dims.get('track_front'))
        elif name in solved:
            X = solved[name]
        elif name in features:
            X = features[name]['position_mm']
        if cam is not None and X is not None:
            proj = cam.project(X)[0] + off
            e = float(np.hypot(*(proj - np.asarray(uv, float))))
            report['landmarks'][name] = {'px': round(e, 2), 'mm': round(e * float(cam.mm_per_px(X)[0]), 1)}
        points.append((name, np.asarray(uv, float), proj))

    projected = {}
    if cam is not None:
        for name, pts in curves.items():
            X = densify(np.asarray(pts, float), step=10.0)
            front = cam.depth(X) > 0 if cam.kind == 'perspective' else np.ones(len(X), bool)
            if front.sum() < 2:
                continue
            projected[name] = (cam.project(X[front]) + off, X[front])

    lines, doubts, worst = [], [], 0.0
    mine = [t for t in traces if t.get('view') == view]
    for t in mine:
        pts = np.asarray(t.get('points', []), float)
        if pts.ndim != 2 or pts.shape[0] < 2 or pts.shape[1] != 2:
            raise BadInput('trace %r in view %r needs two or more [u, v] points' % (t.get('name'), view))
        closed = bool(t.get('closed'))
        lines.append((pts, MAGENTA, t['name'], closed, True))
        for d in sorted(t.get('doubt', []), key=lambda d: d['why'] not in ('rival', 'weak')):   # red goes on top
            if len(d.get('points', [])) > 1:
                colour = VIOLET if d['why'] in ('rival', 'weak') else RED
                doubts.append((np.asarray(d['points'], float), colour, '', False, False))
        rec = {'points': len(pts), 'note': t.get('note', '')}
        if t.get('doubt'):
            rec['doubt'] = sorted({d['why'] for d in t['doubt']})
        cname = t.get('curve')
        if cname and cname in projected:
            uvc, Xc = projected[cname]
            dense = densify(uvc, step=0.5)
            tree = cKDTree(dense)
            samp = densify(pts, closed, step=2.0)
            dist, idx = tree.query(samp)
            # millimetres: scale each distance by the scale at the nearest model point
            ucv_tree = cKDTree(uvc)
            _, j = ucv_tree.query(dense[idx])
            mm = dist * cam.mm_per_px(Xc[j])
            rec.update(curve=cname, median_px=round(float(np.median(dist)), 2),
                       p95_px=round(float(np.percentile(dist, 95)), 2), max_px=round(float(dist.max()), 2),
                       median_mm=round(float(np.median(mm)), 1), p95_mm=round(float(np.percentile(mm, 95)), 1),
                       worst_at=[round(float(c), 1) for c in samp[int(np.argmax(dist))]])
            worst = max(worst, rec['p95_px'])
        elif cname:
            rec.update(curve=cname, note=(rec['note'] + ' [no such model curve given]').strip())
        report['traces'][t['name']] = rec

    mpath = os.path.join(project, 'refs', 'masks', view + '.png')
    edge = None
    if os.path.isfile(mpath):
        m = np.asarray(open_image(mpath, 'mask').convert('L')) > 127
        edge = mask_boundary(m)

    full_marks = {'lines': list(lines) + doubts, 'points': points}
    full_marks['lines'] += [(uvc, ORANGE, name, False, False) for name, (uvc, _) in projected.items()]

    pic = base.copy()
    if edge is not None:
        a = np.asarray(pic).copy()
        h, w = edge.shape
        u0, v0 = int(off[0]), int(off[1])
        sub = a[v0:v0 + h, u0:u0 + w]
        sub[edge[:sub.shape[0], :sub.shape[1]]] = GREEN
        pic = Image.fromarray(a)
        base_for_crops_mask = pic.copy()
    else:
        base_for_crops_mask = None
    width = max(1, round(max(base.size) / 1600))
    draw_marks(pic, 1, (0, 0), full_marks, width)
    if entry.get('crop'):
        pic = pic.crop(tuple(int(c) for c in entry['crop']))
    os.makedirs(outdir, exist_ok=True)
    pic.save(os.path.join(outdir, view + '-overlay.jpg'), quality=93)

    tiles = []
    for name, click, proj in points:
        err = report['landmarks'].get(name)
        title = 'landmark %s' % name + ('  reprojection %.1f px / %.1f mm' % (err['px'], err['mm']) if err else '')
        tiles.append(crop_pair(base, click, tile, zoom, full_marks, title))
    for pts, _, name, closed, _ in lines:
        dense = densify(pts, closed, step=1.0)
        n = max(1, int(np.ceil(len(dense) / (tile * 0.85))))
        for i in range(n):
            c = dense[min(len(dense) - 1, int((i + 0.5) * len(dense) / n))]
            tiles.append(crop_pair(base, c, tile, zoom, full_marks, 'trace %s  %d/%d' % (name, i + 1, n)))
    if base_for_crops_mask is not None:
        ys, xs = np.nonzero(edge)
        if len(xs):
            order = np.argsort(np.arctan2(ys - ys.mean(), xs - xs.mean()))
            for k in range(12):
                i = order[int((k + 0.5) * len(order) / 12)]
                c = (xs[i] + off[0], ys[i] + off[1])
                t = crop_pair(base, c, tile, zoom, {'lines': [], 'points': []}, 'mask edge sample %d/12' % (k + 1))
                over = base_for_crops_mask.crop((int(c[0] - tile / 2), int(c[1] - tile / 2),
                                                 int(c[0] - tile / 2) + tile, int(c[1] - tile / 2) + tile))
                t.paste(over.resize((tile * zoom, tile * zoom), Image.NEAREST), (tile * zoom + 6, 22))
                tiles.append(t)
    # keep each sheet small enough to be looked at without downscaling the crops away
    per = 8
    names = []
    for k in range(0, len(tiles), per):
        s = sheet(tiles[k:k + per])
        fn = '%s-crops-%02d.jpg' % (view, k // per + 1)
        s.save(os.path.join(outdir, fn), quality=92)
        names.append(fn)
    report['crop_sheets'] = names
    save_json(os.path.join(outdir, view + '-trace.json'), report)
    print('%-18s %2d landmarks  %2d traces  %2d crop sheets%s' % (
        view, len(points), len(mine), len(names), ('  worst trace-to-curve p95 %.1f px' % worst) if worst else ''))
    return worst


def main(argv):
    ap = ArgParser(usage_line=USAGE)
    ap.add_argument('--project', default=os.path.dirname(TOOLS))
    ap.add_argument('--view', required=True)
    ap.add_argument('--out')
    ap.add_argument('--curves', nargs='*', default=[])
    ap.add_argument('--max-px', type=float)
    ap.add_argument('--zoom', type=int, default=4)
    ap.add_argument('--tile', type=int, default=120)
    a = ap.parse(argv)
    project = os.path.abspath(a.project)
    lm = load_json(os.path.join(project, 'data', 'landmarks.json'), 'landmarks.json')
    cpath = os.path.join(project, 'data', 'cameras.json')
    cams = load_json(cpath, 'cameras.json') if os.path.isfile(cpath) else None
    tpath = os.path.join(project, 'data', 'traces.json')
    traces = load_json(tpath, 'traces.json').get('traces', []) if os.path.isfile(tpath) else []
    curves = {}
    for c in a.curves:
        curves.update(load_json(c, 'curves file').get('curves', {}))
    views = [e for e in lm if a.view in ('all', e['view'])]
    if not views:
        raise BadInput('view %r is not in landmarks.json' % a.view)
    known = {e['view'] for e in lm}
    for t in traces:
        if t.get('view') not in known:
            raise BadInput('trace %r names view %r, which is not in landmarks.json' % (t.get('name'), t.get('view')))
    outdir = a.out or os.path.join(project, 'evidence', 'traces')
    worst = max(one_view(project, e, cams, traces, curves, outdir, a.zoom, a.tile) for e in views)
    return EXIT_GATE if a.max_px is not None and worst > a.max_px else EXIT_OK


if __name__ == '__main__':
    run(main)
