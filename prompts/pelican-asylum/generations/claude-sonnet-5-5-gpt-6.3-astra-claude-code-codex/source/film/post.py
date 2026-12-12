"""The film's frames to MP4: the 2D opening and its tab, the eye dissolve, the typed prompt, the title, and the
whiteout into the page again.

    python3 film/post.py --frames film/frames --out film/out/pelican-asylum.mp4
        [--open film/opening]      the 2D layers of capture.mjs
        [--blink 0.0]              a white blink on top of the rendered strike (0.7 is the grey-box's)
        [--audio mix.wav] [--crf 17]
        [--check]                  only list what is missing
Needs Pillow and ffmpeg. Positions and sizes are the grey-box's (previz/post.py, previz/flat.py), laid out
on 960x540 and scaled to the frames.
"""
import argparse
import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage  # noqa: E402
from stage import shots, smooth  # noqa: E402

T = shots.T
OPEN = Path(__file__).resolve().parent / 'opening'


def ramp(a, b, x):
    return min(1.0, max(0.0, (x - a) / (b - a)))


_fonts = {}


def font(name, size):
    key = (name, size)
    if key not in _fonts:
        windows = dict(zip(('LiberationSans-Regular.ttf', 'LiberationSans-Bold.ttf', 'LiberationSerif-Bold.ttf',
                            'LiberationSerif-Italic.ttf'), ('arial.ttf', 'arialbd.ttf', 'timesbd.ttf', 'timesi.ttf')))
        for path in ('/usr/share/fonts/liberation/' + name, '/usr/share/fonts/truetype/liberation/' + name,
                     '/usr/share/fonts/truetype/liberation2/' + name, 'C:/Windows/Fonts/' + windows[name]):
            if Path(path).exists():
                _fonts[key] = ImageFont.truetype(path, size)
                break
        else:
            sys.exit('no font %s: install fonts-liberation' % name)
    return _fonts[key]


def fade(layer, alpha):
    if alpha < 1:
        layer.putalpha(layer.getchannel('A').point(lambda a: int(a * alpha)))
    return layer


def over(img, layer):
    return Image.alpha_composite(img.convert('RGBA'), layer).convert('RGB')


# ---------------------------------------------------------------- the tab (previz/flat.Screen)

# the page plane: 5.6 m by 3.15 m about the middle of the frame, x right, z up
PAGE_W = shots.PAGE_CAMERA_BACK * 36 / 45
CLOSE = (-1.58, 1.46)
ARROW = ((0, 0), (0, -0.24), (0.06, -0.19), (0.10, -0.28), (0.15, -0.26), (0.11, -0.17), (0.18, -0.17))


def chrome(size, t):
    """The browser's tab strip on transparency, drawn at twice the size and scaled down."""
    w, h = size[0] * 2, size[1] * 2
    k = w / PAGE_W
    layer = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    def at(x, z):
        return (w / 2 + x * k, h / 2 - z * k)

    def circle(x, z, r, fill):
        d.ellipse((*at(x - r, z + r), *at(x + r, z - r)), fill=fill)

    d.rectangle((0, 0, w, at(0, 1.34)[1]), fill=(228, 231, 236, 255))
    d.rounded_rectangle((*at(-2.72, 1.56), *at(-1.42, 1.30)), radius=0.07 * k, fill=(251, 251, 249, 255))
    circle(-2.60, 1.45, 0.045, (255, 143, 44, 255))
    d.text(at(-2.50, 1.45), 'pelican.svg', font=font('LiberationSans-Regular.ttf', int(0.115 * k)),
           fill=(50, 58, 71, 255), anchor='lm')
    cx, cz = CLOSE
    if t > T['tab_close'] - 0.3:
        circle(cx, cz, 0.075, (232, 72, 61, 255))
    width = max(2, int(0.014 * k))
    for dz in (0.032, -0.032):
        d.line((*at(cx - 0.032, cz - dz), *at(cx + 0.032, cz + dz)), fill=(50, 58, 71, 255), width=width)
    return layer.resize(size, Image.LANCZOS)


def cursor(img, t):
    if not T['cursor_start'] - 0.2 < t < T['tab_close'] + 0.18:
        return img
    k = smooth(T['cursor_start'], T['tab_close'] - 0.08, t)
    x = 1.2 + (CLOSE[0] - 1.2) * k
    z = -0.8 + (CLOSE[1] + 0.8) * k + math.sin(k * math.pi) * 0.25
    size = 0.85 if t >= T['tab_close'] else 1.0
    w, h = img.width * 2, img.height * 2
    m = w / PAGE_W
    layer = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    pts = [(w / 2 + (x + px * size) * m, h / 2 - (z + pz * size) * m) for px, pz in ARROW]
    d.polygon(pts, fill=(16, 20, 28, 255))
    d.line(pts + pts[:2], fill=(255, 255, 255, 255), width=max(2, int(0.013 * m)), joint='curve')
    return over(img, layer.resize(img.size, Image.LANCZOS))


def load(path, size, mode='RGB'):
    if not path.exists():
        sys.exit('missing %s' % path)
    img = Image.open(path).convert(mode)
    return img if img.size == size else img.resize(size, Image.LANCZOS)


def page(open_dir, f, t, size, kind):
    """The drawing in its tab."""
    img = load(open_dir / ('%s_%04d.png' % (kind, f)), size, 'RGBA')
    return Image.alpha_composite(img, chrome(size, t))


def shut(img, layer, t):
    """The tab closes into its X and takes the cartoon world with it."""
    k = 1 - smooth(T['tab_close'] + 0.05, T['page_gone'], t)
    if k <= 1e-3:
        return img
    w, h = img.size
    m = w / PAGE_W
    cx, cy = w / 2 + CLOSE[0] * m, h / 2 - CLOSE[1] * m
    small = layer.resize((max(1, round(w * k)), max(1, round(h * k))), Image.LANCZOS)
    full = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    full.paste(small, (round(cx - cx * k), round(cy - cy * k)))
    return over(img, full)


# ---------------------------------------------------------------- over the 3D film

def prompt_box(img, t):
    """The same prompt, typed again."""
    alpha = ramp(T['typing_start'], T['typing_start'] + 0.35, t) * (1 - ramp(T['prompt_send'] + 0.2,
                                                                             T['prompt_send'] + 0.6, t))
    if alpha <= 0:
        return img
    s = img.width / 960 * 2                                  # drawn at twice the size for clean edges
    big = (img.width * 2, img.height * 2)
    layer = Image.new('RGBA', big, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    def p(*v):
        return tuple(x * s for x in v)

    d.rounded_rectangle(p(190, 462, 770, 510), radius=24 * s, fill=(255, 255, 255, 238))
    f = font('LiberationSans-Regular.ttf', int(21 * s))
    text = shots.PROMPT[:sum(1 for k in shots.TYPING if k <= t)]
    d.text(p(216, 486), text, font=f, fill=(26, 33, 48, 255), anchor='lm')
    if t < T['prompt_send'] and (t * 2.2) % 1 < 0.6:
        x = 216 * s + d.textlength(text, font=f) + 2 * s
        d.line((x, 474 * s, x, 498 * s), fill=(26, 33, 48, 255), width=int(2 * s))
    pressed = T['prompt_send'] <= t
    r = 15 if pressed else 17
    d.ellipse(p(745 - r, 486 - r, 745 + r, 486 + r), fill=(47, 140, 255, 255) if pressed else (31, 42, 58, 255))
    d.line(p(745, 494, 745, 479), fill=(255, 255, 255, 255), width=int(3 * s))
    d.line(p(738, 485, 745, 478, 752, 485), fill=(255, 255, 255, 255), width=int(3 * s), joint='curve')
    return over(img, fade(layer.resize(img.size, Image.LANCZOS), alpha))


def lightning(img, t, blink):
    at = T['transform']
    if not blink or not at - 0.09 <= t < at + 0.3:
        return img
    k = ramp(at - 0.09, at, t) if t < at else math.exp(-(t - at) * 18)
    return Image.blend(img, Image.new('RGB', img.size, (240, 246, 255)), blink * k)


def title(img, t):
    """The words sit above and below the falling card, which stays visible. Set straight on the picture: each
    line carries its own soft pool of shade and a close shadow, with no band or box. Gone with the whiteout."""
    a = ramp(T['title'], T['title'] + 0.6, t) if t < T['loop'] else 0.0
    if a <= 0:
        return img
    w, h = img.size
    s = w / 960
    img = Image.blend(img, Image.new('RGB', img.size, (0, 0, 0)), 0.3 * a)
    lines = (("ST. PELAGIA'S", 'LiberationSerif-Bold.ttf', 70, 82, (233, 223, 194), a),
             ('now admitting', 'LiberationSerif-Italic.ttf', 33, 479, (226, 158, 62),
              ramp(T['title'] + 0.35, T['title'] + 0.9, t)))
    for text, face, points, y, colour, alpha in lines:
        if alpha <= 0:
            continue
        f = font(face, int(points * s))

        def black(blur, gain, drop=0.0):
            """The letters as a blurred shadow, `drop` below them."""
            mask = Image.new('L', img.size, 0)
            ImageDraw.Draw(mask).text((w / 2, (y + drop) * s), text, font=f, fill=255, anchor='mm',
                                      stroke_width=max(1, round(s)), stroke_fill=255)
            mask = mask.filter(ImageFilter.GaussianBlur(blur * s))
            shade = Image.new('RGBA', img.size, (0, 0, 0, 0))
            shade.putalpha(mask.point(lambda v: int(min(255, v * gain) * alpha)))
            return shade

        img = over(img, black(15.0, 2.4))                       # the pool: wide and faint at its edge
        img = over(img, black(3.5, 1.3, 1.6))                   # the shadow close under the letters
        layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).text((w / 2, y * s), text, font=f, fill=(*colour, int(255 * alpha)), anchor='mm')
        img = over(img, layer)
    return img


def whiteout(img, t):
    k = shots.whiteout(t)
    return Image.blend(img, Image.new('RGB', img.size, (244, 248, 255)), k) if k > 0 else img


def compose(f, frames, open_dir=OPEN, size=(1920, 1080), blink=0.0):
    """Frame f of the finished film. `frames` holds what build.py rendered."""
    t = f / shots.FPS
    if f < stage.FIRST_3D:
        img = page(open_dir, f, t, size, 'world').convert('RGB')
    elif f >= stage.END_3D:                                 # the page again, as the film began
        img = page(open_dir, f, 0.0, size, 'world').convert('RGB')
    else:
        img = load(frames / ('%05d.png' % f), size)
        if stage.dissolving(t):
            d0, d1 = stage.DISSOLVE
            k = ramp(d0 - 1 / shots.FPS, d1, t)
            img = Image.blend(img, load(frames / ('%05d.b.png' % f), size), k * k * (3 - 2 * k))
        if f < stage.PAGE_GONE:
            img = shut(img, page(open_dir, f, t, size, 'bare'), t)
        if f < stage.CARD_FROM + stage.FADE:
            rider = load(open_dir / ('rider_%04d.png' % f), size, 'RGBA')
            if f >= stage.CARD_FROM:
                fade(rider, (stage.CARD_FROM + stage.FADE - f) / (stage.FADE + 1))
            img = over(img, rider)
    img = cursor(img, t)
    return whiteout(title(prompt_box(lightning(img, t, blink), t), t), t)


def missing(frames, open_dir):
    plan = stage.capture_plan()
    want = [open_dir / ('%s_%04d.png' % (kind, row[0])) for kind, rows in plan.items() for row in rows]
    for f in range(stage.FIRST_3D, stage.END_3D):
        want.append(frames / ('%05d.png' % f))
        if stage.dissolving(f / shots.FPS):
            want.append(frames / ('%05d.b.png' % f))
    return [p for p in want if not (p.exists() and p.stat().st_size)]


def stills(a, frames, open_dir):
    """Single composed frames for review. A frame whose 2D layers are missing is left as it was rendered."""
    out = Path(a.stills_dir or frames)
    out.mkdir(parents=True, exist_ok=True)
    size = tuple(int(x) for x in a.res.split('x')) if a.res else (1920, 1080)
    left = []
    for item in a.stills.split(','):
        name, f = item.split(':')
        try:
            compose(int(f), frames, open_dir, size, a.blink).save(out / ('film-%s.png' % name))
            print('COMPOSED', name, flush=True)
        except SystemExit as why:
            left.append(name)
            print('NOT COMPOSED %s: %s' % (name, why), flush=True)
    if left:
        sys.exit(3)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--frames', required=True)
    p.add_argument('--out', default='')
    p.add_argument('--open', dest='open_dir', default=str(OPEN))
    p.add_argument('--blink', type=float, default=0.0)
    p.add_argument('--audio', default='')
    p.add_argument('--crf', type=int, default=17)
    p.add_argument('--check', action='store_true')
    p.add_argument('--stills', default='', help='name:frame,... composed to --stills-dir/film-<name>.png')
    p.add_argument('--stills-dir', default='')
    p.add_argument('--res', default='', help='WxH of the stills (2D-only frames have no render to take it from)')
    a = p.parse_args()
    frames, open_dir = Path(a.frames), Path(a.open_dir)
    if a.stills:
        stills(a, frames, open_dir)
        return
    gone = missing(frames, open_dir)
    if gone:
        print('%d files missing, first %s' % (len(gone), ', '.join(str(g) for g in gone[:5])))
        sys.exit(1)
    if a.check:
        print('all frames and 2D layers are there')
        return
    if not a.out:
        sys.exit('--out is needed')
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    size = Image.open(frames / ('%05d.png' % stage.FIRST_3D)).size
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % size,
           '-r', str(shots.FPS), '-i', '-']
    if a.audio:
        cmd += ['-i', a.audio, '-c:a', 'aac', '-b:a', '256k', '-shortest']
    cmd += ['-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-colorspace', 'bt709',
            '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:v', 'libx264', '-preset', 'slow', '-crf', str(a.crf),
            '-movflags', '+faststart', str(out)]
    ffmpeg = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(shots.FRAMES):
        ffmpeg.stdin.write(compose(f, frames, open_dir, size, a.blink).tobytes())
        if f % 240 == 0:
            print('frame', f, flush=True)
    ffmpeg.stdin.close()
    if ffmpeg.wait():
        sys.exit('ffmpeg failed')
    print('wrote', out)


if __name__ == '__main__':
    main()
