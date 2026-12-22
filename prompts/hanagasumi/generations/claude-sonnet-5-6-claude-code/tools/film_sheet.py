"""Film maker's contact sheets: python tools/film_sheet.py out.jpg cols tile_width file [file ...]
Each tile is labelled with its file name (for review only; nothing is ever drawn on the film)."""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

out, cols, tile, *files = sys.argv[1:]
cols, tile = int(cols), int(tile)
first = Image.open(files[0])
height = round(tile * first.height / first.width)
rows = (len(files) + cols - 1) // cols
sheet = Image.new('RGB', (cols * tile, rows * height), (20, 14, 22))
draw = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype('arial.ttf', max(13, tile // 34))
except OSError:
    font = ImageFont.load_default()
for i, name in enumerate(files):
    picture = Image.open(name).convert('RGB').resize((tile, height), Image.LANCZOS)
    x, y = (i % cols) * tile, (i // cols) * height
    sheet.paste(picture, (x, y))
    label = os.path.splitext(os.path.basename(name))[0]
    draw.rectangle([x, y, x + draw.textlength(label, font=font) + 8, y + font.size + 8], fill=(0, 0, 0))
    draw.text((x + 4, y + 3), label, fill=(255, 230, 200), font=font)
sheet.save(out, quality=90)
print(out, sheet.size)
