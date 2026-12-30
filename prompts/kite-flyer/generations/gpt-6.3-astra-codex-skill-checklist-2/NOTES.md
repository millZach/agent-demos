# GPT-6.3 Astra (checklist, run 2): build notes

- **Prompt:** [`kite-flyer`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-29`
- **Skill:** It loaded the checklist.

## Deliverables

- [Interactive viewer](index.html) with the walk and the hand poses
- [kite.glb](kite.glb), the finished model with textures, skeleton and both clips
- [src](src), the run's own 30 script files. Paths were replaced with `/path/to/kite`, and older copies the run kept are left out.

The Blender working file is not in this archive.

## Checked by a separate agent

- Built with the checklist. The face, arms and relaxed hands people liked best of the first six.
- Two reviewers who did not know which build was which gave this setup 5.4 out of 10 for hands and 7.1 for everything else, averaged over its two runs.
- It was not tested in a game engine.

## The agent's own notes

### Kite flyer

I built the mesh and FK rig from the turnaround in Python and Blender 5.2. Each forearm, palm and set of fingers share one skin. The 64 joints include three per digit, plus face, hair and belt controls. Standing height is 1.80 m.

**47,949 triangles** across two GLB meshes. The painted character uses 25,002 and the inverted outline uses 22,947. Keep backface culling and `KHR_materials_unlit` enabled. Both files embed the 2048² painted atlas.

#### Playback at 24 fps

**Walk** opens ready to play. Loop frames 0–23 in place. Frame 24 matches frame 0. Move forward at about 1.18 m/s.

Select **Hands** in Kite’s Action Editor and set End to 66. Each half-second hold leads into a six-frame transition.

| Both hands | First frame | Hold through |
| --- | ---: | ---: |
| Open wide | 0 | 12 |
| Fists | 18 | 30 |
| Point | 36 | 48 |
| Relax | 54 | 66 |

#### Limits

I favored the front pose, leaving hands edge-on in profile. Compared with the sheet, the locks are denser and warmer, eyes brighter, ears simpler and profile smile shorter. The jacket has rounder shoulders, straighter hem and darker shadows. Folds and laces are more regular, knuckles and soles more angular. The reel sits farther out.

Hidden skin is omitted. The neck joins under the jaw. Hair roots, clothing edges and fasteners overlap. For extreme poses, check cuffs and collar, lift the pouch over the thigh and keep the hand clear of the reel. Both clips passed playback checks in Blender. Engine performance is untested.
