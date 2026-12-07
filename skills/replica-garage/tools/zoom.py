"""Magnify parts of a picture with a labelled pixel grid, to read or check coordinates exactly.

usage: python tools/zoom.py <picture> <out.jpg> u,v [u,v ...] [--size 160] [--scale 6] [--grid 20] [--mark]
                            [--lift] [--traces FILE --view NAME [--line NAME,NAME]]

Each u,v (whole-file pixels) gives one tile centred there, `size` pixels square, magnified `scale` times. Grid lines
every `grid` pixels are labelled with their whole-file coordinate. --mark draws an open cross at u,v itself.
--lift brightens dark places. --traces puts beside each tile the same pixels with that view's traces drawn.
Several tiles are laid out in rows of three, or two when traces are drawn.
"""
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import ArgParser, BadInput, EXIT_OK, font, load_json, open_image, run  # noqa: E402

USAGE = ('python tools/zoom.py <picture> <out.jpg> u,v [u,v ...] [--size 160] [--scale 6] [--grid 20] [--mark] '
         '[--lift] [--traces FILE --view NAME [--line NAME,NAME]]')


def main(argv):
    ap = ArgParser(usage_line=USAGE)
    ap.add_argument('picture')
    ap.add_argument('out')
    ap.add_argument('points', nargs='+')
    ap.add_argument('--size', type=int, default=160)
    ap.add_argument('--scale', type=float, default=6)
    ap.add_argument('--grid', type=int, default=20)
    ap.add_argument('--mark', action='store_true')
    ap.add_argument('--lift', action='store_true')
    ap.add_argument('--traces')
    ap.add_argument('--view')
    ap.add_argument('--line', default='')
    a = ap.parse(argv)
    im = open_image(a.picture).convert('RGB')
    if a.lift:
        im = im.point([int(round(255 * (i / 255.0) ** 0.5)) for i in range(256)] * 3)
    drawn = []
    if a.traces:
        if not a.view:
            raise BadInput('--traces needs --view')
        only = {n for n in a.line.split(',') if n}
        drawn = [t for t in load_json(a.traces, 'traces.json').get('traces', [])
                 if t.get('view') == a.view and (not only or t.get('name') in only)]
        if not drawn:
            raise BadInput('no such trace of view %r in %s' % (a.view, a.traces))
    tiles = []
    for text in a.points:
        try:
            u, v = [float(c) for c in text.split(',')]
        except ValueError:
            raise BadInput('point %r is not u,v' % text)
        u0, v0 = int(round(u - a.size / 2)), int(round(v - a.size / 2))
        side = int(round(a.size * a.scale))
        resample = Image.NEAREST if a.scale >= 8 else Image.LANCZOS
        t = im.crop((u0, v0, u0 + a.size, v0 + a.size)).resize((side, side), resample)
        over = None
        if drawn:
            over = t.copy()
            o = ImageDraw.Draw(over)
            for tr in drawn:
                pts = tr['points'] + (tr['points'][:1] if tr.get('closed') else [])
                o.line([((x - u0 + 0.5) * a.scale, (y - v0 + 0.5) * a.scale) for x, y in pts],
                       fill=(255, 0, 220), width=1)
        d = ImageDraw.Draw(t)
        f = font(13)
        first_u = (u0 // a.grid + 1) * a.grid
        first_v = (v0 // a.grid + 1) * a.grid
        for gu in range(first_u, u0 + a.size, a.grid):
            x = (gu - u0 + 0.5) * a.scale
            d.line([(x, 0), (x, side)], fill=(0, 200, 255), width=1)
            d.text((x + 2, 2), str(gu), fill=(255, 255, 255), font=f, stroke_width=2, stroke_fill=(0, 0, 0))
        for gv in range(first_v, v0 + a.size, a.grid):
            y = (gv - v0 + 0.5) * a.scale
            d.line([(0, y), (side, y)], fill=(0, 200, 255), width=1)
            d.text((2, y + 2), str(gv), fill=(255, 255, 255), font=f, stroke_width=2, stroke_fill=(0, 0, 0))
        if a.mark:
            x, y = (u - u0 + 0.5) * a.scale, (v - v0 + 0.5) * a.scale
            for p, q in (((x - 30, y), (x - 6, y)), ((x + 6, y), (x + 30, y)), ((x, y - 30), (x, y - 6)),
                         ((x, y + 6), (x, y + 30))):
                d.line([p, q], fill=(0, 0, 0), width=3)
                d.line([p, q], fill=(255, 230, 0), width=1)
        lab = Image.new('RGB', (side if over is None else 2 * side + 4, side + 20), (20, 20, 20))
        lab.paste(t, (0, 20))
        if over is not None:
            lab.paste(over, (side + 4, 20))
        ImageDraw.Draw(lab).text((4, 2), '%s  centre %s' % (os.path.basename(a.picture), text),
                                 fill=(255, 255, 255), font=f)
        tiles.append(lab)
    cols = min(2 if drawn else 3, len(tiles))
    w, h = tiles[0].size
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * w + 6 * (cols - 1), rows * h + 6 * (rows - 1)), (90, 90, 90))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % cols) * (w + 6), (i // cols) * (h + 6)))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    sheet.save(a.out, quality=92)
    print(os.path.abspath(a.out))
    return EXIT_OK


if __name__ == '__main__':
    run(main)
