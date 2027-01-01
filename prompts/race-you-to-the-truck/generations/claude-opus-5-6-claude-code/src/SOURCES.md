# Sources and credits

The race, the trail, the puddle and its splash, the ramp, the pickup, the bikes, the clothes and the dog were built by the code in this folder, and Blender drew every picture. From other people come these things:

| What | From | License |
|---|---|---|
| Scanned plants and wood: `fern_02`, `fir_sapling`, `moss_01`, `shrub_02`, `shrub_03`, `shrub_04`, `tree_stump_01`, `dry_branches_medium_01`, `dead_tree_trunk`, `dead_tree_trunk_02` | [Poly Haven](https://polyhaven.com) | CC0 |
| Surfaces: `bark_brown_01`, `bark_brown_02`, `brown_mud_02`, `brown_mud_03`, `brown_mud_leaves_01`, `brown_mud_rocks_01`, `chinese_cedar_bark`, `dirt_floor`, `forest_ground_06`, `forest_leaves_02`, `forest_leaves_04`, `forrest_ground_01`, `forrest_ground_03`, `japanese_cedar_bark`, `knotted_pine_bark`, `leaves_forest_ground`, `metasequoia_bark`, `mud_forest`, `muddy_tracks`, `pine_bark`, `stony_dirt_path`, `tree_bark_03`, `wood_planks_grey` | [Poly Haven](https://polyhaven.com) | CC0 |
| Photographed leaves, moss, bark and wood ends: `LeafSet011`, `LeafSet015`, `LeafSet021`, `LeafSet027`, `LeafSet028`, `LeafSet030`, `Moss001`, `Bark014`, `TreeEnd003`, `Wood049` | [ambientCG](https://ambientcg.com) | CC0 |
| Bodies of the two riders | [MPFB2](https://github.com/makehumancommunity/mpfb2), the MakeHuman add-on for Blender | Its models are CC0, its code is GPL-3.0 |
| Shape and movement of the two faces | [ICT Face Model Light](https://github.com/USC-ICT/ICT-FaceKit), Copyright (c) 2020 USC Institute for Creative Technologies | MIT |
| How the dog gallops, leaps and stands | [AI4Animation](https://github.com/sebastianstarke/AI4Animation), recordings of a real dog for "Mode-Adaptive Neural Networks for Quadruped Motion Control" by He Zhang, Sebastian Starke, Taku Komura and Jun Saito, SIGGRAPH 2018 | CC BY-NC 4.0: name them, no commercial use |

**MakeHuman packs:** the film uses the base bodies and four skin pictures for the legs, all CC0. `hd30_get.sh` downloads more than that. The packs `faceunits01`, `visemes01` and `visemes02`, whose pages name no license, only shaped an earlier head that nobody sees; nothing of them is in the film or in `../models`.

**No picture in the film comes from a video model or an image model.** Nothing was enlarged or filled in by AI. Blender's own noise filter, a trained network, stayed switched off. `work/gf30.py` does its job with plain averaging, after Buades, Coll and Morel 2005 (non-local means) and Rousselle, Manzi and Zwicker 2013 (weights from picture and surface together).

**Dog recordings:** `D1_010_KAN01_004` is the gallop, `D1_057_KAN01_001` the leap, `D1_001_KAN01_001` the standing pose. `gait.py` and `mkdog4.py` read them from `dl/mocap/MotionCapture.zip`. They are not in this archive. The pose of `../models/dog.blend` and the dog's movement in the film come from them, so the same rule holds: no commercial use.

**Sound:** GPT-6.3 Astra from OpenAI made every sound and the voices. Nothing came from a sound library. The recordings are not in this archive. `work/mix7.py` shows where each one sits in the film.

**People:** The two riders are invented. Their faces come from the average shapes of the face model, changed by code. No photos of real people were used for them. Photos of real mountain bikers only showed how one sits on such a bike.

**The dog** was modeled after photos of a real border collie. The photos are not in this archive, and no program here contains them.

**Programs:** Blender 5.2.6 with Cycles and OptiX, Python 3 with NumPy, SciPy, OpenCV, Pillow, scikit-image, OpenEXR, OpenVDB and PyTorch (only as a calculator on the graphics card), FFmpeg.
