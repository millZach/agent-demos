"""A light place to look at the film alone: bubble, giant, dark wall, stars, a plain wire. The film itself plays in room/place.py.
  tools/b light src/render.py -- skin 18 19 fps=30 size=960x540 spp=24 view=jpg every=6 [seg=1024 wire=1 colour=0 globe=new|old|net|test cut=1 (the lead's old cut_ring) clear=0 (the window's edge cuts the ring)]
LENS=30000 before it: what if the lens could zoom further than the 900 mm of path.lens_of?"""
import importlib.util, inspect, os, sys
from soap import *
import path, stage
if os.environ.get("LENS"): exec(compile(inspect.getsource(path.lens_of).replace("900", os.environ["LENS"]), "lens_of", "exec"), path.__dict__)
def _get(file, name):
    s = importlib.util.spec_from_file_location(name, f"{ROOT}/{file}"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
PLACE = "room"; BOUNCES = 16; KEEP = False; S = stage.smooth
def EXPOSURE(t): return 2.8 + 1.4 * S(t, 19.4, 21.9)
def seen(st, film, planet, ring, which):
    """the giant with the light of giant_look/look.py, the same way the room does it. which = new|old|net|test: which clouds (net: skin/near_test.py, test: skin/borrow.py or skin/like.py)"""
    if which in ("net", "test"): os.environ["NEAR"] = f"out/skin/{which}"
    look = _get(os.environ.get("LOOK", "giant_look/look.py"), "look")
    if which == "net": look.NEW.update(files=["out/skin/net/all.png"] * 2, height=None)
    if which == "test": T = "out/skin/test/"; there = lambda n: os.path.exists(f"{ROOT}/{T}{n}.png"); look.NEW.update(files=[T + "all.png"] + [f"{T}all_{k}.png" for k in range(1, 6)], wide=bpy.data.images.load(f"{ROOT}/{T}all.png").size[0], height=[f"{T}height_{k}.png" for k in (1, 2) if there(f"height_{k}")])
    q = look.room(planet, ring, st, film.film, EXPOSURE, maps={"old": look.OLD}.get(which), drift=(lambda t: 0.) if os.environ.get("DRIFT") == "0" else None)
    return q
def build(st, **kw):
    global KEEP; KEEP = st.t1 <= 19.3                                       # nothing moves but the weather: the ball stays on the card
    room, film = _get("room/place.py", "room_place"), _get(f"skin/{kw.get('film', 'film')}.py", "skin_film"); planet, ring, sun = giant(); kw.get("cut") and room.cut_ring(ring); q = kw.get("globe") and seen(st, film, planet, ring, kw["globe"]); dark_wall(); q and kw.get("clear", "1") != "0" and q.clear(lambda t: S(t, 19.45, 20.9)); st.scene.cycles.glossy_bounces = 4 if st.t1 > 19 else 1
    kw.get("dust") and st.t0 < 21.6 and room.dust(ring)                      # in the room no light reaches them before the cabin comes up, so there are no stars (a photograph of a sunlit planet has none either)
    if st.t1 > 19.4 and kw.get("wire", "1") != "0":
        m, g = material("wire"); g.out(g.shader("ShaderNodeBsdfPrincipled", Base_Color=(.35, .34, .33), Metallic=1., Roughness=.35)); bpy.ops.mesh.primitive_torus_add(major_segments=128, minor_segments=16, major_radius=LOOP_R + .0009, minor_radius=.0009, location=LOOP_C, rotation=(math.pi / 2, 0, 0)); bpy.context.object.data.materials.append(m)
    film.film(st, int(kw.get("seg", 0)), **({"colour": False} if kw.get("colour") == "0" else {}))
