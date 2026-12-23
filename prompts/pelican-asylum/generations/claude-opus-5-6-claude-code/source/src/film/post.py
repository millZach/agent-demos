"""The film's frames to a video: the page and its tab closing, the eye dissolve, the typed prompt, the title, and the
whiteout into the page again.

    python film/post.py --frames out/preview --out out/preview.mp4 [--step 2] [--audio sound.wav] [--crf 16] [--jobs 24]
                        [--check]                            only list what is missing
                        [--stills name:frame,... --stills-dir dir]
Needs Pillow, numpy and ffmpeg. The size is that of the frames.
"""
import argparse
import subprocess
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage  # noqa: E402
from stage import shots  # noqa: E402

T = shots.T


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


def load(path):
    if not path.exists():
        raise FileNotFoundError(path)
    return Image.open(path).convert('RGB')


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


def out_of_the_window(cell, storm, t):
    """The storm opens out of the barred window in the cell door, and fills the picture."""
    a, b = np.asarray(cell.convert('RGB'), np.float32), np.asarray(storm.convert('RGB'), np.float32)
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    far = np.hypot((x / w - 0.5) * 16 / 9, y / h - 0.15) / 1.23                    # 0 at the window, 1 in the far corners
    k = (t + 0.5 / shots.FPS - shots.T['fall_2']) / (stage.LEAVE[1] - shots.T['fall_2'])
    k = np.clip(k * 1.6 - 0.6 * far + 0.10 * (1 - k), 0, 1)                         # already glimmering in the window on the first picture
    k = (k * k * (3 - 2 * k))[..., None]
    return Image.fromarray(np.uint8(a + (b - a) * k + 0.5))


def compose(f, frames):
    """Frame f of the finished film. `frames` holds the finished pictures of build.py."""
    import tab                                              # the page and its tab
    t = f / shots.FPS
    name = str(frames / ('%05d' % f))
    img = load(Path(name + '.png'))
    size = img.size
    if f < stage.TAB or f >= stage.LOOP:
        img = tab.compose(np.asarray(img), None, t, size)
    elif f < stage.PAGE_GONE:
        img = tab.compose(np.asarray(load(Path(name + '.d.png'))), np.asarray(img), t, size)
    elif t < 2.6:                                           # the pointer that did it is still there
        img = tab.compose(None, np.asarray(img), t, size)
    elif stage.dissolving(t):
        d0, d1 = stage.DISSOLVE
        k = ramp(d0, d1, t + 0.5 / shots.FPS)
        img = Image.blend(img, load(Path(name + '.b.png')), k * k * (3 - 2 * k))
    elif stage.leaving(t):
        img = out_of_the_window(load(Path(name + '.b.png')), img, t)
    if not isinstance(img, Image.Image):
        img = Image.fromarray(np.asarray(img).astype(np.uint8)[..., :3])
    return whiteout(title(prompt_box(img, t), t), t)


def _bytes(job):
    return compose(*job).tobytes()


def missing(frames, step):
    want = [frames / ('%05d%s.png' % (f, end)) for f in range(0, shots.FRAMES, step) for _, end in stage.passes(f)]
    return [p for p in want if not (p.exists() and p.stat().st_size)]


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--frames', required=True)
    p.add_argument('--out', default='')
    p.add_argument('--step', type=int, default=1)
    p.add_argument('--from', dest='first', type=int, default=0)
    p.add_argument('--to', type=int, default=shots.FRAMES)
    p.add_argument('--audio', default='')
    p.add_argument('--crf', type=int, default=16)
    p.add_argument('--preset', default='slow')
    p.add_argument('--jobs', type=int, default=24)
    p.add_argument('--check', action='store_true')
    p.add_argument('--stills', default='')
    p.add_argument('--stills-dir', default='')
    a = p.parse_args()
    frames = Path(a.frames).resolve()
    if a.stills:
        out = Path(a.stills_dir or frames)
        out.mkdir(parents=True, exist_ok=True)
        for item in a.stills.split(','):
            name, f = item.split(':')
            compose(int(f), frames).save(out / ('film-%s.png' % name))
        return
    gone = [q for q in missing(frames, a.step) if a.first <= int(q.name[:5]) < a.to]
    if gone:
        sys.exit('%d files missing, first %s' % (len(gone), ', '.join(q.name for q in gone[:8])))
    if a.check:
        return print('all frames are there')
    out = Path(a.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    todo = [(f, frames) for f in range(a.first, a.to, a.step)]
    size = load(frames / ('%05d.png' % todo[0][0])).size
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % size,
           '-r', str(shots.FPS // a.step), '-i', '-']
    if a.audio:
        cmd += ['-ss', '%.4f' % (a.first / shots.FPS), '-i', a.audio, '-c:a', 'aac', '-b:a', '320k', '-shortest']
    cmd += ['-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-colorspace', 'bt709',
            '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:v', 'libx264', '-preset', a.preset, '-crf', str(a.crf),
            '-threads', '32', '-movflags', '+faststart', str(out)]
    ffmpeg = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool(a.jobs) as pool:
        for i, raw in enumerate(pool.imap(_bytes, todo, chunksize=2)):
            ffmpeg.stdin.write(raw)
            if i % 300 == 0:
                print('frame', todo[i][0], flush=True)
    ffmpeg.stdin.close()
    if ffmpeg.wait():
        sys.exit('ffmpeg failed')
    print('wrote', out, '%.1f MB' % (out.stat().st_size / 1e6))


if __name__ == '__main__':
    main()
