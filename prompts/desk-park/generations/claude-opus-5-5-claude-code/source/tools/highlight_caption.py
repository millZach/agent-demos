"""Where to play it, for the end of the film: white condensed letters like the game's own, on a soft dark foot. Writes caption.png, 1920 x 1080 with alpha. usage: python tools/highlight_caption.py <film folder>"""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
W, H = 1920, 1080
def font(size, weight, width=87):
    f = ImageFont.truetype("bahnschrift.ttf", size); f.set_variation_by_axes([weight, width]); return f
text = Image.new("L", (W, H), 0); d = ImageDraw.Draw(text)
d.text((W / 2, 946), "Play it in your browser", 255, font(54, 600), anchor="mm"); d.text((W / 2, 1010), "millzach.github.io/agent-demos/desk-park", 255, font(38, 400), anchor="mm")
a = np.asarray(text, np.float32) / 255; soft = np.asarray(text.filter(ImageFilter.GaussianBlur(14)), np.float32) / 255
y = np.clip((np.arange(H) - 820) / 200, 0, 1); foot = (y * y * (3 - 2 * y) * 0.62)[:, None]
dark = np.clip(1 - (1 - foot) * (1 - np.clip(soft * 1.2, 0, 0.6)), 0, 1); alpha = a + dark * (1 - a)
rgb = np.where(alpha > 0, a / np.maximum(alpha, 1e-6), 0)[..., None] * np.array([253, 246, 230], np.float32) + (np.where(alpha > 0, 1 - a / np.maximum(alpha, 1e-6), 0)[..., None] * np.array([14, 16, 14], np.float32))
Image.fromarray(np.dstack([rgb, alpha * 255]).round().clip(0, 255).astype(np.uint8), "RGBA").save(sys.argv[1] + "/caption.png")
