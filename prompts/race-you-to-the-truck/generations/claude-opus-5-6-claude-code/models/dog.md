# dog.blend: the border collie

One Blender file (made with Blender 5.2) with the dog of the film in the middle of his jump, for looking at him up close. `dog.jpg` is drawn from exactly this file.

- **Collection:** `Border collie`, with three objects: `Skin`, `Eyes nose mouth claws scarf` and `Coat`.
- **Size and direction:** real size in metres. In the leap he is about 1.27 m long and 0.51 m high without his hair. He looks along +Y, the origin is under the middle of his body, and his lowest paw is at height 0.
- **Made of:** 867,122 faces and 569,712 hairs. All colours sit in the points and hairs; there are no picture textures.
- **To draw him:** open the file and press F12. Camera, sky and one large soft lamp are inside. It uses Cycles.

## What is simpler than in the film

- One fixed pose. In the film he has bones, and wind runs through his coat, ears, tongue and scarf.
- About half of the hairs: 569,712 instead of 1,192,494. The rest are a little thicker, so he looks the same from about 3 m away.
- No forest around him, and a plain sky instead of the light of the film.

## How he was built

With our own code, in `../src/work`. `dg30_build.sh` runs the programs in order. The main ones are `dg30_body.py` (his shape), `dg30_mesh.py` (skin, paws and ears), `dg30_parts.py` and `dg30_mouth.py` (eyes, nose, mouth, claws and scarf), `dg30_fur.py` (the coat), `dg30_hind.py` (fuller hind legs and tail) and `dg30_blend.py` (puts it together). `coat30.py` makes the black hair really black: most strands hardly shine, and about one in six shines brightly, as in real wet black fur.

He was modeled after photos of a real dog. The photos are not in this archive.

## Licence note for the pose

The pose comes from recordings of a real dog: [AI4Animation](https://github.com/sebastianstarke/AI4Animation), licence [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). We changed the movement for the film. Please name them, and don't use this file commercially.
