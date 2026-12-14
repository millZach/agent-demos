# The Living Blueprint (Origami F1 Car Folding From One Sheet)

## Goal
Build a 25-second, hyper-realistic 3D Blender Cycles film entirely in Python code (`blender -b`) set on a sunlit master engineer's oak drafting table. A single crisp, heavy-stock ivory architectural blueprint of a Formula 1 car lies flat beside brass dividers and a steel scale ruler — suddenly its inked technical lines burn molten gold, and **the single sheet of paper violently self-folds with stop-motion origami precision**, creasing, curving, and locking into a hyper-detailed miniature **Formula 1 race car** while the paper fibers transmute seamlessly into woven matte carbon fiber, tinted polycarbonate halo/visor, Pirelli-style grooved slicks, and glowing titanium exhaust headers. At the climax, the miniature engine roars alive right on the oak desk, burning the remaining inked blueprint dimension lines into dark rubber skid marks as it launches down the table!

## Opening-Frame Hook (Critical — `t = 0.00 s` to `2.0 s`)
- **Never start on a black frame or motionless flat sheet.**
- **Frame 0 (`t = 0.00 s`) is the hero thumbnail:** a dramatic low diagonal studio macro across a sunlit warm-oak drafting table where a **heavy textured blueprint sheet is ALREADY mid-origami lift** — crisp razor-folded paper sidepods and front wing endplates rising dramatically out of the inked technical drawing while glowing molten-gold crease lines race across the paper fibers!
- Within the first **1.5 seconds**, the folded nose cone and multi-element front wing snap crisply into locked 3D position with tactile paper-fold rebound as fine golden ink embers lift into the warm sunbeam.

## Format & Render Spec
- **Engine:** Blender Cycles on GPU (OptiX + GPU denoiser; print active GPU device).
- **Resolution & Frame Rate:** `1080x1350` (4:5 vertical cinema for X) or `1920x1080` (16:9), 60 fps preferred (or 30 fps if render budget requires), 25 seconds.
- **Delivery:** H.264 MP4 (`yuv420p`, AAC audio mixed to ~`-16 LUFS`), `contact-sheet.png`, `target.png`, `NOTES.md`, and portable `final.blend` + `render_final.py`.

## Look, Materials & Lighting
- **Setting:** Sunlit industrial design studio oak drafting table (brushed steel ruler, brass calipers, drafting pencils, faint warm sunlit dust motes, soft studio window key + crisp warm backlight catching paper fiber edges).
- **Materials (all procedural):**
  - Heavy cotton-rag drafting paper (`subtle cotton fiber micro-bump`, slight translucent subsurface edge glow, crisp indigo/black technical orthographic dimension lines and callouts).
  - Seamless shader transmutation sweep (`uTransmuteWave`): as each origami section locks into final 3D geometry, a razor-bright molten-gold wave washes across the surface, transforming matte fibrous paper directly into **glossy 2×2 twill woven carbon fiber, satin metallic crimson/silver livery paint, matte vulcanized rubber tires with sidewall striping, milled titanium suspension wishbones, and tinted helmet visor glass**.

## Story & Camera Timeline (25 seconds)

| Time (s) | Shot & Origami-Transmutation Choreography |
|---|---|
| `0.0–5.5` | **The Blueprint Awakens:** Low macro sweep as glowing gold fold-lines race down the inked F1 plan; the front wing flaps, nose cone, and sculpted monocoque origami-fold crisply upward off the oak table with snappy mechanical precision. |
| `5.5–11.5` | **Wheels & Suspension Pop-Up:** Camera orbits tightly around the rising sidepods and rear diffuser; paper wheel hubs unroll into four wide racing slicks, double-wishbone carbon suspension arms click smoothly into locked camber, and the halo & rear DRS wing fold sharply into place. |
| `11.5–17.0` | **Paper → Carbon Transmutation:** Starting from the nose tip and sweeping rapidly back to the rear wing, a blazing golden material wave transforms the crisp white origami paper instantaneously into hyper-real woven carbon fiber, satin racing paint, brushed metallic brake calipers, and glowing heat-blued titanium exhausts! |
| `17.0–21.5` | **Ignition on the Drafting Table:** Tight rear-quarter macro as the exhaust tips glow cherry-orange, blue-gold flame pops out of the tailpipe, the rear tires spin violently in place kicking wisps of tire smoke across the brass calipers, and the black blueprint dimension lines stretch into real rubber skid marks. |
| `21.5–25.0` | **Tabletop Launch:** Low tracking shot racing alongside the roaring 1:10-scale F1 car as it rockets cleanly down the sunlit oak drafting table, weaving past a steel drafting ruler and blasting through scattered curled blueprint scraps. |

## Sound Direction
- Crisp tactile heavy-paper folding snaps & origami creases transitioning smoothly into metallic carbon latches, an electric shimmer during transmutation, and a ferocious high-revving V10/hybrid F1 bark + tire chirp on the oak table; mixed to ~`-16 LUFS`.

## Build Discipline
- Run Blender strictly in background mode (`blender -b`); build a sleek, genuinely recognizable modern F1 silhouette (multi-element front wing, sculpted undercut sidepods, halo, airbox, rear DRS wing, wishbone suspension, wide slicks) with clean animated fold-to-final morphing/hinging and a shader-driven paper-to-carbon transmutation mask completely in Python.
- Complete at least **3 visual critique rounds** inspecting F1 proportions, crisp paper-fiber realism, and carbon weave sharpness before final Cycles render.
