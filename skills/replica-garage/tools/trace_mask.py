"""Make a view's silhouette mask from its hand-traced outline (for photos with busy backgrounds).

usage: python tools/trace_mask.py [--project DIR] [--view NAME]

For each view that has a closed trace named "silhouette" in data/traces.json (any further closed traces named
"silhouette-hole*" are cut out of it), writes refs/masks/<view>.png: white inside, black outside, the size of the
view's picture. Check it with tools/trace_overlay.py, which draws the mask edge back over the photo.
"""
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import ArgParser, BadInput, EXIT_OK, load_json, open_image, run  # noqa: E402

USAGE = 'python tools/trace_mask.py [--project DIR] [--view NAME]'
TOOLS = os.path.dirname(os.path.abspath(__file__))
SS = 4


def main(argv):
    ap = ArgParser(usage_line=USAGE)
    ap.add_argument('--project', default=os.path.dirname(TOOLS))
    ap.add_argument('--view')
    a = ap.parse(argv)
    project = os.path.abspath(a.project)
    lm = load_json(os.path.join(project, 'data', 'landmarks.json'), 'landmarks.json')
    traces = load_json(os.path.join(project, 'data', 'traces.json'), 'traces.json')['traces']
    made = 0
    for e in lm:
        view = e['view']
        if a.view and view != a.view:
            continue
        outer = [t for t in traces if t['view'] == view and t['name'] == 'silhouette']
        if not outer:
            continue
        if len(outer) > 1 or len(outer[0]['points']) < 8:
            raise BadInput('view %r needs exactly one silhouette trace of 8 or more points' % view)
        W, H = open_image(os.path.join(project, e['file'])).size
        u0, v0, u1, v1 = [int(round(c)) for c in (e.get('crop') or [0, 0, W, H])]
        w, h = u1 - u0, v1 - v0
        m = Image.new('L', (w * SS, h * SS), 0)
        d = ImageDraw.Draw(m)

        def poly(t):
            return [((u - u0 + 0.5) * SS, (v - v0 + 0.5) * SS) for u, v in t['points']]

        d.polygon(poly(outer[0]), fill=255)
        for t in traces:
            if t['view'] == view and t['name'].startswith('silhouette-hole'):
                d.polygon(poly(t), fill=0)
        os.makedirs(os.path.join(project, 'refs', 'masks'), exist_ok=True)
        m.resize((w, h), Image.BOX).point(lambda x: 255 if x > 127 else 0).save(
            os.path.join(project, 'refs', 'masks', view + '.png'))
        print('mask', view, w, 'x', h)
        made += 1
    if not made:
        raise BadInput('no view with a "silhouette" trace')
    return EXIT_OK


if __name__ == '__main__':
    run(main)
