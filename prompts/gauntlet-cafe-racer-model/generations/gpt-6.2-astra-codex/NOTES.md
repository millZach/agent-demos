# GPT-6.2 Astra (xhigh) — Build Notes

- **Prompt:** [`gauntlet-cafe-racer-model`](../../prompt.md)
- **Model:** `gpt-6.2-astra`
- **Harness:** `codex`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-11-17`

## Original Build / Review Notes

# Orliss Clubman 650

A fictitious British club racer in oxblood stove enamel, polished aluminium and stitched brown leather. The side boards carry competition number 62. Orliss is the motorcycle maker and Valeway is the tyre maker.

## The motorcycle

- The two axle centres are 1.400 m apart and 0.329 m above the ground. The fork stanchions rake back approximately 24 degrees from vertical. Front and rear have 19-inch-class aluminium rims, 40 tangential wire spokes and separate spoke nipples. The two-cross pattern alternates pull direction at each flange.
- A duplex cradle carries the forward-canted parallel twin. Separate black barrel fins and alloy head fins surround the studs, plugs and pushrod tubes. Each carburettor has its own rolled inlet trumpet, float bowl and fuel line. A port-to-tail colour gradient gives the exhaust its straw, violet and blue temper colours.
- The final drive follows two external tangents and two pitch circles. It has 40 rear teeth, 17 front teeth, alternating link plates, rollers and peened pins. The left primary case conceals the countershaft end. The right timing chest has a cast-in maker's mark.
- Tank cross-sections widen at the shoulder and indent at each knee. A second surface follows the alloy shell to form the enamel crown. The brass tank cartouches, two gold coachlines, leather cinch and stitch geometry follow the bodywork. Rear-set controls, saddle welt, spring wire and mudguard stays use measured paths.
- The tyre grooves are cut into the carcass mesh. A second surface finish dusts the tread blocks, leaving the recessed cuts darker. Wheel sidewalls carry raised lettering. The headlight contains a reflector, bulb envelope, filament and a fluted optical surface. The clock faces have individual graduations, a speedometer odometer, a tachometer redline and vermilion needles.
- The build contains **1,009 motorcycle mesh objects and 564,072 evaluated triangles**. Studio and camera objects are excluded. The GLB contains all 1,009 motorcycle meshes. Blender keeps the studio, procedural surface finishes, five cameras and the keyed orbit. Interchange viewers approximate Blender's procedural shaders with the exported material properties.

## Proportion study and revisions

The National Motorcycle Museum documents a 649 cc Triton with a duplex cradle, telescopic forks, twin carburettors, drum brakes and a 56.5-inch wheelbase. Its long tank, low clip-ons, rear-set pegs and alloy rims informed the side elevation. The badge, tank sections, colours, dial faces, side boards and chassis geometry were drawn for this entry. [National Motorcycle Museum, 1960s Triton](https://nationalmcmuseum.org/2019/09/20/1960s-triumph-triton-cafe-racer/)

1. Six initial views showed a clean side silhouette but a hard studio horizon, a frame stay over the number board and a timing cover that read as a blank disc. I curved the cyc, moved the boards onto outboard mounting bosses, detailed the castings and added the front brake's twin-leading-shoe linkage.
2. Six new views revealed the broadside camera crossing the first cyclorama wall and the rear mudguard obscuring half the registration. I enlarged the cyclorama, extended the lamp bridge, cut deeper staggered tread grooves and shifted the camera target for head-on views.
3. A third set confirmed the clear registration, wheel tread and complete broadside silhouette. I adjusted the distant cream paper exposure, moved the cockpit camera toward the rider's right shoulder and changed the polished-metal reflections.
4. The fourth set confirmed the final views. I reduced the watch-glass reflection before the full-resolution render so the black dial printing stayed readable.
5. A native-resolution front-wheel crop exposed an inboard offset on the near-side tyre lettering. A further wheel proof confirmed the corrected Valeway moulding. I reduced the steering-damper knob diameter to leave the dial faces clear, added the registration plate's spacer and retaining screws, and corrected the lacing phase. Reading the exported nipple geometry confirmed 40 individual nine-degree stations on each rim before the final production run.

The hardest part was making the fin edges, spokes and nearly mirror-polished cases read together. Thin highlights disappeared against broad white reflections. The final studio uses large softboxes, a cream floor bounce and narrow black reflection cards. The camera makes one full orbit at a constant angular speed, with a gentle change in distance to keep the bike framed through the narrow end views.

## Rebuild and verification

Run `blender -b --python build.py` in this directory. The script starts with an empty scene, builds the component collections, converts the generated instrument and body lettering to meshes, exports the GLB, adds the photographic studio and saves the Blender file. There are no external assets.

Cycles identified **NVIDIA GeForce RTX 5070 Laptop GPU, OptiX**. Only the OptiX device was enabled. A 1080 × 1350 timing frame took **5.81 seconds at 96 samples**, including initial scene synchronization and Open Image Denoise. The four 2160 × 2700 photographs use 160 samples. Animation frames use 96 samples with a fixed seed and adaptive sampling. Blender ran in background mode at below-normal priority.
 
During a restart, a previous launcher started an orbit child just as the launcher was stopped. It overlapped the next production pass. I identified the surviving process from the frame timings and parent IDs, stopped both jobs, moved every ambiguous frame out of the production sequence and verified zero project renders. I then added an operating-system lock held by Blender itself and restarted the complete final orbit at frame 1.

The GLB's convex hull was projected through every one of the 360 camera poses. The narrowest horizontal clearance was 23.51 pixels. The minimum bottom clearance was 122.58 pixels. Both exported tyre meshes reach z = 0 to floating-point precision. The seamless surface lies 1 mm below that datum. A fresh Blender session imported the GLB and reproduced all 1,009 meshes and 564,072 triangles.

## Final measurements

| Deliverable | Measured result |
| --- | --- |
| Hero and three detail photographs | Four PNGs at 2160 × 2700, visually inspected after rendering |
| Stills render time | 6 min 03 s in the retained production pass |
| Turntable render time | 31 min 29 s, averaging 5.24 s/frame across 360 frames |
| Entire window from full-size timing test to last render | 49 min 51 s, including restarts and diagnostic time |
| Video | 1080 × 1350, 30 fps, 12.000 s, H.264, yuv420p, fast-start metadata |
| Audio | Stereo AAC, 48 kHz, 12.000 s, decoded digital peak of zero |

I decoded the finished MP4 end to end and inspected 24 evenly spaced frames from the decoded video, as well as larger head-on, profile and rear views. The largest adjacent-frame change was 1.041 times its local median, and the loop seam was 1.000 times its local median. I saw no clipping, floating tyres or abrupt lighting changes in those views. The Blender file is the material reference for the enamel, brushed surfaces and optical glass.
