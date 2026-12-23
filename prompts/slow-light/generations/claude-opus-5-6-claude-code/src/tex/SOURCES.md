# Borrowed textures

All from Poly Haven (polyhaven.com), licence CC0. 2K colour, height and roughness pictures, downloaded 2026-12-22 into `tex/ph/`.

| Name | Page | Used for |
|---|---|---|
| Mud Cracked Dry Riverbed 002 | https://polyhaven.com/a/mud_cracked_dry_riverbed_002 | clay on the ledge and floor |
| Mud Cracked Dry 03 | https://polyhaven.com/a/mud_cracked_dry_03 | clay on the ledge and floor |
| Dry Ground 01 | https://polyhaven.com/a/dry_ground_01 | fine cracked clay |
| Gravelly Sand | https://polyhaven.com/a/gravelly_sand | silt and grit |
| River Small Rocks | https://polyhaven.com/a/river_small_rocks | gravel bars |
| Rock Face 03 | https://polyhaven.com/a/rock_face_03 | cliffs |
| Marble Cliff 04 | https://polyhaven.com/a/marble_cliff_04 | cliffs |
| Rock Boulder Dry | https://polyhaven.com/a/rock_boulder_dry | pale stones |
| Dark Rock | https://polyhaven.com/a/dark_rock | dark stones |

Checked 2026-12-22, 15:23: Blender lists 23 pictures when the land is loaded (`far/lab/src/pictures.py`). 18 are the colour and height pictures of the nine textures above, 5 are ours. No other picture is in the land.

## Made by us

Computed by our own Python, from numbers alone. No photo, scan or outside data in them.

| Picture | Made by | Used for |
|---|---|---|
| sky.exr | land/sky.py | the sky and its light |
| sl_sun.exr, sl_haze.exr, sl_trans.exr | land/tables.py, from light.npz (land/sky.py) | sunlight, sky light and haze by distance |
| stars.exr | land/stars.py | stars and the glowing band of the night sky |
| walk_deep_close.png, walk_deep_near.png, walk_deep_far.png | walk/skins.py (`film`) | how deep the water of the pool is, three sizes |
| walk_film_close.png, walk_film_near.png, walk_film_far.png | walk/skins.py (`film`), dents in the close one: walk/signs.py | thin skin of dust on the water, and how the water climbs at its edges and at floating things |
| walk_dust.png | walk/signs.py | single grains of dust on the water |
