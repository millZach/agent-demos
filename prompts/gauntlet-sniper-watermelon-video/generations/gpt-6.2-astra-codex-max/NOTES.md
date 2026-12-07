# GPT-6.2 Astra (max) — Build Notes

- **Prompt:** [`gauntlet-sniper-watermelon-video`](../../prompt.md)
- **Model:** `gpt-6.2-astra`
- **Harness:** `codex`
- **Reasoning Effort:** `max`
- **Date:** `2026-11-19`

## Original Build / Review Notes

# Event 5 production notes

GPT-6.2-Astra at max effort made this 20-second shot in Blender 5.2.1 LTS. The first camera looks through a plain optic toward a striped watermelon. The camera pulls back to the firing line, follows a spinning copper prop, then stays with the fruit as its rind and juice fall around the post.

## The range and camera

The 500-yard range is the story setting. I staged the desert, used an uncalibrated optical view, and animated the copper prop on an invented path. The real-cartridge figures and corresponding aiming correction in the frozen brief remain unmet.

The transition out of the glass scales the last optical image into the moving eyepiece. A portrait camera then orbits the shooter, pushes up to the muzzle, follows the prop and settles into a view of the wet timber. The sky, mesas, bushes, gravel, ghillie fibers, glass, copper, cloth and fruit surfaces all originate in the Python scene.

## What breaks

A spherical Voronoi partition cuts the rind into 42 irregular cells. Each cell carries a green surface, pale pith and a separate red inner face. The core holds 87 irregular pieces of flesh, 48 seeds and 1,080 juice beads. Perforated, stretching membranes provide the initial sheets of juice. The animation stretches entry and exit, then eases the debris from slow motion to normal speed over half a second.

I integrated the debris in small time steps, tested solid pairs with a spatial tree, and resolved contacts against the timber and ground. The solver also exchanges momentum between fluid beads and solids. During settlement, the visible solid meshes determine their lowest contact with the ground. Eleven pieces stay attached at the bottom and move with the shuddering post. The falling solids trigger soft impact sounds.

The small collision proxies approximate the irregular cut surfaces. Individual intersections among fast-moving small pieces remain possible. The image still reads as CGI in the desert vegetation and some fragment edges.

## Picture and sound checks

I drew the impact target before building the scene. The first still pass exposed oversized, sharply stepped cliffs and a muzzle cropped out at the shot. The next passes improved the landscape, cloth, copper, optics and fruit. Close inspection caught premature pulp protrusion and a black shading patch on the rind. I corrected both, removed hard edges from overlapping dust, and verified the changes in the movement preview.

I decoded the full 600-frame movement preview, inspected 36 frames across the edit, and checked neighboring frames around the optical transition and fruit breakup. The final contact sheet uses twelve decoded frames of the encoded film. The first frame averages 84.5 on a 0–255 luma scale. The lowest mean frame level is 53.6.

I synthesized the wind, breath, report and reflections, slow-motion wash and wet contacts from oscillators and filtered noise. The spectrogram shows the report at about 5.5 seconds and the concentrated burst around 14 seconds. The AAC audio in the final file measures -16.39 LUFS integrated and -1.43 dBTP.

## Render and delivery

Cycles used the NVIDIA GeForce RTX 5070 Laptop GPU through OptiX with denoising. The 100% size tests at the final sample cap took 1.73–2.92 seconds across representative parts of the film. The final used a 64-sample cap and adaptive sampling. Across 600 frames, the measured average was 1.90 seconds per frame, with 19.0 minutes in the final frame renders.

The finished MP4 decodes to 600 frames, 1080 × 1350, at 30 fps. It contains H.264 yuv420p video and a stereo 48 kHz AAC track. The movie header precedes the media for fast start.

The hardest part was keeping an unbroken fruit surface during entry while letting the exit side open in stages. The optical pullback and low camera tracking move also needed multiple framing passes.
