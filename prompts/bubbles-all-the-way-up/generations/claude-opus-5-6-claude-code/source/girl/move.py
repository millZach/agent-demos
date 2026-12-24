"""The girl comes alive: room/place.py calls move(st) after everything is loaded (order: orders/girl_move.md). Everything is a function of film time.
face_move.py  face(st)   her face, from the builder of the girl; works in the space of the resting head. If it is not there her face stays as it is
body_move.py  body(st)   floating, breathing, laugh, hand and wire, sweater, throat
hair_move.py  hair(st)   the waves of her hair
How to look at it: girl/body_film.sh (quick, no card), girl/body_try.py (the film's own room)"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]


def move(st):
    import bpy, body_move, hair_move
    if "girl" not in bpy.data.collections: return
    t = time.time()
    body_move.body(st); d = bpy.data.objects.get("girl_down"); there = d is not None and "face" in d.modifiers                     # girl/film_try.py with FACE=1 has done the face already
    if os.path.exists(f"{HERE}/face_move.py") and not there and not os.environ.get("NOFACE"): import face_move; face_move.face(st)       # after the body: her eyes ask where her head is
    hair_move.hair(st); print(f"she moves, made in {time.time() - t:.1f} s", flush=True)
