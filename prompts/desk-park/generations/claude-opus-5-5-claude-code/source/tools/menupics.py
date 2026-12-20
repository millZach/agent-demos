"""Packs what menushots.mjs took into the game's menu pictures. usage: python menupics.py <shots-dir> <assets/menu dir>"""
import sys, os
from PIL import Image
src, dst = sys.argv[1:3]
os.makedirs(dst, exist_ok=True)
for k in "ABC":
    d = Image.open(f"{src}/deck_{k}.png"); d.save(f"{dst}/deck_{k}.webp", quality=88, method=6)
    p = f"{src}/look_{k}.png"
    if os.path.exists(p):
        Image.open(p).convert("RGB").resize((1000, 1000), Image.LANCZOS).save(f"{dst}/look_{k}.webp", quality=84, method=6)
for f in sorted(os.listdir(dst)): print(f, os.path.getsize(f"{dst}/{f}") // 1024, "KB")
