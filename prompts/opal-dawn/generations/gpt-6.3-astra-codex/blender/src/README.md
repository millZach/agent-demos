# Opal Dawn • Blender source

This folder builds the original 29-year-old character as editable geometry in Blender 5.2. The portrait, alternate over-shoulder pose and small looping motion are independent of the separate film and its motion transfer.

## Build the standalone character

Run these commands from the directory containing `src`. The build uses factory settings, two CPU threads and the bundled hand and forearm geometry. It needs no network, textures, external libraries, add-ons or reference images.

```text
blender -b --factory-startup -t 2 --python-exit-code 1 -P src/make.py -- --hands src/hands --out output --gallery --motions --save --glb
```

The build writes `output/Opal-Dawn.blend` and `output/Opal-Dawn.glb`. Keep both licence notices from `src/hands` with any redistributed models. The native scene starts on action 02, the Moon Pearl portrait. The GLB stores that pose on its default joints, independently of playback. It includes all three takes. The gallery is excluded from the GLB.

For a clean, isolated rig and portrait pose with no action, expression drivers or gallery, use a separate target directory.

```text
blender -b --factory-startup -t 2 --python-exit-code 1 -P src/make.py -- --hands src/hands --out snapshot --save
```

The two source inputs in `src/hands` are licensed geometry and pose arrays and the helper module from Mesh Wizard. See [the attribution](hands/ATTRIBUTION.md). All other geometry, paint, lighting, controls and studies are authored in these scripts. Distances in the construction routines are millimetres. The emitted Blender and glTF meshes use metres.

## Verify files in clean processes

The Blender audits reopen each file, inspect the skinned meshes, weld exact interchange duplicates for the skin boundary test and sample six action states. The native audit also records vertex samples for comparison with an independent CPU evaluator.

```text
blender -b --factory-startup -t 2 --python-exit-code 1 -P src/reopen.py -- output/Opal-Dawn.blend --audit --out checks
blender -b --factory-startup -t 2 --python-exit-code 1 -P src/reopen.py -- output/Opal-Dawn.glb --audit --views pbr --out checks --samples 9
blender -b --factory-startup -t 2 --python-exit-code 1 -P src/clearance.py -- output/Opal-Dawn.blend checks/clearance.json --all-soft
blender -b --factory-startup -t 2 --python-exit-code 1 -P src/clearance.py -- output/Opal-Dawn.glb checks/clearance-glb.json --all-soft
python src/portable.py output/Opal-Dawn.blend output/Opal-Dawn.glb
python src/software_view.py output/Opal-Dawn.glb --out checks --landmarks checks/landmarks.json
```

The clearance pass checks arm surfaces, both hands and their horizontal camera margins for every frame of the loop and both stills. It excludes the first 65 mm of each upper arm at the shared shoulder joint. The core test compares each arm with the torso, thighs and wrap. Add `--soft` for sampled ponytail and feather checks or `--all-soft` for those surfaces on every frame. These options also check the ponytail against both wings, the torso and the wrap. The checks concern the named surfaces and do not establish that other layers never touch.

Use Python 3.14 or later for the compressed-file scan. The scanner reads the complete decompressed file, including saved workspace metadata. The builder resets file-browser state and writes renders to the relative path `//renders/opal_`. To clear saved browser locations in another native copy, use a different destination filename.

```text
blender -b --factory-startup -t 2 --python-exit-code 1 -P src/portable.py -- snapshot/Opal-Dawn.blend snapshot/Opal-Dawn-clean.blend
```

The optional software viewer uses NumPy, SciPy, Numba and Pillow in a separate Python environment. It independently applies glTF inverse binds, sparse morphs and four joint weights per point, renders diagnostic previews and compares sampled world-space positions. Its simple lighting differs from Blender. The exporter checks secondary material slots because some versions of Blender can fill those glTF colour accessors with white.

## Optional proof images

```text
blender -b --factory-startup -t 2 --python-exit-code 1 -P src/reopen.py -- output/Opal-Dawn.blend --views portrait --out output/proofs --samples 8 --scale .8888889
blender -b --factory-startup -t 2 --python-exit-code 1 -P src/reopen.py -- output/Opal-Dawn.blend --views character,face,hands,reverse-hands --out output/proofs --samples 5 --scale .85
blender -b --factory-startup -t 2 --python-exit-code 1 -P src/reopen.py -- output/Opal-Dawn.blend --views sides,hands-clean,dress,expressions,loop --out checks/reread --samples 2 --scale .69
python src/portable.py output/proofs
```

An output folder passed to `portable.py` scans its PNGs. The capture code suppresses Blender’s default source filename stamp before saving.

`measure.py` takes the supplied front illustration, a portrait proof and a JSON output name. It compares corresponding painted areas in Lab after subtracting the common median offset. It requires Pillow and NumPy. The reference pictures are excluded from the build. Supply the original image locally to repeat that comparison.

```text
python src/measure.py Moon-Pearl.png output/proofs/Opal-Dawn.png checks/medians.json
```

## Optional pose tests

The exercise script creates two temporary actions in a separate process. It never writes to the source scene. The gait is a 24-frame in-place walk with a duplicated endpoint. The extra movements are diagnostic and are excluded from the portrait deliverables. The second command below uses the optional checker included in a separate copy of Mesh Wizard.

```text
blender -b --factory-startup -t 2 --python-exit-code 1 -P src/study.py -- output/Opal-Dawn.blend --hands src/hands --out checks/exercise --glb --render --fit
blender -b --factory-startup -t 2 --python-exit-code 1 -P Mesh-Wizard/scripts/clip_check.py -- checks/exercise/study.glb 9
```

The full checker can take considerable time on a detailed model. Its rest-pose pass considers thousands of individual pieces, including the many intentionally layered feathers, jewellery mounts, facial details, garment folds and hair strands. Inspect the reported positions from the intended camera angle.
