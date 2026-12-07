# Gemini 4 Neon (xhigh) — Build Notes

- **Prompt:** [`gauntlet-sniper-watermelon-video`](../../prompt.md)
- **Model:** `gemini-4-neon`
- **Harness:** `cursor`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-11-20`

## Original Build / Review Notes

# Sniper Shooting a Watermelon at 500 Yards — Model Gauntlet Event 5 Notes

## Real External Ballistics (.308 Winchester 175 gr Match HPBT)
Computed via RK2 numerical integration (`scene/ballistics.py`, `dt = 0.0002 s`) with quadratic aerodynamic drag in warm desert air ($\rho \approx 1.16\text{ kg/m}^3$, $k = 0.00072\text{ m}^{-1}$, matching G1 BC $\approx 0.496$):
- **Cartridge & Projectile:** `.308 Winchester` (7.62×51mm), 175-grain (11.34 g) copper-jacketed open-tip match boat-tail (HPBT), 7.82 mm diameter, 31.5 mm length, 1:10" (0.254 m) right-hand rifling twist.
- **Range to Target:** 500 yards = **457.20 m** (weathered wooden post top at $Z = 1.050\text{ m}$, watermelon center at $Z = 1.180\text{ m}$).
- **Muzzle Velocity ($v_0$):** **810.0 m/s** (2,657 fps), bore height $Z = 0.340\text{ m}$, sight height 52 mm above bore.
- **Time of Flight:** **0.6682 s** to front rind / **0.6685 s** to watermelon center.
- **Impact Velocity & Energy:** **582.8 m/s** (1,912 fps, Mach 1.67) delivering **1,926 Joules** (1,421 ft-lbs) of kinetic energy.
- **Bullet Drop:** **1.970 m** total drop from bore line at 500 yards (0.065 m at 100 yards).
- **Scope Holdover (100-yard zero):** **3.14 MIL** (10.8 MOA), placing the main FFP crosshair **1.44 m above** the watermelon center while the 3.14 MIL open holdover bracket frames the sunlit watermelon cleanly at 500 yards.
- **Trajectory Apex:** $X = 322.9\text{ m}$, $Z = 1.41\text{ m}$.
- **Rifling Spin Rate:** **3,189 rev/s** (191,339 RPM), visibly rotating in extreme slow motion (~650× slow-mo during penetration).

## Watermelon Fracture & Physics Simulation (`scene/watermelon_sim.py`)
Built 100% deterministically in Python/NumPy at adaptive `0.00005 s`–`0.0025 s` substeps with zero external plugins:
1. **Smooth Voronoi-Bisected Solid Rind Shards:** An intact high-resolution ellipsoid (`48×32`) is clipped by exact Voronoi half-planes (`bmesh.ops.bisect_plane`) into 1 bottom base cup (remains seated on the wet wooden post) + 20 curved solid rind shards, each constructed with 3 distinct material layers (smooth UV-mapped striped green rind exterior, pale fibrous white pith fracture wall, and wet crimson inner flesh lining).
2. **Hydrostatic Pre-Rupture Bulge:** During frames `385–402` (bullet entering and crossing the melon), a vertex shape key expands the intact melon radially and domes the exit face outward as entrance back-spatter erupts.
3. **Angular Fractured Flesh & Seeds:** 56 irregular crystalline crimson flesh chunks (generated via 8-plane `bmesh.ops.bisect_plane` + convex hull clipping with subsurface scattering and cellular Voronoi bump) plus 75 glossy black teardrop seeds.
4. **Fluid Droplets & Backlit Mist:** 420 dynamic refractive crimson juice droplets (entrance back-spatter cone, exit jet cone, and radial crown spray, velocity-elongated up to 1.85× while airborne and flattening into wet splats on ground contact) plus 8 sculpted backlit volumetric pink-red juice mist clouds whose density fades smoothly (`6.2 -> 0.0`) by frame 484.
5. **Collision & Settling:** Every shard, flesh chunk, seed, and droplet resolves pairwise chunk-to-chunk impulse repulsion, cylindrical collision against the weathered wooden post (which shudders with damped 15 Hz recoil and darkens with animated juice wetness), and exact bounce/friction/settling against the procedural desert heightfield `ground_height_at(x, y)`, kicking up 14 golden desert dust puffs on landing.

## Procedural Cinema Audio (`audio/synth_audio.py`)
Synthesized 100% from scratch in 48 kHz stereo Python/NumPy: arid desert wind gusts, sniper inhale/exhale breath (`3.15–5.28 s`), metallic match trigger break (`5.465 s`), supersonic `.308` crack + sub-bass concussion boom + multi-tap desert canyon echo tail (`5.50 s`), slow-motion aerodynamic bullet Doppler whoosh (`6.0–13.4 s`), hydrostatic entry thump + wet explosive burst (`12.85–15.6 s`), and 36 timed debris thuds and wet droplet patters (`14.7–18.5 s`).
- Verified visually via `audio/audio_spectrogram.png` and EBU R128 loudness check on `final.mp4`: **-16.3 LUFS** integrated, **11.7 LU** LRA.

## Render Device, Performance & Workflow
- **Render device:** `GPU BACKEND: OPTIX USING: ['NVIDIA GeForce RTX 5070 Laptop GPU'] DENOISER: OPTIX`
- **Workflow completed:**
  1. Rendered `target_impact.png` first (1080×1350 @ 96spp), critiqued and iterated on fracture realism.
  2. Completed four test rounds of 8 diagnostic keyframes across all four beats (fixing sunny-16 exposure, sun azimuth out of berm shadow, smooth `bisect_plane` Voronoi shards, angular flesh chunks, mid-range terrain swale + razor-fine 0.045 MIL FFP reticle for 500-yard watermelon visibility, volumetric muzzle flash alignment, spotting scope placement, and deeper rifling grooves).
  3. Rendered a full 20-second low-resolution animation preview (`preview_anim.mp4`, 360×450 @ 12spp) and inspected a 16-frame continuity strip, catching and fixing bullet-relative camera push-in tracking and smooth mist density dissipation before committing to the final render.
- **Final 600-frame render (`1080×1350`, 30 fps, 40 samples, adaptive threshold 0.02, `volume_step_rate = 3.5`, `use_persistent_data = True`):**
  - Total time: **5,642.4 s (94.0 min)** — **9.40 s/frame** average (well under the 2.5-hour budget; scope/bullet frames ran ~2.8–4.5 s/frame, peak volumetric burst ~15–22 s/frame).

## What Was Hardest
- Making a real 0.26 m watermelon clearly visible through a scope at true 500-yard scale (457.2 m) while holding an accurate 3.14 MIL above it — required adding a subtle mid-range desert basin swale, clearing rocks/scrub from the central sightline corridor, dialing desert haze density carefully, and authoring a razor-fine 0.045 MIL etched FFP reticle with an open holdover bracket at `-3.14 MIL`.
- Achieving photoreal fractured watermelon geometry (smooth curved striped exterior with crisp white pith walls and angular broken crimson interior chunks) plus collision-free bouncing/settling in pure Python without sawtooth polygon artifacts.
- Keeping the 31.5 mm spinning `.308` bullet continuously centered in frame through the transition from the muzzle shot into macro slow-motion tracking and onto the watermelon without a cut.

## Known Issues
- During the brief pre-impact pullback (`frames 372–380`), the camera sweeps quickly from macro bullet tracking to wider watermelon framing, creating a ~0.25 s whip-pan motion blur transition before locking onto the melon entry at frame 385.
- True peak on the encoded AAC stream measured `+0.8 dBFS` after AAC lossy encoding (pre-encode WAV master was `-0.5 dBFS`, integrated loudness `-16.3 LUFS`).
