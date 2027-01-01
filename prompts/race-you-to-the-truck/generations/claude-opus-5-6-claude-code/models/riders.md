# riders.blend: the two mountain bikers

One Blender file (made with Blender 5.2) with both friends and their muddy bikes as they ride up the road to the pickup at the end of the film. `riders.jpg` is drawn from exactly this file, from behind, the way the dog sees them for most of the race.

The two people are invented. Their faces are mixes made with a face kit, not copies of anybody.

- **Collections:** `Woman` and `Man` (skin, eyes, teeth, hair, helmet, glasses, jacket, shorts, gloves, socks, shoes), `Her bike` and `His bike`. 145 objects with the camera and the lamp.
- **Size and direction:** real size in metres. Each bike is 1.95 m long and about 0.8 m wide at the bars. They ride along +Y, he is 2.3 m ahead of her and 1.5 m further to the left. The road climbs a little and is not in the file, so the wheels do not all touch the same height.
- **Made of:** 2,395,801 stored faces, 3,837,553 when Blender draws them (some parts are smoothed while drawing), and 88,359 hairs. Both bikes share their meshes. Six small pictures are packed in the file: the skin of the legs, and the folds and the dirt on the faces. All other colours come from the material nodes and from colours stored in the points.
- **To draw them:** open the file and press F12. Camera, sky and one large soft lamp are inside. It uses Cycles.

## What is simpler than in the film

- One fixed pose. In the film they have bones, their clothes are a cloth simulation, and their faces act.
- About half of the hairs, each a little thicker. Her ponytail has 7,732 hairs instead of 12,500.
- Fewer faces in the parts nobody sees from nearby: the bikes have about a third of their points, the helmets about a sixth, and there are fewer drops of water on them.
- The legs end 10 cm above the hem of the shorts. Skin that the clothes hide is cut away.
- No forest around them, and a plain sky and one lamp instead of the light of the film.

## How they were built

With our own code, in `../src/work`. `riders_src.txt` lists the programs in running order. The main ones are:

- **Bikes:** `bk30_build.py` models every part, `bk30_dirt.py` strews mud and drops of water on them, `bk30.py` puts them in the film.
- **Bodies:** `hd30_people.py` makes two base bodies with MPFB2, `rd30_base.py`, `rd30_wsm.py` and `rd30_slim.py` shape them, `rd30_kin.py` holds the whole movement.
- **Clothes:** `rd30_garm.py` and `rd30_quad.py` cut them, `rd30_sim.py` lets the cloth move, `rd30_fine.py` and `rd30_crease.py` add the small folds, `rd30_build.py` makes the finished meshes with shoes and gloves, `rd30_ankle.py` gives calves, ankles and socks the width of real ones, `rd30_mat.py` makes the fabrics.
- **Faces:** `fc30_make.py` mixes them from the face kit (the numbers are in `fc30_id.json`), `fc30_maps.py` paints folds and dirt, `fc30_act.py` holds the acting.
- **Helmets, glasses and hair:** `hd30_helm.py`, `hd30_parts.py`, `hd30_hair.py`, and `hd30_pony.py` for the swing of the ponytail.

`hd30_all.sh`, `rd30_cut.sh`, `rd30_two.sh` and `hd30_fresh.sh` run several of them in a row. `hd30_fresh.sh` is needed twice: once after the faces are made, and once more at the end for the ponytail.

The face kit and the MakeHuman packs are not in this archive. `hd30_get.sh` downloads the packs; the face kit must be downloaded by hand from the link below.

## Licences

| Name | Used for | Licence |
|---|---|---|
| [MPFB2 / MakeHuman](https://static.makehumancommunity.org/mpfb.html) | the two base bodies: the legs, and the shape under the clothes | the body assets are [CC0](https://creativecommons.org/publicdomain/zero/1.0/); the tool itself is GPL 3 and not in this file |
| MakeHuman skin pictures `young_lightskinned_female_diffuse2`, `middleage_lightskinned_female_diffuse`, `middleage_lightskinned_male_diffuse`, `young_lightskinned_male_diffuse2` | the skin of the legs, two mixed for each person | CC0 |
| [ICT Face Model Light](https://github.com/USC-ICT/ICT-FaceKit) | the faces, eyes and teeth | MIT, text below |

Bikes, helmets, glasses, clothes, shoes, hair, mud, water and all other materials are our own work. There are no other downloaded models or textures in the file, and no brand names. The small letters on the tyres only give sizes; they were drawn with the font built into Blender, and only their shapes are in the file.

The licence text of the face kit:

> MIT License
>
> Copyright (c) 2020 USC Institute for Creative Technologies
>
> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
