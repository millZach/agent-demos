# GPT-6.3 Astra (no skill): build notes

- **Prompt:** [`ogre-gatekeeper`](../../prompt.md)
- **Model:** `gpt-6.3-astra`
- **Harness:** `codex`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-28`
- **Skill:** The skill was hidden, and the session log has no mention of it.

## Approach

Scripted cross-sections and surface offsets, with depth taken from the profile and face detail from the portrait. Paint from the sheet was projected onto the model and mixed with procedural grain, stitching and wear. Three 2048 maps hold colour, normals and roughness/metal.

## Deliverables

- [Interactive viewer](index.html) with the walk playing
- [ogre.glb](ogre.glb), the finished model with textures, skeleton and walk
- [viewer.glb](viewer.glb), the same model for the web page, with its textures repacked without loss to fit the site's 15 MB file limit
- [src](src), the run's own 36 script files. Paths were replaced with `/path/to/ogre`.

The Blender working file is not in this archive.

## Checked by a separate agent

- The walk loops with no gap, and the feet stay on the ground.
- Every vertex is weighted, with at most 3 bones each.
- In the walk the beard passes into the chest in 18 of 24 sampled frames. The lantern and keys cross the skirt.
- Nothing tore or collapsed in run, reach, crouch and twist poses.
- Four reviewers who did not know which build was which gave it 24.6 out of 40 on average.

What we saw:

- The colours and gear are the closest to the picture.
- Open slits show beside both eyes, with a hard crease running to the ear.
- The fingers look like separate tubes pushed into the palm, with a hard paint edge at the knuckles.
- The bare shoulder is squarer than in the picture, with a visible line where the arm meets the chest.
- He can turn his eyes, but he cannot blink or open his mouth.

## The agent's own notes

### Ogre gatekeeper

**49,808 triangles** · 1 skinned mesh · 1 material · 52 bones · 2.72 m tall at rest

I shaped the original mesh with scripted cross-sections and surface offsets, using the profile for depth and the portrait for facial details. I placed the pauldron on his left and the lantern and knee guard on his right. I combined paint from the supplied sheet with procedural grain, stitching, wear and cavity shadows. Both files embed three 2048 × 2048 maps for colour, tangent normals and packed roughness/metallic.

#### Playback

Open the Blender 5.2 file and press **Space**. For posing, enable viewport overlays and switch the selected Gatekeeper armature to Pose Mode. The working mesh retains 18,856 editable quads.

**Walk** runs in place at 24 fps over frames 1–32. Frame 33 repeats frame 1. In game, loop the 1.333 s clip and move forward at about 0.756 m/s to match the stride.

#### Checks and limits

I played the working file and reimported the GLB into a clean scene. Both loops closed exactly. Game performance remains untested.

The skirt and hanging gear use bones and may clip during deep bends. Small studs and fingertips show facets up close. Some shading from the painting remains in the colour map. The eyes can turn independently, but the snarl is fixed.
