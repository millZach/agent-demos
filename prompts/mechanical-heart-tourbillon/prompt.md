# The Mechanical Heart (Watchmaker's Tourbillon Anatomy)

## Goal
Build a 25-second, hyper-realistic 3D Blender Cycles film entirely in Python code (`blender -b`) showcasing an impossible horological-anatomical sculpture: **The Mechanical Heart**. An anatomically grounded, softly lit human heart opens cleanly along precision-hinged seams into **brushed rose-gold plates, curved sapphire crystal chambers, and deep crimson ruby jewel bearings**, revealing an insanely intricate Swiss double-axis tourbillon escapement beating at 120 BPM — pumping luminous liquid ruby-red glass through transparent quartz coronary arteries in exact ECG lub-dub rhythm.

## Opening-Frame Hook (Critical — `t = 0.00 s` to `2.0 s`)
- **Never start on a black frame or vague silhouette.**
- **Frame 0 (`t = 0.00 s`) is the hero thumbnail:** a breathtaking watchmaker's macro of the **sculpted anatomical heart suspended in warm chiaroscuro studio light** — its matte ivory-and-rose-gold outer pericardium plates already parting gracefully on tiny gleaming brass micro-hinges to expose a **blazing sapphire-and-gold Swiss tourbillon balance wheel spinning mid-beat** behind curved crystal glass, wrapped in translucent quartz arteries glowing with pulsing crimson light.
- Within the first **1.5 seconds**, the heart delivers a crisp double-pulse **lub-dub beat**: the outer mechanical plates flex slightly, the ruby escapement lever clicks audibly twice, and a vivid surge of liquid crimson races up the transparent aortic arch!

## Format & Render Spec
- **Engine:** Blender Cycles on GPU (OptiX + GPU denoiser; print active GPU device).
- **Resolution & Frame Rate:** `1080x1350` (4:5 vertical cinema for X) or `1920x1080` (16:9), 60 fps preferred (or 30 fps if render budget requires), 25 seconds.
- **Delivery:** H.264 MP4 (`yuv420p`, AAC audio mixed to ~`-16 LUFS`), `contact-sheet.png`, `target.png`, `NOTES.md`, and portable `final.blend` + `render_final.py`.

## Look, Materials & Lighting
- **Setting:** Luxury Swiss horology studio (Patek / Richard Mille commercial cinematography) on a dark slate-velvet background with big soft diffused strip lights sculpting crisp highlights across rose gold, blued steel screws, and sapphire domes.
- **Materials (all procedural):**
  - 18k brushed rose gold & Geneva-striped rhodium-plated bridges with micro-beveled *anglage* edges catching razor-sharp highlights, heat-blued slotted micro-screws, and synthetic pigeon-blood ruby pivot jewels (`IOR 1.77`, deep translucent crimson).
  - Curved optical sapphire crystal ventricular windows (`IOR 1.77`, subtle blue anti-reflective edge glint) and transparent quartz coronary vessels filled with glowing, viscous liquid-ruby glass pulsing along flow curves.
  - Matte ceramic-ivory anatomical shell plates with fine engraved anatomical topography lines and tiny brass hydraulic linkage pistons.

## Story & Camera Timeline (25 seconds)

| Time (s) | Shot & Horological-Anatomical Choreography |
|---|---|
| `0.0–5.0` | **Unzipping the Pericardium:** Macro hero shot as hinged ivory-and-rose-gold shell plates glide smoothly open on microscopic linkages, unveiling the spinning double-axis tourbillon beating in exact ECG lub-dub cadence. |
| `5.0–10.5` | **Escapement Macro:** Extreme macro lens tracking right beside the oscillating golden balance wheel, pulsing hairspring coils, and ruby pallet fork snapping cleanly against brass escape-wheel teeth on every heartbeat. |
| `10.5–16.5` | **Into the Aortic Valve:** Camera accelerates smoothly *through* a gleaming transparent quartz valve iris that irises open on systole — gliding straight into the soaring, cathedral-scale gilded interior gear chamber where golden pistons pump luminous crimson fluid past whirling concentric rings. |
| `16.5–21.5` | **120 BPM Adrenaline Surge:** Tempo doubles smoothly; concentric tourbillon cages spin in dazzling counter-rotation while glowing crimson light surges simultaneously through every branching quartz coronary artery wrapping the outside of the heart. |
| `21.5–25.0` | **Grand Horological Reveal:** Sweeping slow pullback framing the entire suspended Mechanical Heart gleaming in warm studio chiaroscuro, settling calmly back into a steady, authoritative 60 BPM heartbeat. |

## Sound Direction
- Crisp, hyper-tactile mechanical Swiss watch escapement ticks layered with a deep, warm sub-bass anatomical lub-dub heartbeat and subtle hydraulic glass-valve whooshes — frame-accurately synced to every escape-wheel impulse and arterial surge; mixed to ~`-16 LUFS`.

## Build Discipline
- Run Blender strictly in background mode (`blender -b`); generate genuine meshing involute gear teeth, exact tourbillon rotation ratios, anatomically believable ventricular/aortic silhouettes, and smooth camera paths cleanly in Python (zero gear interpenetration or camera clipping!).
- Complete at least **3 visual critique rounds** inspecting metal specular crispness, sapphire clarity, and readable arterial pulse contrast before final Cycles render.
