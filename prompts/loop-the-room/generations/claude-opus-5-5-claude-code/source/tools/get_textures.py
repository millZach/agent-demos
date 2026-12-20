"""Downloads photographed surfaces and room reflections from Poly Haven (CC0) into work/polyhaven/<name>/ and checks each file's md5.

usage: python -I tools/get_textures.py        prints what it got, what it could not find, and a picture sheet to choose from
"""
import hashlib
import io
import json
import pathlib
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageDraw

OUT = pathlib.Path(__file__).resolve().parent.parent / "work" / "polyhaven"
SURFACES = {  # name: size. several of each kind, to choose by eye
    "laminate_floor_02": "2k", "laminate_floor_03": "2k", "wood_floor": "2k", "wood_floor_worn": "2k", "herringbone_parquet": "2k",
    "oak_veneer_01": "2k", "wood_table_001": "2k", "wood_table": "2k", "plywood": "1k",
    "beige_wall_001": "1k", "painted_plaster_wall": "1k", "white_plaster_02": "1k",
    "denim_fabric": "1k", "rough_linen": "1k", "cotton_jersey": "1k", "wool_boucle": "1k", "dirty_carpet": "1k", "fabric_pattern_07": "1k",
}
ROOMS = ["lythwood_room", "hotel_room", "lebombo", "wooden_lounge", "childrens_hospital", "photo_studio_loft_hall"]
MAPS = {"Diffuse": "color", "nor_gl": "normal", "Rough": "rough", "AO": "ao"}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()


def save(item):
    path, info = item
    if not (path.exists() and hashlib.md5(path.read_bytes()).hexdigest() == info["md5"]):
        data = get(info["url"])
        if hashlib.md5(data).hexdigest() != info["md5"]:
            return f"BAD FILE {path.name}"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return None


def listing(name):
    try:
        return name, json.loads(get(f"https://api.polyhaven.com/files/{name}"))
    except urllib.error.HTTPError as e:
        return name, e.code


def main():
    jobs, missing, thumbs = [], [], []
    with ThreadPoolExecutor(6) as pool:
        for name, files in pool.map(listing, [*SURFACES, *ROOMS]):
            if not isinstance(files, dict):
                missing.append(f"{name} ({files})")
                continue
            if name in ROOMS:
                jobs.append((OUT / name / "room.hdr", files["hdri"]["1k"]["hdr"]))
            else:
                for key, short in MAPS.items():
                    if key in files:
                        jobs.append((OUT / name / f"{short}.jpg", files[key][SURFACES[name]]["jpg"]))
            thumbs.append(name)
        problems = [p for p in pool.map(save, jobs) if p]
        pics = list(pool.map(lambda n: get(f"https://cdn.polyhaven.com/asset_img/thumbs/{n}.png?width=300&height=300"), thumbs))
    sheet = Image.new("RGB", (6 * 310, -(-len(thumbs) // 6) * 340), "#222")
    for k, (name, data) in enumerate(zip(thumbs, pics)):
        im = Image.open(io.BytesIO(data)).convert("RGB")
        im.thumbnail((300, 300))
        sheet.paste(im, (k % 6 * 310 + 5, k // 6 * 340 + 5))
        ImageDraw.Draw(sheet).text((k % 6 * 310 + 8, k // 6 * 340 + 312), name, fill="white")
    sheet.save(OUT / "sheet.jpg", quality=85)
    print(len(jobs), "files,", round(sum(p.stat().st_size for p, _ in jobs if p.exists()) / 1e6, 1), "MB. not found:", missing, "problems:", problems)


main()
