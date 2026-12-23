"""Part `eye`, film time 48.5 to 58.7 s: the great eye, inside the cup, the rush of gold. See NOTES.md."""
import math, os, sys
for p in ("/root/work/wideopen/src", "/root/work/wideopen/eye", "/root/work/wideopen"):
    if p not in sys.path:
        sys.path.insert(0, p)
import numpy as np
import bpy
import clock, eyes, look
import path as way

A_END, B_END = way.JUMP1, way.JUMP2      # s


def build(q="final"):
    """Nothing heavy yet: each stretch is loaded by animate() when its frames are asked for, so a job only holds what it shows."""
    s = bpy.context.scene; w = bpy.data.worlds.new("eye_night"); s.world = w; w.node_tree.nodes["Background"].inputs[1].default_value = 0.0
    return dict(q=q, cam=look.camera(), parts={}, mine={}, night=w)


def _mine(S, who, make):
    """All objects that `make` brings into the scene belong to `who`: show() needs to know."""
    have = {o.name_full for o in bpy.data.objects}; r = make(); S["mine"].setdefault(who, []).extend(o for o in bpy.data.objects if o.name_full not in have and not o.hide_render); return r


def show(S, f):
    """A picture sees only what its own time needs, whatever else this run has built: the great eye, the cup and the hall stood in one world before, shaded each other and lent each other their sky, so a picture
    depended on the other frames of its run. The conditions are the ones by which animate() builds for this one frame."""
    s, t, lo, hi = bpy.context.scene, f / 60, math.floor(f), math.ceil(f); now = {"great" if t < A_END else "cup" if t < B_END else "pour"}
    for who, yes in (("gold", lo < 3008), ("veil", (hi + 1) / 60 > 56.38 and (lo - 1) / 60 < 57.54), ("lastgold", hi >= 3498)):
        if yes:
            now.add(who)
    for who, objs in S["mine"].items():
        for o in objs:
            if o.hide_render == (who in now):
                o.hide_render = who not in now
    w = S.get("sky") if "cup" in now else S["night"]
    if w and s.world != w:
        s.world = w


def animate(S, f0, f1):
    q = S["q"]; t0, t1 = (f0 - 1) / 60, (f1 + 1) / 60
    if t0 < A_END:
        import great
        S["parts"].setdefault("great", None) or S["parts"].__setitem__("great", _mine(S, "great", lambda: great.build(q))); great.animate(S["parts"]["great"], f0, min(f1, int(A_END * 60) + 1))
    if t1 > A_END and t0 < B_END:
        import cup
        S["parts"].setdefault("cup", None) or (S["parts"].__setitem__("cup", _mine(S, "cup", lambda: cup.build(q))), S.__setitem__("sky", bpy.context.scene.world)); cup.animate(S["parts"]["cup"], max(f0, int(A_END * 60)), min(f1, int(B_END * 60) + 1))
    if t1 > B_END:
        import pour
        S["parts"].setdefault("pour", None) or S["parts"].__setitem__("pour", _mine(S, "pour", lambda: pour.build(q))); pour.animate(S["parts"]["pour"], max(f0, int(B_END * 60)), f1)
    if f0 < 3008 and not S.get("gold"):                                       # out of the liquid gold of world 7: their own veil opens like an eye on ours, slowly (frames 2944 to 3006; the lead, 18:20: it was .45 s, now .9)
        import parts
        S["gold"] = _mine(S, "gold", lambda: parts.get("worlds2").veil(S["cam"], last=3006))
    if t1 > 56.38 and t0 < 57.54:
        import veil
        S.get("veil") or S.__setitem__("veil", _mine(S, "veil", veil.build)); veil.animate(f0, f1)
    if f1 >= 3498 and not S.get("lastgold"):                                  # and into the same gold at the end: everything from frame 3512 on, the room goes on from it at 3516
        import lastgold
        S["lastgold"] = _mine(S, "lastgold", lambda: lastgold.build(S["cam"]))
    way.key(S["cam"], f0, f1)


def update(S, f):
    show(S, f)
    for n in ("cup", "pour"):
        if S["parts"].get(n) is not None and hasattr(sys.modules[n], "update"):
            sys.modules[n].update(S["parts"][n], f)
