# The code of Race You to the Truck

This folder holds the programs that build and draw every picture of the film, and the one that lays the sound. They ran in `/root/collie` on a rented Linux machine, and that path stands in many files: programs in `work`, finished parts in `lib`, pictures in `raw`, downloads in `dl`, sound recordings in `sound`, everything else in `cache`.

It is not a kit that runs with one command. The parts were built side by side, each with its own small tests, and `draw30.py` puts them together for every picture. This folder holds the last state of every program. The number 30 in the names is the thirtieth round of the look.

## Time

The film has 2,700 pictures, 60 a second, numbered from 0. All movement runs on a clock with 120 steps a second, so picture `n` is step `2 n`, and the steps before and after it give the movement blur.

## The parts

| Part | Programs | What they do |
|---|---|---|
| The race | `course.py`, `course10.py`, `ride.py`, `contact30.py`, `layout.py` | The whole race as numbers: trail, clock with its slow motion, dog, bikes, camera. `contact30.py` puts all four wheels on the ground and works the forks |
| Dog's movement | `bvh.py`, `gait.py`, `mkdog4.py`, `dog4.py` | One gallop stride and one leap from recordings of a real dog |
| Forest | `scene30.py` with `light30.py`, `trail30.py`, `flood30.py`, `bark30.py`, `leaf30.py`, `leafcut30.py`, `waves.py`, `gloss30.py` for the wet ground in full sun, and three older programs they still take parts from: `scene22.py`, `course9.py`, `truck11.py` | Ground, trail, banks, puddles, trunks, branches, ferns, moss, sorrel, needles, leaves, light and air |
| Pickup, ramp, logs | `tw30_dl.py`, `tw30_lib.py`, `tw30_cloth.py`, `tw30_truck.py`, `tw30_jump.py`, `tw30_wood.py`, `tw30_fall.py`, `tw30_probe.py`, `tw30.py` | The red pickup with a dog blanket that was simulated as cloth, the trail builders' wooden ramp, fallen logs, stumps, broken branches |
| Bikes | `bk30.py`, `bk30_build.py`, `bk30_sdf.py`, `bk30_mat.py`, `bk30_dirt.py` | Two trail bikes with working forks, chain and brakes, mud on everything |
| Dog from outside | `dg30.py`, `dg30_build.sh`, `dg30_bones.py`, `dg30_pose.py`, `dg30_body.py`, `dg30_sdfgrid.py`, `dg30_mesh.py`, `dg30_parts.py`, `dg30_mouth.py`, `dg30_fur.py`, `dg30_hind.py`, `dg30_blend.py`, `coat30.py` | Bones, body, coat of single hairs, eyes, mouth, bandana. Wind moves the hair. `coat30.py` lets single strands of his black coat shine in the sun while the rest stays black |
| Dog as he sees himself | `dg30.py`, `dg30_snout.py`, `dg30_blend_own.py`, `dg30_own_blend.py`, `own31.py` for the nose and the strands of fur on his muzzle, and `dg30_fur.py` for the coat of his forelegs | Muzzle, nose, whiskers and wet forelegs, built for a camera a few centimeters away |
| Riders | `rd30_base.py`, `rd30_wsm.py`, `rd30_slim.py`, `rd30_kin.py`, `rd30_garm.py`, `rd30_quad.py`, `rd30_cut.sh`, `rd30_bind.py`, `rd30_sim.py`, `rd30_two.sh`, `rd30_cord.py`, `rd30_join.py`, `rd30_fine.py`, `rd30_tuck.py`, `rd30_tsm3.py`, `rd30_crease.py`, `rd30_mat.py`, `rd30_build.py`, `rd30_vis.py`, `rd30_vish.py`, `rd30_leg.py`, `rd30_ankle.py`, `rd30.py` | Skeleton and movement, jackets and shorts cut from code and simulated as cloth over the whole ride, mud |
| Heads | `hd30_get.sh`, `hd30_people.py`, `hd30_tex.py`, `hd30_face.py`, `hd30_base.py`, `hd30_sculpt.py`, `hd30_helm.py`, `hd30_anybase.py`, `hd30_parts.py`, `hd30_hair.py`, `hd30_all.sh`, `hd30_fit.py`, `hd30_act.py`, `hd30_skin.py`, `hd30_gear.py`, `hd30_strands.py`, `hd30_ponycol.py`, `hd30_pony.py`, `hd30_fresh.sh`, `hd30.py`, `neck30.py` | Helmets, straps, glasses, shirt collars, hair, and a ponytail that swings with the ride |
| Faces | `fc30_kit.py`, `fc30_fit.py`, `fc30_id.json`, `fc30_make.py`, `fc30_maps.py`, `fc30_nodes.py`, `fc30_hair.py`, `fc30_skin.py`, `fc30_act.py`, `fc30.py` | Two invented faces with skin, thrown mud, stubble, and the acting: grin, laugh, "You little cheater!" |
| Water | `wt30.py`, `wt30_make.py`, `wt30_pud.py`, `wt30_surf.py` | Tyres and paws throw sheets that stretch, tear and break into drops. The puddle's surface carries bow waves and rings |
| Drawing | `draw30.py`, `d30.sh`, `d30n.sh`, `run30.sh`, `final30.py` | Every picture from all the parts. `final30.py` shares the film between machines, so that nothing is drawn twice |
| Noise | `gf30.py` | Calms the grain of Blender's pictures with plain averaging. No trained network |
| Developing | `dev.py`, `share30.py` | Blender's pictures hold far more light and dark than a screen can show. `dev.py` meters and develops them like a small camera. `spots30.py` follows one pale pebble in a puddle that looked like an eye next to its neighbor, and `dev.py` fills that small spot with the water around it. `share30.py` lets each machine develop and encode its own share with the same exposure curve |
| Sound | `feet.py`, `mix6.py`, `mix7.py` | Every paw hit lies exactly on a footfall of the film |

Checks: `boil.py` and `boil2.py` (shimmer), `shake30.py` (tremble), `chkfilm.py` (jumps and black pictures).

## The commands

`python` is Python 3 with the packages from [SOURCES.md](SOURCES.md), `blender` is 5.2.6.

```bash
cd /root/collie/work

# one picture
bash d30.sh test 1235 2560x1440 224 1

# the whole film, on the machine that starts from the front
python final30.py film6 0-2699 "128;1034-1473:224;2415-2699:160" up

# the noise filter
python gf30.py film6 film6f 0-2699

# developing, with the slow exposure of the film
MID=.126 CON=1.23 SATU=1.2 WP=20 BL=.03 WB=.92,1,1 SHP=.55 GRAIN=.8 SM=40 ADAPT=.8 REF=5.7 SKIP=1034-1090,1440-1475 python dev.py film6f film6e

# sound and film file
python mix7.py ../cache/mix7.wav
ffmpeg -framerate 60 -start_number 0 -i ../raw/film6e/%04d.jpg -i ../cache/mix7.wav -frames:v 2700 \
  -vf "scale=in_range=pc:in_color_matrix=bt601:out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+full_chroma_inp+bicubic,format=yuv420p" \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv \
  -af "volume=-0.8dB,aresample=192000,alimiter=limit=0.84:attack=2:release=40:level=false,aresample=48000" -t 45 \
  -c:v libx264 -preset slow -profile:v high -crf 20 -g 120 -c:a aac -b:a 256k -movflags +faststart film.mp4
```

The light and the camera: `light30.py` sets a sun 32 degrees high and 35 degrees left of the trail's first stretch, a bright hazy sky, the gaps in the forest that let the sun in, and how much light shines through the leaves. There is a trace of real distance in the air (`--foge .012`, `--fogl 260`) and a shutter that opens and closes softly and stays open for .42 of a picture, .28 in the slow motion. Every picture gets 128 light samples per point, 224 in the slow motion and 160 at the finish. Blender's own noise filter stays off. `draw30.py` writes the untouched picture and the plain colors of all surfaces into one file. `gf30.py` divides the picture by the colors, so that only light is left, averages that light between points whose surroundings look the same, multiplies the colors back in and keeps a third to a half of the untouched brightness.

**Not included:** the recordings of the dog, the scanned plants and surfaces, the face model, the sounds and the photos of the dog. [SOURCES.md](SOURCES.md) says where the public ones come from.
