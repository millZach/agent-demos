# Inside You: shared rules for every part

The assignment is `prompt.md`. Today: steps 1 and 2 only. Then stop for Zach's yes.

## Folders
- Finished files: write elsewhere, then `mv` to `/root/done/insideyou/<part>/`.
- Write only in your own folder. The lead copies scripts into git (`blender/<part>/`, `facts/<part>.md`).

## Order for each part
1. Fact sheet `facts.md`: every size, count, shape and speed used, each with a source link you opened. Mark UNSURE and SIMPLIFIED.
2. Geometry by a rerunnable script. 3. Look. 4. Browser export. 5. Look at it from far, near, cut and moving; fix; repeat.

## Units and export
- Parts: 1 unit = 100 nm. Whole neuron: 1 unit = 1 um. Always state `nm_per_unit` in the json.
- Browser file `<part>.glb` (glTF y-up, meshopt compressed), at most 600,000 triangles and 12 MB, plus `<part>.json`.
- Each layer is one object named `<part>.<layer>`, a CLOSED mesh, normals outward, no self-intersection. A membrane is a closed solid with an outer and an inner surface.
- Fillings (matrix, lumen, cytosol) are closed meshes too, so a cut face can be filled per layer.
- Things in large numbers (proteins, lipids, ribosomes): one mesh in the glb, positions in `<part>.<name>.bin` as float32 x y z, qx qy qz qw, scale.
- json: `{part, nm_per_unit, layers:[{name, cap, colour, em_grey}], instances:[{name, mesh, file, count}], views:[{name, position, target, fov}]}`. `em_grey` is 0 (black) to 1 (white) in an electron micrograph.

## Look
Living wet tissue, photographed. Use `lead/look.py`; do not invent another light. Ivory, amber, pale rose, liver brown, grey. No neon, glow, plastic or candy colours. Uneven, soft, translucent. Real black and real white in the picture, a lit side and a dark side. Crowded, not empty.

## Machine rules
- Read `/root/share/GUIDE.md`. Card: `WHO=insideyou gpu blender -b ...`, at most 4 runs for the WHOLE project, so one per helper. Build the scene outside the queue, save a .blend, render from it.
- Processor jobs over 1 GB: `WHO=insideyou room <GB> <command>`, Blender with `-t 8`.
- Python with numpy, scipy, scikit-image, trimesh: `/root/work/insideyou/.venv/bin/python`. Three.js: `/root/work/insideyou/web/node_modules`.
- Never pkill or killall. End only your own processes by number. Touch no other project. No keys, logins or personal data there.
- At most 6 GB of disk per helper. Empty `tmp` after every step.
- Checks and measurements finish in about a minute; independent ones run at the same time.
