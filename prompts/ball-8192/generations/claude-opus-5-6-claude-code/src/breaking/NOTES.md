# breaking
R3: tab_deg [359.6, 362.6] (new prisms, mass, com, inertia), wall_deg [2.6, 359.6]. All other pieces unchanged. Wall states: any number of stations, evenly from 2.6 to 359.6 degrees.
- `fracture.py [out_dir]` writes `shapes.json` (solver) and `outlines.json` (true outlines for the glass meshes). `check_shapes.py` checks both, `plot2d.py out.png` draws them.
- Each piece: name, mat, volume, mass, com, inertia (3x3 about com, drum axes), prisms = list of convex {poly, z0, z1}. Mass data come from the true shape, prisms are the collision shape.
- Rails also have arc_deg, r. R3 also has tab_deg, gate_corners, spike_tip. Bolts have axis_xy, hex_a0.
- No photo textures used so far.
- `broken_glass.py` glass meshes, crumbs, glass shader. `metal.py` wall strip, rails, R3, bolts, arm bend (numpy). `broken.py` Blender side, see its first lines. `test_views.py`, `shot.sh` test pictures. `check_mesh.py` gaps and overlaps of the finished glass.
- Metals come from `machine/materials.py`, counter and port cover from `machine/machine.py`. Attributes: rest, wear, torn; glass also ck (way along the crack in m, height in the glass 0..1, piece number).
- Glass colour: each way inside the glass is dimmed by its length (Ray Length on back faces), no volume shader.
- Denoiser: OpenImageDenoise on the card. OptiX denoiser cannot start on some cards here.
- Meshes use machine.py's exact holes (`machine_holes.json`, `outlines.json`); shapes.json keeps the old hulls there on purpose.
- `crack.py` (path: `crack_path.py`, `crack_path.json`), `crumbs.py`: see their first lines. crumbs.py is only tested with a made-up burst so far.

## 2026-12-23, 00:10 to 00:25 (Pacific)
- Slots: `metal.slot_grid`, `rail_strip`, `slat_part` read SLOT_* and SLAT_SLOT_W from geo.py. The rail breaks run through the middle of slots 21, 43 and 65 (158.7, 231.4, 304.1 degrees; the solver's prisms end at 160, 230, 305). `check_slots.py` compares with the machine's whole rail and slats.
- Glass: faces = `materials.glass()` itself, ground sides = a copy with rim 1, fracture faces = `glass_material` (strength of the ripples: WAVE).
- Screws: six in the wall strip (`broken.WALL_SCREWS`), nine snapped stubs in R0 to R2 (`metal.rail_stubs`), none in R3. `check_screws.py` needs no card.
- New code goes to `stage/breaking` first (`shot.sh`), then `release.sh file ...` renames it into the live folder. Older copies: `release_backup/`.
