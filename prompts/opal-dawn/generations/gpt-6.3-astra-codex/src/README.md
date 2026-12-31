# Opal Dawn

A 15-second portrait dance at 1080 × 1920 and 60 fps. Eight bars span 32 beats. The light passes between the index fingers, gathers as the dancer closes her eyes, disappears into a gold wingbeat and comes back to the first hand. The opening and closing keyframes share a pose. The movie contains 900 distinct exposures, with no repeated endpoint.

## Open the right version

| File | Use |
| --- | --- |
| `blender/output/Opal-Dawn-Dance.blend` | Edit the whole 15-second dance, camera, expressions, wings and three strands of light. Press Space to play frames 1–900. Frame 901 is the closure key. |
| `blender/output/Opal-Dawn.blend` | Open the standalone character with the portrait pose, reverse pose and a short idle action. |
| `blender/output/Opal-Dawn.glb` | Inspect the rigged character and its three short takes outside Blender. |
| `src/film.py` | Render the illustrated film with its own CPU renderer and the cached Moonbloom paint. |

The Blender figure is a separate sculpt. It has its own proportions, face, silk, hair and feather geometry. The camera and arm motion are transferred from the film and adjusted for the sculpt. The two renderers produce different images.

The local Studio package includes the fitted paint textures, prebuilt hand mesh, original source art, both original audio takes, the selected mix and a dance file with packed music. Its root also contains a copy of the pinned Moonbloom script and licence. The public source archive contains code, text and 3D assets. Its dance file is silent. The painted images, ellipse fields, recorded sound and movie stay outside the public archive. The two large ten-million-ellipse replay bundles are separate from Studio.

## Rebuild from Studio

Run from the folder containing `src`, `paint`, `sources` and `blender`. The delivered cache removes the need for a new ellipse fit or a network call during rendering. The movie build used Python 3.14.4, FFmpeg and ffprobe 9.0.1, and the versions in [requirements.txt](requirements.txt). Blender 5.2 LTS is only needed for the editable character. The film uses one rendering process and two libx264 encoding threads.

```sh
python -m pip install -r src/requirements.txt
python src/rebuild.py still --at 0 2.8125 5.1 7.25 8.41 9.15 12.1875
python src/rebuild.py preview
python src/rebuild.py master
```

The default destinations are `build/still`, `build/preview` and `build/master`. Use a fresh directory with `--out` for another take. The preview is 720 × 1280 at 30 fps. The master uses a 1620 × 2880 working grid, a 0.48-frame shutter, three samples per frame and five during the wing reveal. The samples combine in approximately linear light before encoding as BT.709 H.264. The stereo delivery track uses 44.1 kHz AAC.

```sh
python src/rebuild.py check
python src/rebuild.py score
python src/rebuild.py dance --blender blender
python src/rebuild.py dance --blender blender --silent --out build/silent-action
```

Pass the actual executable with `--blender` if Blender is outside PATH. The dance command takes the original standalone figure and bakes a new file. Keep the original alongside the builder. The Blender build needs only the hand cache, the supplied rig, the two source directories and, for a scored action, the original selected WAV. The separate [character guide](../blender/src/README.md) covers the native rig, its interchange file and the software viewer.

## How the movement works

- [cues.py](cues.py) and [pose.py](pose.py) define the weight transfer, ribcage counter-turn, lift, head tilt, blink, camera movement and delayed wing extension. Each channel is periodic.
- [figure.py](figure.py), [plumage.py](plumage.py) and [heavens.py](heavens.py) map the colored ellipse replays onto a posed relief, a separate ponytail, feather fans and a celestial pool. Separate paint behind the arms lets the hands move away from the reference silhouette. The moving pearl reflects in the irises and silk.
- [gestures.py](gestures.py) sets the wrist targets and rolls the fingers in alternating directions. [kinematics.py](kinematics.py) solves bounded arm rotations and small wrist offsets over the full cycle. [motion_table.py](motion_table.py) contains the checked solution. Running `python src/kinematics.py` replaces that table after a choreography change.
- [bake_hands.py](bake_hands.py) builds a neutral Mesh Wizard forearm and hand. [anatomy.py](anatomy.py) skins the geometry, shares a ring at the elbow and distributes forearm roll. [hands.py](hands.py) renders the separate nail surfaces, contact shadows and fingertip paths. The far shoulder uses both contours to suppress the old painted rim where the moving upper arm covers it. The hand starts farther out on screen right to keep it clear of the hip.
- [shoulder.py](shoulder.py) rebuilds the skin hidden in the illustration behind her right upper arm. As the elbow rises, the fold moves along the posed side of her rib cage. The shoulder rolls toward the collarbone. The golden fill light follows the arm's rotation, and shadow coverage fades across the joint. The clearest view is 9.15 seconds into the dance, on the left of the picture.
- [orbit.py](orbit.py) registers the figure eight to the actual index positions on beats 2, 6, 10, 14, 22, 26 and 30, counting the opening as beat 0. [filament.py](filament.py) samples an analytic trail across the loop boundary. Each frame can render independently.
- [export_motion.py](export_motion.py), [blender_action.py](blender_action.py) and [blender_light.py](blender_light.py) transfer bone directions, plant the feet, distribute twist and rebuild the light path against the sculpt's fingertips. [upper_twist.py](upper_twist.py) spreads upper-arm roll across twelve extra joints to keep the shoulders rounded. Ordinary animation curves drive the saved objects. Playback needs no script execution.

## Recreate the paint

In Studio, `sources/Moon-Pearl.png` is the selected Silk Sweep portrait with luminous nails. `sources/Silk-Sweep.png` preserves the earlier wrap study. The standalone studies use [ChetasLua's Moonbloom](https://github.com/ChetasLua/moonbloom/tree/41d6cd7acd43dd2da30c48fbdc21867c01d3ba59) at commit `41d6cd7acd43dd2da30c48fbdc21867c01d3ba59`. Place its `ellipse_wallpaper.py` and `LICENSE` in `moonbloom`. Each of the two fits uses 10,000,000 colored Gaussian ellipses at 4320 × 7680 with 128 optimization passes. The final raster is rendered from the saved numbers.

For a new fit, use an available CPU build of PyTorch in the preparation environment along with Pillow, NumPy, OpenCV and Numba. The preparation pass used Python 3.12 and CPU PyTorch. It can download the public [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) weights once. Moonbloom checks the digests for `realesr-general-x4v3.pth` and `RealESRGAN_x4plus.pth`. The fitting pass combines the clean and detailed estimates, restores the reference palette and spends extra samples on the eyes, silk, jewelry and nails.

```sh
python src/prepare.py moonbloom sources/Moon-Pearl.png build/front-sr
python src/fit.py moonbloom sources/Moon-Pearl.png build/front-sr build/front --threads 6
python src/prepare.py moonbloom sources/Opal-Dawn-Rear.png build/rear-sr
python src/fit.py moonbloom sources/Opal-Dawn-Rear.png build/rear-sr build/rear --threads 6 --rear
python src/materials.py moonbloom sources build/paint
python build/front/Opal-Dawn.zip --long-edge 3344 --threads 6 -o build/paint/portrait.png
blender -b --factory-startup -t 2 --python-exit-code 1 -P src/bake_hands.py -- blender/src build/paint/arms.npz
```

To use the delivered front replay directly, substitute `Opal-Dawn-Front-Moonbloom.zip` for `build/front/Opal-Dawn.zip`. Rendering at the working size gives 1881 × 3344. The separate pool, wing and ponytail fits add 650,000, 615,000 and 435,000 ellipses respectively. The wing and ponytail keep their authored alpha channels. Use a fresh target folder for a new build.

## Check the result

```sh
python src/check_art.py build/front/Opal-Dawn.zip build/front/Opal-Dawn.png --prepared build/front/field.npy
python src/check_dance.py paint --samples 3600
python src/check_visibility.py paint --samples 900 --height 1088
python src/check_loop.py build/master/Opal-Dawn.mp4
python src/check_master.py build/master/Opal-Dawn.mp4 paint build/master/music/velvet-orbit-mix.wav
blender --factory-startup -b blender/output/Opal-Dawn-Dance.blend -t 1 --python-exit-code 2 -P src/check_action.py -- action-audit.json --geometry 1 --soft 1
```

The illustration audit independently reconstructs 660 pixels. The motion checks cover bone lengths, digit and arm clearance, frame borders and the posed skin against the torso depth buffer. The visibility check also tracks the underarm fold against the skinned upper arm, including at the loop boundary. The movie checks decode every frame, inspect the seam and audio, then compare selected frames and the stereo score to fresh renders and samples. Depth tests allow the shoulder to join the torso and the far upper arm to pass behind the outer silk seam. The Blender audit samples all 901 poses including the closing key. It checks finger clearance, arm contact beyond the shoulder joint, ponytail and wing clearance, fingertip alignment, planted feet and the return to the opening pose.

## Credits

The [art and music directions](ART-DIRECTION.md) record the selected ImageGen studies and the two original Sound takes created by GPT-6.3 Astra in Codex. The approved take, *Velvet Orbit*, starts at 1.892 seconds in the source WAV. The final 220 milliseconds blend into the pre-roll to make a 15-second cycle. [score.py](score.py) writes 720,000 stereo sample frames at 48 kHz. [pair.py](pair.py) resamples cyclically before AAC encoding.

The [Mesh Wizard](https://github.com/millZach/Mesh-Wizard/tree/4aa3078fbbb62019cfe20c0deb02bda7c43cf436) hand kit is credited in the [model attribution](../blender/src/hands/ATTRIBUTION.md). Its licence files accompany the model. Movement references included [finger rolls](https://www.youtube.com/watch?v=5FuMppADqQg), [figure eights](https://www.youtube.com/watch?v=tCICnGoLq7g), [Tranquil](https://www.youtube.com/watch?v=033pEmNiRP8&t=83s) and [Gummy](https://www.youtube.com/watch?v=VlKE7GrtpgE&t=60s). These were silent visual studies. The dance is keyed by hand and the score is original.
