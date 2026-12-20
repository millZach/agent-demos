# The cut: shots in order, words on the beat, the logo on the last chord, the band and the game's own sound.
# usage: uv run --no-project --with numpy --with opencv-python-headless --with pillow python film/edit.py <logo a|b|c|d> <address shown at the end> <out.mp4>
import json, math, os, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
logo, address, out = sys.argv[1:4]; W, H, FPS, BEAT, LEN = 1920, 1080, 60, .375, 20.0; D = 'work/film/shots'; SONG, AT = 'game/assets/music/tin_can_drag_strip.mp3', 60.563 # the band's last 20 seconds: bars of 1.5 s, the final chord 18 s in
BEATS = dict(charge=4, gap=6, loop=4, ball=4, shark=4, vac=4, rocket=4, pail=4, cat=4, books=3, hop=3, end=28 / 3); start, t = {}, 0
for k, b in BEATS.items(): start[k] = t; t += b * BEAT
NAVY, ORANGE, WHITE = (15, 24, 62), (255, 106, 16), (255, 252, 244); FONT = 'work/fonts/TitanOne-Regular.ttf'

def words(text, size, edge=.10, drop=.085, lean=0):
    """Fat toy-box lettering: white on navy with an orange step behind. Premultiplied RGBA, float."""
    f = ImageFont.truetype(FONT, size); b = f.getbbox(text); e = int(size * edge); p = e * 2 + int(size * drop) + 6; w, h = b[2] - b[0] + 2 * p, b[3] - b[1] + 2 * p; at = (p - b[0], p - b[1]); s = int(size * drop); im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for q in range(s, 0, -1): d.text((at[0] + q, at[1] + q), text, font=f, fill=ORANGE, stroke_width=e, stroke_fill=ORANGE)
    d.text(at, text, font=f, fill=WHITE, stroke_width=e, stroke_fill=NAVY); return ready(im.rotate(lean, Image.BICUBIC, expand=True))
def plain(text, size, colour=WHITE, box=None):
    f = ImageFont.truetype(FONT, size); b = f.getbbox(text); px, py = (int(size * .7), int(size * .42)) if box else (10, 10); w, h = b[2] - b[0] + 2 * px, b[3] - b[1] + 2 * py; im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if box: d.rounded_rectangle((0, 0, w - 1, h - 1), h // 2, fill=box)
    d.text((px - b[0], py - b[1]), text, font=f, fill=colour, stroke_width=0 if box else max(2, size // 16), stroke_fill=NAVY); return ready(im)
def ready(im): a = np.asarray(im).astype(np.float32) / 255; a = a.copy(); a[..., :3] *= a[..., 3:]; return a
def put(frame, im, cx, cy, scale=1.0, rot=0.0, alpha=1.0, shadow=0):
    h, w = im.shape[:2]; c, s = math.cos(rot) * scale, math.sin(rot) * scale; M = np.float32([[c, s, cx - c * w / 2 - s * h / 2], [-s, c, cy + s * w / 2 - c * h / 2]]); r = math.hypot(w, h) / 2 * scale + 4 + shadow * 3; x0, y0, x1, y1 = max(0, int(cx - r)), max(0, int(cy - r)), min(W, int(cx + r)), min(H, int(cy + r))
    if x1 <= x0 or y1 <= y0: return
    M[:, 2] -= (x0, y0); src = im if scale > .6 else cv2.GaussianBlur(im, (0, 0), .35 / scale); o = cv2.warpAffine(src, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR) * alpha; part = frame[y0:y1, x0:x1]
    if shadow: a = cv2.GaussianBlur(np.roll(o[..., 3], (shadow, shadow // 2), (0, 1)), (0, 0), shadow * .8); part *= 1 - .6 * a[..., None]
    part *= 1 - o[..., 3:]; part += o[..., :3]

# what is said, when (seconds into its shot), where, how big, how far it leans
SAY = [('charge', .0, 'SIX TOY CARS', 960, 890, 150, 3), ('gap', .0, 'ONE BIG TRACK', 960, 900, 150, -3), ('loop', .0, 'NO LANES', 1300, 890, 150, 3), ('ball', .75, 'WRECKING BALL!', 860, 900, 150, -4), ('shark', .75, 'SHARK!', 1330, 260, 190, 5), ('vac', .75, 'ROBOT VACUUM!', 960, 900, 150, -3),
       ('rocket', .0, 'ROCKETS!', 620, 250, 170, 4), ('pail', .0, 'MARBLES!', 1240, 900, 170, -4), ('cat', .75, 'CAT ATTACK!*', 700, 190, 150, 4), ('books', .75, 'HEAVY READING!', 1000, 900, 140, -3)]
SAY = [(start[s] + a, start[s] + BEATS[s] * BEAT, words(x, size, lean=lean), cx, cy) for s, a, x, cx, cy, size, lean in SAY]; small = plain('*Cat not included.', 46); HITS = [start[s] + .75 for s in ('ball', 'shark', 'vac', 'rocket', 'pail', 'cat', 'books')]
L = Image.open(f'work/logos/{logo}.png').convert('RGBA'); L = L.crop(L.getbbox()); k = min(1500 / L.width, 640 / L.height); L = ready(L.resize((int(L.width * k), int(L.height * k)), Image.LANCZOS)); END = start['end']; cy = 430; under = cy + L.shape[0] / 2; free = words('PLAY IT FREE IN YOUR BROWSER', 62, .09, .07); url = plain(address, 48, NAVY, (255, 190, 20, 255))

COLOUR = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', f'{D}/tape.wav', '-ss', str(AT), '-t', str(LEN), '-i', SONG, '-i', 'game/assets/sfx/thud_1.mp3', '-i', 'game/assets/sfx/popper_1.mp3', '-filter_complex',
    '[0:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v];[1:a]asplit=2[fx][key];[2:a]aresample=48000,volume=0.72[m];[m][key]sidechaincompress=threshold=0.16:ratio=2.5:attack=4:release=160:makeup=1[band];'
    f'[3:a]aresample=48000,adelay={int(END * 1000 - 20)}:all=1,volume=0.9[slam];[4:a]aresample=48000,adelay={int((END + 1.5) * 1000)}:all=1,volume=0.7[pop];[fx]volume=0.95[fx1];[band][fx1][slam][pop]amix=inputs=4:normalize=0:duration=longest,atrim=0:{LEN},afade=t=out:st={LEN - .25}:d=0.25,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]',
    '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-profile:v', 'high', *COLOUR, '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-t', str(LEN), out], stdin=subprocess.PIPE)
n = 0
for name in BEATS:
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f'{D}/{name}.mp4', '-vf', 'scale=in_color_matrix=bt709:in_range=tv:out_range=pc', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE); want = round((start[name] + BEATS[name] * BEAT) * FPS); last = None
    while n < min(want, round(LEN * FPS)):
        raw = dec.stdout.read(W * H * 3)
        if len(raw) == W * H * 3: last = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
        t = n / FPS; f = last.astype(np.float32) / 255
        hit = min([t - h for h in HITS if 0 <= t - h < .3], default=None)
        if hit is not None: # a hit kicks the picture
            z = 1 + .05 * math.exp(-hit * 14); a = math.exp(-hit * 12) * 10; f = cv2.warpAffine(f, np.float32([[z, 0, W / 2 * (1 - z) + a * math.sin(hit * 95)], [0, z, H / 2 * (1 - z) + a * math.cos(hit * 80)]]), (W, H), borderMode=cv2.BORDER_REFLECT)
        for a, b, im, cx, cy2 in SAY:
            if a <= t < b: u = t - a; put(f, im, cx, cy2, 1 + .45 * math.exp(-u * 26) * math.cos(u * 34), shadow=8)
        if start['cat'] + .75 <= t < start['books']: put(f, small, 960, 1010)
        if t >= END:
            u = t - END; g = min(1, u / .12); dim = cv2.resize(cv2.GaussianBlur(cv2.resize(f, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 1 + 2.2 * g), (W, H), interpolation=cv2.INTER_LINEAR); f = f * (1 - g) + dim * g * .62; s = 1.0 + 1.1 * (1 - min(1, u / .09)) ** 2 if u < .09 else 1 + .05 * math.exp(-(u - .09) * 16) * math.cos((u - .09) * 60) + .008 * u; j = 9 * math.exp(-max(0, u - .09) * 13) * (u > .09)
            put(f, L, W / 2 + j * math.sin(u * 130), cy + j * math.cos(u * 110), s, alpha=min(1, u / .04), shadow=22)
            for a, im, y in ((.75, free, under + 82), (1.5, url, under + 190)):
                if u >= a: q = u - a; put(f, im, W / 2, y, 1 + .4 * math.exp(-q * 26) * math.cos(q * 34), shadow=8)
            if u < .05: f += .35 * (1 - u / .05)
        enc.stdin.write((np.clip(f, 0, 1) * 255 + .5).astype(np.uint8).tobytes()); n += 1
    dec.stdout.close(); dec.wait()
enc.stdin.close(); enc.wait(); print(n, 'frames', os.path.getsize(out) // 1024, 'KB')
