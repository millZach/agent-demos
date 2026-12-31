# cat: what did not come from our own code

- Model (body, skin, hair, ears, eyes, colors): nothing. Everything is numbers and formulas in `src/kitchen/cat.py`, `track.py`, `motion.py`, `kit.py`. No downloaded mesh, texture, photo or scan.
- Movement: nothing was captured or copied from a recording. No motion capture, video, photo series or animation data is read by the code. The poses of the jump (9.50 to 10.24 s) are key poses written by hand (`KEYS` in `cat.py`); breathing, ears, eyes, head, wiggle, landing and fright are curves written by hand (`motion.py`).
- What those poses and curves imitate (20 to 30 breaths a minute, ears turn before the head, the wiggle before the pounce, take-off from hocks and knees, front paws land first, fright within 60 thousandths of a second) is general knowledge about cats. Our notes name no book, paper or film for it: exact source unknown.
- Flight: the middle of the body falls with 9.81 m/s2, worked out by our code.
- Software: Blender 5.2 (GPL) with Cycles, and its Python with numpy (BSD) and OpenVDB, which come with Blender. Nothing of theirs is inside the file except Blender's own shader nodes.
