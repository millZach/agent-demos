import blue

KINDS = dict(floor=dict(flow=(0, 1, 0), size=.014, motif=.42, ground=.12), post=dict(flow=(0, 0, 1), size=.012, motif=.30, ground=.10), mat=dict(flow=(0, 1, 0), size=.008, motif=.24, ground=.30, metal=.30), cloth=dict(flow=(0, 0, 1), size=.004, motif=.17, ground=.80, metal=.08, relief=.5, reach=0.0, after=.25, gaps=.4),
             hand=dict(flow=(0, 1, 0), size=.00165, motif=.060, reach=0.0, most=1.0, ground=.18, metal=.34, relief=.75, lines=.22, gaps=.85, until=12.9, after=0.0), face=dict(flow=(0, 0, 1), size=.004, motif=.09, reach=0.0, most=.55, ground=.5, metal=.2, relief=.3, edge=1.0, until=12.4, after=0.0),
             man=dict(flow=(0, 0, 1), size=.004, motif=.19, ground=.64, metal=.12, relief=.6, reach=0.0, after=.58, gaps=.3, scheme=1.0),      # the stranger: deep blue, turquoise and gold on his pale blue
             cup=dict(flow=(0, 0, 1), size=.004, motif=.05, ground=.1), iris=dict())
# by material first, then by object
# garments before "face": his clothes are called face_man_shirt, and faces are plain after 14 s
WORDS = [("man", ("face_man_shirt", "face_man_trousers", "face_man_blanket", "face_man_sleeve")), ("cloth", ("shirt", "trouser", "blanket", "sleeve", "tunic", "people_top", "cushion")), ("iris", ("rafter", "leaf", "maloca_cord", "thatch", "roof")), ("floor", ("plank", "floor", "board", "deck")), ("post", ("post", "bark", "pillar", "beam", "trunk")), ("mat", ("straw", "mat ", "mats", "wicker", "rug")), ("cup", ("hands_wood", "cup")), ("face", ("people_skin", "face", "head", "skin_him")),
         ("cloth", ("cloth", "linen", "shirt", "blanket", "skirt", "trouser", "lap", "shawl", "sleeve", "hammock", "blouse", "wool", "wrap")), ("hand", ("skin_us", "hand", "arm"))]


PLAIN = ("brew", "glass", "eye", "iris", "cornea", "sclera", "pupil", "flame", "ember", "candle", "teeth", "tooth", "tongue", "gum", "water", "sky", "thread", "cotton", "bubble", "curl", "wax", "brass", "iron", "steel", "cap", "clay", "bowl", "petal", "green", "moss", "wick", "leather", "sole", "nail", "lash", "brow", "hair", "glow", "lamp", "light")


def plain(m):
    """What must stay as it is: the brew, glass, eyes, flames, teeth, nails, hair, the red thread; anything clear or shining by itself."""
    n = m.name.lower().replace("eyebrow", "brow")
    if any(w in n for w in PLAIN):
        return True
    for p in m.node_tree.nodes if m.node_tree else []:
        if p.type == "BSDF_PRINCIPLED" and (p.inputs["Transmission Weight"].default_value > .5 or (p.inputs["Emission Strength"].default_value > 0 and not p.inputs["Emission Strength"].is_linked and max(p.inputs["Emission Color"].default_value[:3]) > 0)):
            return True
    return False


def guess(*names):
    for n in names:
        n = n.lower() + " "
        for k, w in WORDS:
            if any(x in n for x in w):
                return k
    return None


def infect(objects, kind=None, **more):
    n, left, did = 0, set(), {}
    for o in objects:
        if not hasattr(o, "material_slots") or o.name.startswith("air "):
            continue
        for s in o.material_slots:
            m = s.material
            if not m or m.get("air_infected"):
                continue
            k = kind or guess(m.name) or guess(o.name)
            if k is None or (k not in ("mat",) and "wicker" not in m.name and plain(m)):
                left.add(m.name); continue
            if k == "iris":
                ok = blue.infect_roof(m, 1.0 if "rafter" in m.name else .35 if "cord" in m.name else 0.0)
            else:
                a = dict(size=.012, motif=.42, relief=1.0, hold=0.0, most=1.0, where="world", reach=1.0, flow=(0, 1, 0), ground=0.0, metal=.5, edge=0.0, until=99.0, after=.5, lines=1.0, gaps=.25); a.update(KINDS[k])
                if "rest" in o.data.attributes:
                    a["where"] = "rest"
                a.update(more); ok = blue.infect_material(m, **a)
            if ok:
                n += 1; did.setdefault(k, []).append(m.name)
    print(f"air: {n} materials infected: {did}; left plain: {sorted(left)}"); return n
