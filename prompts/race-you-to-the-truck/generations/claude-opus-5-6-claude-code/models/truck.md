# truck.blend: the red pickup

One Blender file (made with Blender 5.2) with the friends' pickup as it stands at the end of the film: tailgate open, the dog's plaid blanket in the bed. `truck.jpg` is drawn from exactly this file.

- **Collection:** `Red pickup`, with 18 objects, one per material: for example `Body paint`, `Bed liner`, `Dog blanket`, `Box rope and small parts`, `Tyres and rubber`, `Rain drops`.
- **Size and direction:** real size in metres. 5.84 m long with the tailgate open, 1.99 m wide (2.46 m with the mirrors) and 1.89 m high. The front looks along +Y, the ground is at height 0, and the origin is on the ground below the rear edge of the open tailgate.
- **Made of:** 1,949,687 faces, 763,320 of them in the rain drops. All colours come from the material nodes and from colours stored in the points; there are no picture textures.
- **To draw it:** open the file and press F12. Camera, sky and one large soft lamp are inside. It uses Cycles.

## What is simpler than in the film

- No forest and no road, and a plain sky instead of the light of the film.
- The rims of road mud around the tyres are left out, because there is no road for them to lie on.
- 70 loose fir needles that hung in the air beside the truck are left out.

Everything else is the same as in the film. The truck has no moving parts there either.

## How it was built

With our own code, in `../src/work`. `tw30_cloth.py` drops the blanket onto the ribbed floor of the bed as a cloth simulation. `tw30_truck.py` then builds the whole truck and puts the blanket in. Both use the shared tools in `tw30_lib.py`, and `tw30.py` places the truck in the film.

We looked at photos of old pickups for the proportions. None of them are in the file. It is not a copy of one real model: it has no brand name or badge, and the number plate is invented.

`truck_src.txt` also lists the programs for the logs and branches of the forest. They are not in this file.

## Licences

**In truck.blend:** every shape and every material is our own work. There are no downloaded models or textures in it. The characters on the number plate were drawn with the font built into Blender; only their shapes are in the file, not the font.

**Logs and branches (not in this file):** their programs need the scans below. All of them are [CC0](https://creativecommons.org/publicdomain/zero/1.0/), so they may be used and passed on freely.

| Name | From | Used for |
|---|---|---|
| [dead_tree_trunk](https://polyhaven.com/a/dead_tree_trunk) | [Poly Haven](https://polyhaven.com/license) | a log |
| [dead_tree_trunk_02](https://polyhaven.com/a/dead_tree_trunk_02) | Poly Haven | a log |
| [tree_stump_01](https://polyhaven.com/a/tree_stump_01) | Poly Haven | a stump |
| [dry_branches_medium_01](https://polyhaven.com/a/dry_branches_medium_01) | Poly Haven | two branches |
| [fern_02](https://polyhaven.com/a/fern_02) | Poly Haven | ferns on logs and stumps |
| [bark_brown_02](https://polyhaven.com/a/bark_brown_02) | Poly Haven | bark |
| [dirt_floor](https://polyhaven.com/a/dirt_floor) | Poly Haven | soil |
| [Moss001](https://ambientcg.com/view?id=Moss001) | [ambientCG](https://docs.ambientcg.com/license/) | moss |
| [TreeEnd003](https://ambientcg.com/view?id=TreeEnd003) | ambientCG | sawn ends |
| [Bark014](https://ambientcg.com/view?id=Bark014) | ambientCG | bark |
| [Wood049](https://ambientcg.com/view?id=Wood049) | ambientCG | bare wood |

`tw30_dl.py` downloads most of them. `dead_tree_trunk`, `tree_stump_01`, `dry_branches_medium_01`, `fern_02` and `dirt_floor` must be downloaded by hand from the links above.
