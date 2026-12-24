"""Which picture of the film needs which drawn layers. Used by gaps.py and night.py.
folder in out/<film>: first and last picture at 30 a second. <place>_back and <place>_front are the two halves of a place that has a smaller one in its middle; ship = the last part of the room, drawn without the cabin's girl."""
import pathlib
NEED = dict(sky=(810, 1295), core_back=(104, 167), core_front=(104, 167), core=(168, 341), field_back=(282, 341), field_front=(282, 341), field=(342, 503), room=(450, 1016),
            ring_back=(828, 1013), ring_front=(900, 1013), ring=(1014, 1109), star_back=(1020, 1109), star_front=(1020, 1109), star=(1110, 1289), cloud_back=(1098, 1217), cloud_front=(1098, 1217), cloud=(1218, 1355),
            galaxy_back=(1260, 1367), galaxy_front=(1260, 1367), galaxy=(1368, 1541), web_back=(1458, 1541), web_front=(1458, 1541), web=(1542, 1643), foam=(1638, 1831), nest_back=(1771, 1847), nest_front=(1771, 1847), nest=(1848, 1913))
LOOP = 1728                                                              # pictures in one round at 30 a second

def frames(folder, fps=30):
    p, q = NEED[folder]; at = lambda x: -(-x * fps // 30); return range(at(p), at(q + 1))      # any fps, 10 for a quick look
def there(d, folder):
    d = pathlib.Path(d) / folder; return {int(f.stem) for f in d.glob("*.exr") if f.stem.isdigit() and f.stat().st_size > 1000} if d.is_dir() else set()
def runs(v):
    """[1, 2, 3, 7] -> [[1, 3], [7, 7]]"""
    r = []
    for x in sorted(v):
        if r and x == r[-1][1] + 1: r[-1][1] = x
        else: r.append([x, x])
    return r
def words(v): return " ".join(f"{p}-{q}" if p != q else str(p) for p, q in runs(v))
def layers(f, fps=30):
    """the layers that film picture f (0 to 1727 at 30 a second) is made of: [(folder, its picture)]"""
    return [(n, g) for n in NEED for g in (f, f + LOOP * fps // 30) if g in frames(n, fps)]
