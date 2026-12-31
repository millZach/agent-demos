# The code of Race You to the Truck

This folder holds the programs behind every finished picture and the sound. It ran in `/root/collie` on a rented Linux machine, and that path stands in many files: programs in `work`, pictures in `raw`, downloads in `dl`, sound recordings in `sound`, everything else in `cache`.

It is not a kit that runs with one command. The film was drawn in several passes. The forest floor, the puddle, the jump, a gap in the treetops and the pickup were improved one after the other, and only those stretches were drawn again. This folder holds the last state of every program. Before the upload, the main programs ran once more in a clean folder, a few pictures each. The steps after the rough film gave the same pictures as the film's own files.

## How the pictures are numbered

| Folder | Pictures a second | First number |
|---|---|---|
| Rough film, class pictures, masks | 48 (called steps) | 1 |
| Parts from the video model | 48, the ending 24 | 0 |
| Film as Zach approved it (`v18b_h`, `v18d_h`, `v20_h`) | 24 | 0 |
| Final film (`n61`, `own60`, `f62`) | 60 | 0 |

## Order of work

| Step | Programs | What happens |
|---|---|---|
| 1 | `course.py`, `course10.py` | The race as numbers: trail, clock, dog, riders, camera |
| 2 | `bvh.py`, `gait.py`, `mkdog4.py`, `dog4.py` | One gallop stride and one leap from recordings of a real dog, and the furry dog built on them |
| 3 | `waves.py`, `truck11.py`, `scene.py` | Waves in the puddle, the pickup, the whole rough film in Blender |
| 4 | `matte18.py`, `matteR18.py`, `matteM.py` | Class pictures: where plants, trail, near trunks, riders, dog and pickup are |
| 5 | `grade.py`, `depth9.py`, `splash9.py`, `wet_cpu.py`, `mb15.py`, `mb16.py` | Light of a dim wet afternoon, water and mud with real drop sizes, running blur |
| 6 | `mkmask15.py`, `truckmap.py`, `mk17f.py`, `mk18f.py` | Freedom maps: where the video model may change a lot (white) and where it stays close to the rough film (darker) |
| 7 | `p10.sh`, `ltx2.py`, `collie_keep.py`, `texts` | The video model LTX-2.5 redraws the rough film in seventeen parts. Each part begins with the last 17 pictures of the part before |
| 8 | `lay3.py`, `furd.py`, `touch.py` | Scanned plants, trail and near trunks from the 3D scene go back over the pictures, then the dog's single hairs, then small color repairs |
| 9 | `half2.py`, `mixjoin.py`, `glare2.py` | Every second picture with the rest of the running blur, one soft join, less white glare on wet ground |
| 10 | `trk31.py`, `trkmeas.py`, `trkcurve.py`, `trkfix6.py` | The faraway pickup is replaced by the 3D one with its tailgate down |
| 11 | `m48.py`, `trk48.py`, `in61.py`, `film61.py` | The missing pictures for 60 a second: real ones from the parts, the rest made by RIFE |
| 12 | `sv61.py`, `own60.py`, `fin62.py` | SeedVR2 brings the film to 2560x1440. The dog's own muzzle and paws are drawn in 3D at that size. `fin62.py` puts everything together, mixes by movement and adds grain. `legs62.py` and `ban62.py` repair two small things that only this size showed: pale calves on both riders and a bandana that turned yellow for three pictures |
| 13 | `feet.py`, `onset.py`, `mix6.py` | The sound: every paw hit lies exactly on a footfall of the film |

`run60.sh`, `own60.sh`, `fin62.sh` and `trk31.sh` start many pictures at once. `chk19.py`, `everypic.py`, `joins.py`, `seqk.py`, `svcmp.py`, `check62.py` and `chkfilm.py` are checks. `export_models.py` wrote the files in `../models`.

## The commands

`python` is Python 3 with the packages from [SOURCES.md](SOURCES.md), `blender` is 5.2.6. Settings are those of the film.

```bash
cd /root/collie/work

# 2  dog
python gait.py
PYTHONPATH=../dl/py python mkdog4.py

# 3  rough film, 2,160 pictures
python waves.py
FPS=48 GAPW=8 blender -b -P scene.py -- --frames 1-2160 --size 1280x704 --spp 18 --foge .2 --open --noown --out /root/collie/raw/s18m

# 4  class pictures and masks
blender -b -P matte18.py  -- 1 2160 /root/collie/raw/c18m 1
blender -b -P matteR18.py -- 1 2160 /root/collie/raw/mr18 1 640x352

# 5  light, splash, running blur
SAT=1.15 MID=.21 LIFT=1385,1560,2.1 python grade.py ../raw/s18m ../raw/gs18g 1 2160
blender -b -P depth9.py -- 500 612 /root/collie/raw/depth9
python splash9.py --frames 500-612 --out /root/collie/raw/spray9 --depth /root/collie/raw/depth9
python wet_cpu.py ../raw/p16 ../raw/spray9 ../raw/w16 500 612 white=.60      # p16: gs18g 501 to 613 as PNG, numbered from 500
# gs18w: gs18g, with w16 in place of 501 to 613
python mb15.py gs18w gs18f 1 2160 .28 c18m:c18f                              # goes into the video model
python mb16.py gs18w gs18s 1 2160 .45 c18m:c18s                              # softer shutter, for the layers of step 8

# 6  freedom maps
python mkmask15.py ../raw/mrr ../raw/mk15f .25 1 2160 .05
python truckmap.py before; python mk17f.py; python truckmap.py after; python mk18f.py

# 7  video model: name, text, first step, pictures, noise, seed, part before, pictures taken over
export TX=texts SRC=../raw/gs18f KEEP=../raw/mk17f
./p10.sh xa1 xa1 0 129 .85 1
./p10.sh xa2 xa2 112 145 .85 1 xa1 17                                        # and so on, see the table below
```

| Part | First step | Pictures | Noise | Film seconds |
|---|---|---|---|---|
| `xa1` | 0 | 129 | .85 | 0.0 to 2.7 |
| `xa2` | 112 | 145 | .85 | 2.3 to 5.3 |
| `xa3` | 240 | 145 | .85 | 5.0 to 8.0 |
| `xc4` | 368 | 145 | .85 | 7.7 to 10.7 |
| `xc5` | 496 | 145 | .85 | 10.3 to 13.3 |
| `xc6` | 624 | 113 | .85 | 13.0 to 15.3 |
| `xc7` | 720 | 113 | .82 | 15.0 to 17.3 |
| `xd1` | 816 | 161 | .77 | 17.0 to 20.3 |
| `xd2` | 960 | 113 | .77 | 20.0 to 22.3 |
| `xd3` | 1056 | 145 | .75 | 22.0 to 25.0 |
| `xd8` | 1184 | 113 | .85 | 24.7 to 27.0 |
| `xa9` | 1280 | 161 | .85 | 26.7 to 30.0 |
| `xh10` | 1424 | 145 | .85 | 29.7 to 32.7 |
| `xd11` | 1552 | 145 | .85 | 32.3 to 35.3 |
| `xd12` | 1680 | 145 | .85 | 35.0 to 38.0 |
| `xf13` | 1808 | 113 | .85 | 37.7 to 40.0 |
| `xf14` | film picture 943 | 137 | .92 | 39.3 to 45.0 |

The last part runs at film speed. `texts` holds the exact words for every part, `texts/parts.json` all settings. `xa9` ran by accident without any words and came out right, because the rough film told the model enough. For the jump (`xd1` to `xd3`, `xd8`) `KEEP` was `mk18f`.

```bash
# 8  layers from the 3D scene, for every part
export G=gs18s CL=c18s MR=mr18
DEO=1 python lay3.py xa1 xa1L                                                # DEO=0 for xd12, xf13 and xf14
python furd.py xd1L xe1L 834 872 .9
python touch.py xe1L xu1L; python touch.py xd2L xu2L; python touch.py xd3L xu3L; python touch.py xd8L xv8L

# 9  film pictures, 24 a second
python half2.py xa1L v18b_h 0 0 60 .09                                       # part, folder, 0, first and last film picture, blur
python mixjoin.py v18b_h xa9L xh10L 643 4
S=.65 CN=.46 CF=.9 python glare2.py v18b_h v18d_h 0-940                      # 941 to 1079 are copied

# 10  pickup
./trk31.sh 1595 1877 48 t31                                                  # drawn 2 to 16 times larger, from the same camera
python trkmeas.py; python trkcurve.py
TG=t30 python trkfix6.py v18d_h v20_h 796-938

# 11  60 pictures a second
STEP=2 python m48.py m48o 1 1913
TG=t31 python trk48.py m48o m48u 1599-1877
python film61.py n61 0 2699

# 12  2560x1440, in blocks of 125 pictures that overlap by 8
python sv61.py draw n61 up60_00 0 124; python sv61.py open n61 up60_00 0 124
./own60.sh own60 300 48 0 2699 6
./fin62.sh f62
python legs62.py f62leg 1330 1637; python ban62.py f62leg                      # repaired pictures, copied over those in f62

# 13  sound and film file
python mix6.py ../cache/mix6.wav
ffmpeg -framerate 60 -start_number 0 -i ../raw/f62/%04d.jpg -i ../cache/mix6.wav -frames:v 2700 \
  -vf "scale=in_range=pc:in_color_matrix=bt601:out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+full_chroma_inp+bicubic,format=yuv420p" \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv \
  -af "volume=-0.8dB,alimiter=limit=0.87:attack=2:release=40:level=false" -t 45 \
  -c:v libx264 -preset slow -profile:v high -crf 20 -g 120 -c:a aac -b:a 256k -movflags +faststart film.mp4
```

**Not included:** the recordings of the dog, the scanned plants, the three models (LTX-2.5, RIFE, SeedVR2), the sounds and the photos of the dog. [SOURCES.md](SOURCES.md) says where the public ones come from.
