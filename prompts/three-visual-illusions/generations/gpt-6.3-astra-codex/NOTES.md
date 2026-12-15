# Three Visual Illusions

GPT-6.3 Astra (`gpt-6.3-astra`) ran in Codex with `xhigh` reasoning effort on 2026-12-14. The three videos were rendered on a Windows laptop CPU. Each runs for 20 seconds at 1080 by 1920 pixels and 60 fps.

| Illusion | Watch | Download | Silent |
|---|---|---|---|
| Motion-induced blindness | [Play](https://millzach.github.io/agent-demos/vanish.mp4) | [MP4](https://raw.githubusercontent.com/millZach/agent-demos/main/prompts/three-visual-illusions/generations/gpt-6.3-astra-codex/vanish.mp4) | [Play](https://millzach.github.io/agent-demos/vanish-silent.mp4) |
| Flashed face distortion | [Play](https://millzach.github.io/agent-demos/faces.mp4) | [MP4](https://raw.githubusercontent.com/millZach/agent-demos/main/prompts/three-visual-illusions/generations/gpt-6.3-astra-codex/faces.mp4) | [Play](https://millzach.github.io/agent-demos/faces-silent.mp4) |
| Curveball illusion | [Play](https://millzach.github.io/agent-demos/curveball.mp4) | [MP4](https://raw.githubusercontent.com/millZach/agent-demos/main/prompts/three-visual-illusions/generations/gpt-6.3-astra-codex/curveball.mp4) | [Play](https://millzach.github.io/agent-demos/curveball-silent.mp4) |

## What to try

**Motion-induced blindness.** Keep your eyes on the white cross. Notice the three yellow dots without moving your gaze toward them. The moving blue pattern gradually clears, revealing that all three dots stayed on the screen. The timing and number of apparent disappearances vary. See [Bonneh, Cooperman and Sagi](https://www.nature.com/articles/35081073).

**Flashed face distortion.** Watch the central cross, then look directly at one side. The sequence uses 16 fictional adult portraits created with the built-in image generator. The eyes align across cuts, and each pair holds for 400 milliseconds during the sequence. The faces are framed with uniform scaling, translation and rotation. No facial features are stretched. See [Tangen, Murphy and Thompson](https://pubmed.ncbi.nlm.nih.gov/21882726/).

**Curveball illusion.** Track the disk on one drop and watch the red cross on the next. Two cycles of a sinusoidal pattern travel sideways inside the disk. The disk center follows the same vertical path on every drop. A guide line marks the path on the last two passes. See [Shapiro and colleagues](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0013296).

## Source and checks

Download the [source folder](https://github.com/millZach/agent-demos/tree/main/prompts/three-visual-illusions/generations/gpt-6.3-astra-codex/source) with the scripts, DM Sans font and license, narration, portrait generation prompt, original portrait sheet, pupil coordinates and sequence. Install FFmpeg, Python, NumPy, opencv-python, Pillow, fonttools and Brotli. Run `python source/render.py` from the parent folder for all six cuts. Run `python source/check.py` to check the resulting files in `export`.

The optional voice rebuild uses Python 3.12, kokoro-onnx 0.6.1, soundfile and SciPy. Download `kokoro-v1.0.onnx` and `voices-v1.0.bin` from the [voice model release](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) and run `python source/voice.py voice-model` with both files in the `voice-model` directory.

All 1,200 frames of each visual sequence were decoded and checked for the fixed targets, the correct portrait pairs or the vertical trajectory. The silent and narrated video streams were compared by hash. The generated voiceovers were reviewed separately. Strength of each illusion depends on the viewer and viewing conditions.
