# Claude Opus 5.6 (improved skill): build notes

- **Prompt:** [`swamp-gecko`](../../prompt.md)
- **Model:** `claude-opus-5-6`
- **Harness:** `claude-code`
- **Reasoning effort:** `xhigh`
- **Date:** `2026-12-28`
- **Skill:** It loaded the improved skill.

## Approach

A 676,000-vertex sculpt made by code and checked against real gecko photos over four clay rounds. A new low-poly mesh was built over it, then baked, painted, rigged and tested in hard poses.

## Deliverables

- [Interactive viewer](index.html) with the walk playing
- [gecko.glb](gecko.glb), the finished model with textures, skeleton and walk
- [src](src), the run's own 31 script files in their original folder layout. Paths were replaced with `/path/to/gecko`.

The Blender working file is not in this archive.

## Checked by a separate agent

- The walk loops with no gap between the last and first frame.
- Every vertex is weighted, with at most four bones each.
- Two reviewers who did not know which model made it gave it 32.8 out of 40 on average. Its ranks were 2nd and 1st of five.

What we saw:

- The body is one continuous skin.
- It was also loaded and walked in Godot 4.7.2 by the agent.
- The pattern smears a little at the neck.
- The toes look blocky up close.
- Lifting a back leg very high crumples the thigh.

## The agent's own notes

### Swamp gecko: build notes

| | |
|---|---|
| Triangles | **4,522** (3,016 vertices as exported) |
| Draw calls | 1 (one mesh, one material) |
| Textures | 2048 colour, 1024 normal, 1024 occlusion/roughness/metal, all inside the GLB (3.6 MB) |
| Skeleton | 51 bones, at most 4 per vertex |
| Clips | `Walk` 0.93 s loop, `Idle` 4.0 s loop |
| Size | 1.23 m long with tail, 0.71 m wide, 0.44 m tall at 1 unit = 1 m |

#### Using it

- Both clips play in place. **Turn looping on in your engine**; glTF has no loop flag.
- Move it forward at **0.241 m/s** at normal playback speed so the feet don't slide. Scale both together.
- It faces +Z in the GLB and −Y in Blender. The origin is on the ground under the body.
- The normal map suits Unity, Godot and Blender. For Unreal, flip its green channel.
- To animate more in `gecko.blend`, pose the bones in the `Controls` collection (`ik_hand`, `ik_foot`, `pole_…`) for the
  legs and the `Deform` bones for everything else. Jaw, both eyelids, eyes, tongue (3), tail (6), toes and belly all have bones.

#### Design decisions

You were away, so these are my choices. All can be changed.

- **Build:** four legs, low squat, belly nearly on the ground. A real gecko's body plan, pushed towards a toad.
- **Face:** oversized amber eyes with slit pupils, set high like a frog's. The smile runs almost to the back of the head,
  and the tongue hangs out in both clips. Real leopard and fat-tailed geckos have eyelids, so it can blink.
- **Tail:** fat, ringed with creases and carried off the ground with the tip curled up, so it reads from behind, where a
  third-person camera sits.
- **Colour:** moss green with dark saddles and a banded tail, cream belly, apricot toes, and bits of duckweed stuck to its back.
- **Toes:** four per foot instead of five. They read better at this size and cost fewer triangles.
- **Size and detail:** you didn't name an engine, size or budget. I assumed a mid-distance third-person camera and kept it under 5,000 triangles.
- **Extra:** the `Idle` clip (breathing, blinks, a look around, a toe tap, a nose lick) wasn't requested.

#### How it was made

1. Sculpted as a 676,000-vertex shape from code, in four rounds of clay renders checked against 12 real gecko photos.
   The photos were reference only; none is in the model or textures.
2. Built a new low-poly mesh over it, with edge loops planned for the joints, eyes, mouth and tail.
3. Unwrapped it, baked the sculpt's bumps and shading onto it, and painted the colours in 3D.
4. Rigged it, pushed the joints to extreme poses, fixed what broke, then animated it.

The scripts are the real source: `src/work`, with the commands in `src/tools`. The
sculpt is also inside `gecko.blend`, hidden.

#### What was checked on the final files

- Khronos glTF validator: 0 errors, 2 harmless warnings (tangents are generated at load; the mesh sits under the skeleton).
- Clean re-import into Blender 5.2: size, facing, weights, textures and both clips are correct.
- Godot 4.7.2: imports, plays both clips and walks forward. This ran on a software renderer, so it says **nothing about frame rate**.
- Walk: no jump at the loop point; planted feet slide 0.0 mm per frame, measured over the first 70% of each step.
- **Not tested:** Unity, Unreal, your game, or speed on a real graphics card.

#### Known faults

- Toes dip 1 to 2 mm below the floor as they peel off in the walk.
- Lifting a back leg very high crumples the skin behind the thigh a little. The walk doesn't go that far.
- The back ankles are short and fat, and show a fold when they bend.
- Toes, brow and lip look angular in a close-up. This is a third-person model, not a cutscene one.
- The tongue rests on the lip by touching into it slightly. The contact is hidden.
- The highlight painted on each eye turns with the eye instead of staying with the light.
- There is one level of detail. For crowds, make a lighter version.
