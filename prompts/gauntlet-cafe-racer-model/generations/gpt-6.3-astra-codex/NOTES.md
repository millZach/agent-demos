# GPT-6.3 Astra (max) · Model Gauntlet v2

[Event prompt](../../prompt.md) · `gpt-6.3-astra` · Codex · `max` · 2026-12-12

Windows 11, Intel Core Ultra 9 275HX, NVIDIA GeForce RTX 5070 Laptop GPU · 88 min 6 s

A 1960s-style café racer built in Blender with Python, shown in a studio turntable and four stills.

The archived scene uses a relative file browser directory for privacy. The four PNGs omit the saved scene path. All scene objects and image pixels are unchanged.

[Blender build script](https://github.com/millZach/agent-demos/blob/main/prompts/gauntlet-cafe-racer-model/generations/gpt-6.3-astra-codex/build.py) · [Studio and camera](https://github.com/millZach/agent-demos/blob/main/prompts/gauntlet-cafe-racer-model/generations/gpt-6.3-astra-codex/studio.py) · [Render script](https://github.com/millZach/agent-demos/blob/main/prompts/gauntlet-cafe-racer-model/generations/gpt-6.3-astra-codex/render.py)

[12-second turntable](https://github.com/millZach/agent-demos/blob/753c6dabc9f811efb5b3fc5f53dc07ef319826fd/prompts/gauntlet-cafe-racer-model/generations/gpt-6.3-astra-codex/turntable.mp4) · [Blender scene](https://github.com/millZach/agent-demos/blob/753c6dabc9f811efb5b3fc5f53dc07ef319826fd/prompts/gauntlet-cafe-racer-model/generations/gpt-6.3-astra-codex/bike.blend) · [glTF model](https://github.com/millZach/agent-demos/blob/753c6dabc9f811efb5b3fc5f53dc07ef319826fd/prompts/gauntlet-cafe-racer-model/generations/gpt-6.3-astra-codex/bike.glb)

---

# VEYRN Linnet 650 TT

A British club racer as it might have stood in 1967. I chose a narrow bottle-green silhouette, a brushed tank with a polished wing badge, oxblood pleats, restrained gold lining and an ivory 67 roundel. VEYRN, Linnet and the Hartfell Sprint TT tyres are invented. Every part, letter, surface, light and camera comes from the Python source here.

## Model

- **2,684 named bike meshes in 14 collections, 1,370,434 evaluated triangles.** These counts exclude the photographic set. The GLB census matches both counts. The model measures 2.064 m long, 0.741 m wide and 1.087 m high. Wheelbase is 1.400 m.
- The chassis uses twin welded loops, 26.1° of fork rake from vertical and a gently canted parallel twin. Each 40-spoke wheel uses staggered flange drillings and alternating leading and trailing spokes in a two-cross lace. The front rim has a 19-inch nominal diameter, the rear 18. Both road crowns follow a repeating 64-pitch pattern.
- The 106-link chain runs on 19- and 40-tooth sprockets. The centre distance is solved from the 5/8-inch pitch and the two external tangents. The crankcase is relieved behind the primary cover for the front run. The carburettors, clip-on controls, cable runs, front brake balance links and shock spring helices are individual geometry.
- Knee bays and panel edges are evaluated on a common tank surface. Oxide colour is interpolated along the swept headers. The fluted lamp glass encloses a hollow silver dish, bulb and coiled filament. Dial strokes, odometer rollers and raised sidewall legends use my own small vector alphabet. No photographs, downloaded files, generated assets or font files are embedded.
- For proportion and construction I consulted descriptions of a [1960s twin with a racing tank, drum and twin carburettors](https://www.mstauctioneers.co.uk/catalogue/lot/66b246d633ded2de02189609dd7bb4bd/e4b6793ad336f83efb7e0cd36cad0205/timed-online-auction-of-vehicles-including-classic-cars-lot-26/) and a [650 with a Featherbed frame, alloy rims and twin-leading-shoe brake](https://www.handh.co.uk/auction/lot/291-1972-triton-650/?lot=57107&sd=1). The imagery and dimensions here are original.

## Build and playback

Use Blender 5.2.1 in background mode. Run each command separately with the process priority set below normal, from this directory. The build starts with factory-empty data, exports the motorcycle alone, then adds the studio and saves the native scene. The render driver reads that saved scene.

```
blender -b --python build.py
blender -b bike.blend --python render.py -- benchmark 64
blender -b bike.blend --python render.py -- stills 144
blender -b bike.blend --python render.py -- spin 64 1 360
```

The camera circles the stationary bike at a height of 739 mm. Its focal length and film shift follow a smoothed, cyclic fit to the evaluated geometry. One degree separates consecutive frames, including the return to frame one. The camera moves through a cylindrical cream cyclorama lit by six rectangular sources and black reflection flags. The three details use separate focus distances and apertures.

## What changed during testing

1. Checked the rolling chassis, engine and body from the side, front quarter, rear quarter and both mechanical detail positions. The front and rear tyres read as roughly half the wheelbase in diameter. The rear guard cut through the plate, and bright ground reflections flattened the metal.
2. Shortened the rear guard, moved the bracket, added negative fill, then checked both profiles, front, rear quarter and all three details. The clocks were too dark and the near grip crossed the emblem.
3. Revised the clock glass and inspected the drive, side stand, cables, tank, dials and both ends of the bike. The hardest part was fitting the chain, stand, forks, controls and twin exhausts together without spoiling the slim side view. A mesh contact check exposed chain and frame crossings and isolated fasteners.
4. Moved the chain inboard, machined its clearance, reshaped the frame around it, moved the stand pivot, rerouted cables, gave fasteners shanks, wrapped the badge wings onto the tank and compared four hero angles. The front reflector still looked flat.
5. Opened the reflector face, corrected winding on the rim, tyre and wings, and timed a full-size frame. Checked a 30-view orbit sheet and the first full-resolution exports.
6. Tuned the grip and badge heights, softened the floor reflection, added tank isolators and checked the cockpit and profiles again. A bounds check on the GLB found the ends of two stand welds up to 2.32 mm below the shoe.
7. Trimmed the welds to the shoe plane, increased the profile resolution of the cases and fins, detailed the oil and fuel fittings and adjusted depth of field and rider framing. Inspected all four compositions and rebuilt the two model files. The evaluated contact graph joined every bike mesh using a 0.36 mm tolerance on each surface. The lowest exported height is zero.
8. At final resolution, the straight rear frame revealed a small dark triangle across the Y on the registration plate. I stopped that pass after 161 frames, cut the end of the stay parallel to the plate, asserted a recessed end in the build and inspected the rear and both rear quarters. I rebuilt both models and restarted the full orbit to keep every frame consistent.

## Rendering and checks

I used Blender 5.2.1 LTS in background mode at below-normal process priority, with a single **NVIDIA GeForce RTX 5070 Laptop GPU** selected through OptiX. Cycles used a fixed random seed, seven total bounces and Open Image Denoise with albedo and normal passes. I kept one renderer active at a time. The optional HIP probe printed a driver warning on this NVIDIA machine. The selected device was confirmed in each render log.

| Measurement | Result |
| --- | --- |
| 64-sample benchmark at 1080 × 1350 | 6.904 s cold, 4.091 s mean for the next three views |
| Final 360-frame pass | 2,281.376 s elapsed, 6.337 s/frame including camera changes and file output |
| Hero and three details at 2160 × 2700, 144 samples | 64.535 s, 61.254 s, 58.308 s, 53.689 s |
| Final sequence and four stills | About 42 minutes |
| Full-size rendering including earlier stills and the superseded 161 frames | About 57 minutes, inside 90 minutes |

I inspected the four final PNGs and the front, side, rear and intermediate angles of the encoded loop. The 360 source frames are distinct. The smallest measured camera margin was 4.31%. Across all 360 decoded frames, adjacent mean luma changed by less than one level on a 0–255 scale. The loop seam had a mean absolute pixel change of 7.88 compared with 7.56 for the next step. I saw no abrupt brightness changes, image-edge cuts, distracting render noise or detached parts in the inspected views.

The distribution file is **12.000 seconds at 30 fps**, H.264 High in yuv420p at 1080 × 1350 with Rec. 709 colour, a silent 48 kHz stereo AAC stream and the fast-start metadata atom ahead of media data. FFmpeg decoded it without errors. All 576,000 decoded stereo sample pairs were zero.

For a repeat encode, use `encode.ps1` with the FFmpeg and FFprobe executables on PATH or supply their paths with the two named parameters. `validate.py stills turn` checks the saved model census, source images, orbit and timings. `audit_movie.py` checks the final MP4, frame transitions, atom ordering and silence.

## Limits

This is a static exterior model. Bearings, engine internals, compression travel and steering lock are not simulated. Shared interfaces such as welds, studs, hose ends, gaskets and cast mounting bosses overlap deliberately. The contact audit checks proximity and potential crossings. It is not a machining tolerance analysis. The GLB carries the geometry, standard PBR material values, glass transmission and header colours. Blender retains the fine procedural grain, wear, finish variation, lighting and camera. Chrome and glass in a GLB viewer depend on the viewer's environment maps and transmission support.
