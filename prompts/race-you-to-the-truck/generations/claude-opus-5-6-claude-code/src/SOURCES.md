# Sources and credits

The trail, the forest floor, the puddle and its splash, the ramp, the pickup, the riders and the dog of the rough film were made by the code in this folder. An open video model then turned the rough film into pictures that look real. From other people come these things:

| What | From | License |
|---|---|---|
| The real look of the film: forest, light, people, faces | [LTX-2.5](https://github.com/Lightricks/LTX-2) by Lightricks, 22B distilled, run on a rented machine. It redrew our rough 3D film with the texts in `work/texts` | LTX-2.x Community License |
| How the dog gallops, leaps and stands | [AI4Animation](https://github.com/sebastianstarke/AI4Animation), recordings of a real dog for "Mode-Adaptive Neural Networks for Quadruped Motion Control" by He Zhang, Sebastian Starke, Taku Komura and Jun Saito, SIGGRAPH 2018 | CC BY-NC 4.0: name them, no commercial use |
| Scanned plants: `fern_02`, `fir_sapling`, `shrub_02`, `shrub_04` | [Poly Haven](https://polyhaven.com) | CC0 |
| Surfaces of bark, mud and leaves: `bark_brown_02`, `pine_bark`, `forest_ground_06`, `forest_leaves_04`, `forrest_ground_01`, `mud_forest`, `stony_dirt_path` | [Poly Haven](https://polyhaven.com) | CC0 |
| Pictures between the pictures, for 60 a second | [Practical-RIFE](https://github.com/hzwer/Practical-RIFE) 4.26 | MIT |
| Sharper pictures at 2560x1440 | [SeedVR2](https://github.com/ByteDance-Seed/SeedVR) 7B by ByteDance Seed | Apache 2.0 |
| The program that runs these three models | [ComfyUI](https://github.com/Comfy-Org/ComfyUI) 0.50 | GPL-3.0 |

**Dog recordings:** `D1_010_KAN01_004` is the gallop, `D1_057_KAN01_001` the leap, `D1_001_KAN01_001` the standing pose. `gait.py` and `mkdog4.py` read them from `dl/mocap/MotionCapture.zip`. They are not in this archive. The pose of `../models/dog.blend` and the dog's movement in the film come from them, so the same rule holds: no commercial use.

**The film is AI-made.** The license of LTX-2.5 asks everyone who shows pictures from it to say so clearly.

**Sound:** GPT-6.3 Astra from OpenAI made every sound and the voices. Nothing came from a sound library. The recordings are not in this archive. `work/mix6.py` shows where each one sits in the film.

**People:** The faces of the two riders are invented by the video model. No photos of real people were used.

**The dog** was modeled after photos of a real border collie. The photos are not in this archive, and no program here contains them.

**Programs:** Blender 5.2.6 with Cycles and OptiX, Python 3 with PyTorch, NumPy, SciPy, OpenCV, Pillow and scikit-image, FFmpeg.
