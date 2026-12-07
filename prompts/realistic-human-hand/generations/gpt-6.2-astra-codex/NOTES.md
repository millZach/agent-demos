# GPT-6.2 Astra (max) — Build Notes

- **Prompt:** [`realistic-human-hand`](../../prompt.md)
- **Model:** `gpt-6.2-astra`
- **Harness:** `codex`
- **Reasoning Effort:** `max`
- **Date:** `2026-11-25`

## Original Build / Review Notes

# Hand model and motion review

## Final ten-second film

The opening shows the whole limb from elbow to fingertips. The camera orbits as the fingers curl, then holds square on the back of the closed fist from 5.0 to 5.5 seconds. Only the middle finger rises. Its tip stays fully in frame through the 8.0–10.0 second hold.

All 300 native frames were verified at 1080 × 1350, with 48 Cycles samples per frame and OptiX GPU denoising on the the build host RTX 4060. The faststart H.264 movie is exactly 10.000 seconds at 30 fps, with yuv420p video and verified silent 48 kHz stereo AAC. All twelve tiles in the 1152 × 1080 contact sheet matched their final source frames. Diagnostic verification (`diagnostics/fist-10s-final-001/verification.json`)

| Deliverable | SHA-256 |
| --- | --- |
| Final movie (`final.mp4`) | `dc3a127d2b0e934f45936f24069903639bcc88b9e0107fbbac9fe3f198aab6c5` |
| 12-frame contact sheet (`contact-sheet.png`) | `a22e8c047fc26bd13585c3159f2f5ca0142159102e46f32bedae276ef5767451` |

## Ten-second fist and camera revision

The live private preview contains 300 native frames at 30 fps, exactly 10.000 seconds, with silent AAC. The camera orbits as the fingers curl and settles straight on at frame 151. Only the middle finger rises from frame 166, reaching full extension at 241. Frame 139 shows a clean floor beside the wrist, and the extended fingertip has 50 preview pixels of headroom. Watch the private preview (private preview link removed) · Contact sheet (`renders/fist-10s-preview-001/motion-contact-sheet.jpg`)

The the build host RTX 4060 rendered the 432 × 540 preview at eight samples. Each value below is the mean elapsed time for the actual exposures in that phase. Raw frame manifest (`renders/fist-10s-preview-001/manifest.json`)

| Phase | Screen time | Inclusive frames | Seconds per frame |
| --- | --- | --- | ---: |
| Orbit and curl | 0–5.0 s | 1–150 | 0.3334 |
| Closed fist | 5.0–5.5 s | 151–165 | 0.3276 |
| Middle finger rises | 5.5–8.0 s | 166–240 | 0.3339 |
| Gesture hold | 8.0–10.0 s | 241–300 | 0.3528 |

Checkpoint 12 and the portable scene share SHA-256 `18b7b27b536eec86b73a0e4ed6040ec6ff70a85191c39aa8e088f50523f9effc`. The portable render script is `711eecc4eaf2d2c43b5074c2855cd359f9cff2c7b3a8c5f2b55be82627beae30`. It uses the packed camera aperture once at 1080 × 1350 with 48 Cycles samples and OptiX GPU denoising. This preview documented the approved motion before Zach selected the the build host RTX 4060 for the final render. Packed master (`checkpoints/fist-10s-master/final.blend`) · Render script (`checkpoints/fist-10s-master/render_final.py`) · Portable verification (`diagnostics/fist-10s-preview-001/portable-final.json`)

## Previous 18-second fist film

The 18-second preview contains all 540 native frames at 30 fps. The hand closes, the camera orbits the stationary fist and settles straight on, then the middle finger rises and holds. One fixed crop removes the studio-light edge beside the wrist throughout the shot. Watch the private preview (private preview link removed) · Local preview (`presentation/fist-motion-clean-001/fist-orbit-middle-finger-preview.mp4`) · Uncropped diagnostic contact sheet (`renders/fist-preview-002/motion-contact-sheet.jpg`)

Measured mean seconds per frame on the the build host RTX 4060 at 432 × 540 and eight Cycles samples come from the raw exposure manifest (`renders/fist-preview-002/manifest.json`).

| Phase | Inclusive frames | Seconds/frame |
| --- | --- | ---: |
| Close | 1–150 | 0.3295 |
| Orbit and settle the camera | 151–330 | 0.3255 |
| Raise the middle finger | 331–420 | 0.3233 |
| Hold | 421–540 | 0.3274 |

The master uses the fixed 416 × 520 window beginning at (8, 2) in the preview. Its runtime camera renders that field directly at 1080 × 1350 with 48 Cycles samples and OptiX GPU denoising. Offline projection gives the opening elbow 48 px of bottom clearance and the raised fingertip 125 px of headroom. Final frames and visual quality verification await Zach’s machine choice. Packed master (`checkpoints/fist-18s-master/final.blend`) · Render script (`checkpoints/fist-18s-master/render_final.py`) · Portability checks (`diagnostics/fist-preview-002/portable-final.json`)

## Nail rim revision for Zach

The index and middle have soft highlights in Studio 07, and the ring meets its fold in a continuous curve. In the oblique view the index and ring beds are now 17.11 and 12.34 L* lighter than adjacent skin. The photographed steps are 19.78 and 12.70. The ring free-edge peak measures 9.80 display levels over its bed, down from 68.47, compared with 12.42 in the source. The index free edge is still strong, and the dorsal middle and little beds are smoother than photographed. Raw fingertip close-up (`renders/nail-refinement-002/07-fingertip-detail.png`) · Before and after (`diagnostics/hand-nails-002/inspection/07-native-crops.jpg`) · Same-hand comparison (`diagnostics/hand-nails-002/private-comparisons/five-nails.jpg`) · Measurements and twenty-view verification (`diagnostics/hand-nails-002/builder-inspection.md`) · Twenty raw views (`renders/nail-refinement-002/manifest.json`)

## Zach’s nail refinement

The new static variant uses the same twenty views as the submitted scene. The dorsal middle and ring beds are warmer and the index free-edge angle holds. The oblique index and ring beds are too dark, and the ring sidewall is scalloped in the macro. I would hold approval on nail realism. Raw fingertip close-up (`renders/nail-refinement-001/07-fingertip-detail.png`) · Five nails against the photographs and prior submission (`diagnostics/hand-nails-001/private-comparisons/five-nails.jpg`) · Builder’s inspection and measurements (`diagnostics/hand-nails-001/builder-inspection.md`)

| Raw PNG | Resolution | Visible detail |
| --- | --- | --- |
| 01-full-hero.png (`renders/nail-refinement-001/01-full-hero.png`) | 1800 × 1050 | Full elbow, forearm and relaxed right hand against the warm studio sweep. |
| 02-close-beauty.png (`renders/nail-refinement-001/02-close-beauty.png`) | 1280 × 1600 | Palmar three-quarter beauty with the folded thumb and projecting digital pads. |
| 03-palm-detail.png (`renders/nail-refinement-001/03-palm-detail.png`) | 1440 × 1320 | Thenar and hypothenar masses, central crease branches and interdigital webs. |
| 04-dorsal-nails.png (`renders/nail-refinement-001/04-dorsal-nails.png`) | 1440 × 1560 | Dorsal exterior with five separate nails and visible variation between their beds. |
| 05-radial-profile.png (`renders/nail-refinement-001/05-radial-profile.png`) | 1520 × 970 | Radial edge and rotated thumbnail. The captured tip profile is retained. |
| 06-ulnar-profile.png (`renders/nail-refinement-001/06-ulnar-profile.png`) | 1520 × 970 | Opposing ulnar edge and the stepped projection of the digital pads. |
| 07-fingertip-detail.png (`renders/nail-refinement-001/07-fingertip-detail.png`) | 1500 × 1060 | Unretouched nail macro. The ring sidewall is scalloped and the middle bed has a dark lower band. |
| 08-metric.png (`renders/nail-refinement-001/08-metric.png`) | 1620 × 850 | Elbow-to-tip model alongside the physical 200 mm ruler with millimetre divisions. |
| 09-bone-overview.png (`renders/nail-refinement-001/09-bone-overview.png`) | 1440 × 800 | Full bone preparation with the ruler, forearm articulation and separate phalanges. |
| 10-posterior-elbow.png (`renders/nail-refinement-001/10-posterior-elbow.png`) | 1440 × 1040 | Posterior elbow, olecranon region and folds at the uncaptured anatomical estimate. |
| 11-muscle-first-web.png (`renders/nail-refinement-001/11-muscle-first-web.png`) | 1024 × 880 | Thumb first-web dissection with the oblique adductor and its insertion. |
| 12-muscle-palm-intrinsics.png (`renders/nail-refinement-001/12-muscle-palm-intrinsics.png`) | 1000 × 920 | Palmar intrinsic dissection across the thenar, hypothenar and interosseous groups. |
| 13-muscles-whole.png (`renders/nail-refinement-001/13-muscles-whole.png`) | 1440 × 840 | Full muscle-over-bone preparation from elbow to digits, with 32 bones and 110 tissue structures. |
| 14-mcu-01.png (`renders/nail-refinement-001/14-mcu-01.png`) | 2448 × 2048 | MCU_01 native wide oblique of the open hand with the thumb in profile. |
| 15-mcu-02.png (`renders/nail-refinement-001/15-mcu-02.png`) | 2448 × 2048 | MCU_02 native palmar oblique with thumb, pad and web silhouettes. |
| 16-mcu-03.png (`renders/nail-refinement-001/16-mcu-03.png`) | 2448 × 2048 | MCU_03 native palmar view with the four digit lengths and the three major palm creases. |
| 17-mcu-04.png (`renders/nail-refinement-001/17-mcu-04.png`) | 2448 × 2048 | MCU_04 native thin edge with the thumb pad projecting from the palm. |
| 18-mcu-05.png (`renders/nail-refinement-001/18-mcu-05.png`) | 2448 × 2048 | MCU_05 native dorsal oblique showing the retained index free-edge angle, dark lateral shading and indented ring wall. |
| 19-mcu-06.png (`renders/nail-refinement-001/19-mcu-06.png`) | 2448 × 2048 | MCU_06 native dorsal bed comparison. Middle and ring are warmer. Little remains dark. |
| 20-mcu-07.png (`renders/nail-refinement-001/20-mcu-07.png`) | 2448 × 2048 | MCU_07 native thumb-facing view. A strong light-to-dark division remains on the rotated nail. |

Packed static scene (`checkpoints/07-hand-nails-001.blend`) · Editable source (`checkpoints/07-hand-nails-001-source.zip`) · Raw manifest and registrations (`renders/nail-refinement-001/manifest.json`) · Archived submitted scene (`checkpoints/06-model-review/site/right-hand-and-forearm.blend`)

## Corrected static model for Zach

The twenty raw stills come from one packed Blender scene with SHA-256 `c5beb80b1a9e1761e3f1bce4ad8dbcbdeb051978248de9f01ace553464187b7a`. I inspected every view, all seven registered photographic comparisons, and both native dissection close-ups. The approval overview is assembled exclusively from the final GPU PNGs. Approval overview (`diagnostics/hand-corrected-001/inspection/approval-overview.jpg`) · Native scene (`checkpoints/06-hand-corrected-001.blend`) · Editable source bundle (`checkpoints/06-hand-corrected-001-source.zip`) · Twenty raw PNGs and camera records (`renders/corrected/manifest.json`)

| Third-round correction | What the final images show |
| --- | --- |
| Index free-edge angle | The inward corner now comes down toward the wrist while the outer corner stays near (359, 120) in upright MCU_05. At x = 335, the rendered brightness edge moved from y = 120.8 to 130.8. The corresponding photo edge is y = 131.2. Four interior samples are within 1.7 upright pixels of the photographic edge. The exposed pad, nail width and nearly level middle edge are visible together. Registered original and model (`diagnostics/hand-corrected-001/private-comparisons/index-edge-registered.jpg`) · Pixel measurements (`diagnostics/hand-corrected-001/gallery-samples.json`) |
| Five nail folds and reflections | The proximal and lateral boundaries become softer and less uniform, with a concentrated interior reflection on the middle and index. The free margins remain distinct. Some beds still read pale and some distal edges are sharply defined. With the same sample method as the judge, the ring bed-to-skin step is +32.6 display levels, 6.5 above the photo’s +26.1. The middle is +38.1 against +42.2. Raw studio macro (`renders/corrected/07-fingertip-detail.png`) · Matched finger and thumbnail details (`diagnostics/hand-corrected-001/private-comparisons/nails-joints-hair-recheck.jpg`) |
| Oblique head of adductor pollicis | Both native close-ups show a continuous origin behind the passing index tendon. The raised lip, diagonal gap and concentric ridges have disappeared. The adjacent transverse head stays distinct. The repaired face looks smooth with two broad highlights and restrained fiber detail. The tendon naturally hides part of the attachment in the intrinsic-palm view. Both matched dissections (`diagnostics/hand-corrected-001/inspection/adductor-native.jpg`) · Triangle and sightline checks (`diagnostics/hand-corrected-001/adductor.json`) |
| Finger-joint folds and wrist hair | At the marked middle PIP, short folds now have different positions, lengths and terminations. The isolated DIP arc has receded. Under the studio light the new relief is faint, especially at the DIP, where the source retains a clearer crease. Four small groups of curved darker wrist hairs emerge against bare skin. Their directions are still more orderly than the photograph. Registered middle joints and ulnar wrist (`diagnostics/hand-corrected-001/private-comparisons/finger-joints-and-wrist.jpg`) |

The 194.82 mm wrist-to-middle-tip span comes from PALM 0211. The upper forearm and elbow are anatomical estimates using the documented 260 mm radiale–stylion proportion. The wrist section measures 57.91 × 44.27 mm. The camera, lighting and physical ruler checks passed. All 142 internal meshes remain under the closed epidermis. At a grazing angle, the wrist and heel retain a visible contour discrepancy. The small articular shapes and several muscle transitions remain simplified in dissection. Subject calibration (`references/calibration/capture_axes.json`) · Mesh and outline measurements (`diagnostics/hand-corrected-001/mesh-checks.json`)

### Final raw stills

| Untouched PNG | Native dimensions | Personal inspection |
| --- | --- | --- |
| 01 · Full exterior (`renders/corrected/01-full-hero.png`) | 1800 × 1050 | The proximal margin, elbow bulge, narrow wrist and all five tips fit in a single diagonal view. The cream sweep separates the forearm silhouette. |
| 02 · Palm beauty (`renders/corrected/02-close-beauty.png`) | 1280 × 1600 | The open palm fills the vertical frame, with the thumb mound and central hollow visible under broad light. The palm has less local color variation than the photo. |
| 03 · Palmar detail (`renders/corrected/03-palm-detail.png`) | 1440 × 1320 | The thenar arc, three converging thumb folds, hypothenar heel and broad distal pad are visible. Some thumb folds end abruptly. |
| 04 · Dorsum and nails (`renders/corrected/04-dorsal-nails.png`) | 1440 × 1560 | The knuckle arc and stepped nails are readable. The softer nail roots and narrow free edges remain visible across the different digit angles. |
| 05 · Radial profile (`renders/corrected/05-radial-profile.png`) | 1520 × 970 | The inward-facing thumb projects ahead of the broad palm heel. The index nail is seen almost edge-on against the distal pad. |
| 06 · Ulnar profile (`renders/corrected/06-ulnar-profile.png`) | 1520 × 970 | The opposite edge shows the stepped fingers, unequal palm thickness and the small group of wrist hairs. |
| 07 · Fingertips and nail beds (`renders/corrected/07-fingertip-detail.png`) | 1500 × 1060 | The index margin slopes across its pad. The four visible roots taper into the skin, with a softer join on the middle and little fingers. The ring and middle beds still appear relatively pale. |
| 08 · Full model and ruler (`renders/corrected/08-metric.png`) | 1620 × 850 | The physical 200 mm rule and its millimetre graduations sit beside the entire limb. Neither elbow nor fingertips are cropped. |
| 09 · Bone overview (`renders/corrected/09-bone-overview.png`) | 1440 × 800 | Both forearm shafts, elbow articulation, carpal rows and five rays are visible. Central carpal faces and distal tufts look simple at this distance. |
| 10 · Posterior elbow (`renders/corrected/10-posterior-elbow.png`) | 1440 × 1040 | The rounded cut and the prominence over the olecranon turn continuously into the forearm. The shallow posterior folds are closely and fairly regularly spaced. |
| 11 · First-web dissection (`renders/corrected/11-muscle-first-web.png`) | 1024 × 880 | The oblique head now has a continuous bridge behind the tendon. Distinct heads meet toward the thumb insertion. Two subtle broad highlight bands remain on the smaller head. |
| 12 · Intrinsic palm dissection (`renders/corrected/12-muscle-palm-intrinsics.png`) | 1000 × 920 | The alternate angle confirms continuous tissue on both sides of the crossing tendon. The transverse palmaris brevis fan and the thenar/hypothenar groups are individually visible. |
| 13 · Full muscle over bone (`renders/corrected/13-muscles-whole.png`) | 1440 × 840 | The elbow and all five fingertips fit. The view follows the flexor bellies, long wrist tendons and palmar insertions. Fascial sheets obscure parts of the carpal tunnel in this full preparation. |
| 14 · MCU_01 (`renders/corrected/14-mcu-01.png`) | 2448 × 2048 | The palmar oblique retains the open spread, projecting thumb pad and narrow wrist. Fine palm pigmentation is stronger in the original. |
| 15 · MCU_02 (`renders/corrected/15-mcu-02.png`) | 2448 × 2048 | The thumb-side fold ends are still fairly sharp. The older Y-shaped crease has receded into the ulnar distal pad. |
| 16 · MCU_03 (`renders/corrected/16-mcu-03.png`) | 2448 × 2048 | The overlapping middle rays, thumb-base fan and thenar mass follow the pose. The source has stronger, less uniform thumb folds. |
| 17 · MCU_04 (`renders/corrected/17-mcu-04.png`) | 2448 × 2048 | End-on, the thumb pad and staggered finger tips retain their order. The heel remains fuller and the wrist contour differs along the grazing edge. |
| 18 · MCU_05 (`renders/corrected/18-mcu-05.png`) | 2448 × 2048 | The index free margin is visibly oblique while the middle margin lies nearly level. Both appear sharper than their photographic counterparts. The dorsal cleft remains open. |
| 19 · MCU_06 (`renders/corrected/19-mcu-06.png`) | 2448 × 2048 | The former deep crossed PIP strokes and isolated DIP arc have subsided. Uneven, curved wrist hairs are visible in small groups. The ring bed is brighter relative to adjacent skin than in the source. |
| 20 · MCU_07 (`renders/corrected/20-mcu-07.png`) | 2448 × 2048 | The thumbnail faces inward and its base blends into surrounding skin. A narrow diagonal reflection across the plate remains more evident in the model. |

The seven matched PNGs use the complete sensor, upper-left image origin, and the signed camera and light transforms. The 760 × 960 upright comparisons use the separately recorded affine. The largest original-landmark projection residual is 0.003238 native pixels. All twenty evaluated camera positions show zero image drift from their corresponding prior stills. Studio slot 13 recalls the complete palmar dissection camera stored in the signed native file. It replaces the superficial forearm close-up in the presentation set. Raw file and camera verification (`diagnostics/hand-corrected-001/verified-render-files.json`) · Source archive verification (`diagnostics/hand-corrected-001/verified-portability.json`)

The credited PALM images appear in the private comparisons. Photography by Zicong Fan, Edoardo Remelli, David Dimond, Fadime Sener, Liuhao Ge, Bugra Tekin, Cem Keskin and Shreyas Hampali via Voxel51 XR20A, CC BY-NC 4.0. The model’s surface, nails and color are procedural sculpture. All seven photographic comparisons (`diagnostics/hand-corrected-001/private-comparisons/manifest.json`) · Photographic attribution and landmark notes (`references/surface-landmarks/landmarks.json`)


## Bones, first checkpoint

All ten PNGs below came directly from the packed scene in one Cycles batch on <build-host>. I opened every PNG, read the ruler, and checked the checkpoint hash, image hashes, dimensions and camera names against the render manifest. The full limb, digital pose and scale are visible. The ivory cortex blends into the pale sweep along several fingertip and elbow edges. That limits assessment of the close surface relief. Packed scene (`checkpoints/01-bones.blend`) · Shot manifest (`renders/stages/01-bones/manifest.json`) · All ten original renders at a glance (`diagnostics/bones/stage-contact.jpg`)

| Original render | What the image shows |
| --- | --- |
| 01 · Dorsal scale (`renders/stages/01-bones/01-dorsal-scale.png`) | The humeral section and all five tufts fit in the image. The physical ruler reads 0, 50, 100, 150 and 200 mm. The thin thumb tip almost disappears against the sweep. |
| 02 · Full palmar view (`renders/stages/01-bones/02-palmar-full.png`) | The radial bow and the space between the shafts are visible. The heads and thin lateral edges lose contrast toward the fingers. |
| 03 · Dorsal hand (`renders/stages/01-bones/03-hand-dorsal.png`) | The knuckle arc, unequal ray lengths and abducted thumb read clearly. The tufts end in similar rounded silhouettes. |
| 04 · Palmar hand (`renders/stages/01-bones/04-hand-palmar.png`) | The pisiform, first metacarpal and thumb sesamoids project toward the viewer. The proximal joint sockets are quite pale. |
| 05 · Carpal arch (`renders/stages/01-bones/05-carpal-arch.png`) | The carpal rows remain in the articulated wrist. Dark joint spaces outline several bodies. The hook overlaps the palmar projections and is difficult to trace to its free end. |
| 06 · Lateral elbow (`renders/stages/01-bones/06-elbow-radial.png`) | The radial head sits beneath the capitulum. The lateral epicondyle and radial neck are difficult to separate from the background. |
| 07 · Posterior elbow (`renders/stages/01-bones/07-elbow-posterior.png`) | The olecranon sits between the epicondyles. A crescent of the posterior fossa remains visible above it. |
| 08 · Index profile (`renders/stages/01-bones/08-index-profile.png`) | The edge view shows phalangeal depth. Neighboring fingers overlap the index PIP and DIP outlines. |
| 09 · MCU_03 palm (`renders/stages/01-bones/09-mcu-03-palm.png`) | The thumb ray and four finger axes follow the palmar reference. The wrist exits the right edge in the native camera orientation. |
| 10 · MCU_06 dorsum (`renders/stages/01-bones/10-mcu-06-dorsum.png`) | The distal radius enters from the left, and the bone tips follow the photographed fingers’ different heights and separation. |

MCU_03 and MCU_06 cover the **entire native sensor at 1224 × 1024**, half the original 2448 × 2048 dimensions. The eight studio frames use their own cameras and resolutions. The separately labeled comparison applies the scout’s upright affine to the two Cycles images. The comparison photograph and the model occupy separate panels. Blender’s maximum reprojection discrepancy was 0.00289 pixels across all seven cameras and six supplied landmarks at native resolution. Two photographic comparisons (`diagnostics/bones/matched-proof.jpg`) · Photographer’s crop transforms (`references/views.json`)

The next skeletal checkpoint will address lighting, distal tuft shape and access to the carpal, index and humeral joint surfaces. The three independent skin review rounds are still ahead.

## Corrected skeleton, inspected after bones-002

| Raw Blender still | Builder observation |
| --- | --- |
| 01-dorsal-scale (`renders/stages/01-bones-revised/01-dorsal-scale.png`) | Full 200 mm ruler, shaft and fingertip edges now separate from the deeper cream sweep. |
| 02-palmar-full (`renders/stages/01-bones-revised/02-palmar-full.png`) | The complete palmar view shows the radial bow and the end of the distal humerus. |
| 03-hand-dorsal (`renders/stages/01-bones-revised/03-hand-dorsal.png`) | The dorsal tufts broaden from the thin shafts. They still have smoothly rounded ends. |
| 04-hand-palmar (`renders/stages/01-bones-revised/04-hand-palmar.png`) | The palmar hand shows the thumb sesamoids and stepped carpal rows. |
| 05-carpal-arch (`renders/stages/01-bones-revised/05-carpal-arch.png`) | The darker recess under the hamate hook makes its free end readable. |
| 06-elbow-radial (`renders/stages/01-bones-revised/06-elbow-radial.png`) | Radial head and capitulum separate from the sweep. Part of one condyle overlaps the other. |
| 07-elbow-posterior (`renders/stages/01-bones-revised/07-elbow-posterior.png`) | The olecranon sits in the posterior recess, with visible medial and lateral margins. |
| 08-index-profile (`renders/stages/01-bones-revised/08-index-profile.png`) | The isolated index exposes its interphalangeal gaps. The oblique tuft is still narrow. |
| 09-mcu-03-palm (`renders/stages/01-bones-revised/09-mcu-03-palm.png`) | Calibrated palmar full sensor at 1224 × 1024, with the same splayed digit axes. |
| 10-mcu-06-dorsum (`renders/stages/01-bones-revised/10-mcu-06-dorsum.png`) | Calibrated dorsal full sensor at 1224 × 1024. The oblique wrist shows the radial offset. |
| 11-carpals-profile (`renders/stages/01-bones-revised/11-carpals-profile.png`) | The isolated carpal profile exposes the hook, pisiform and rise of the distal row. |
| 12-humeral-fossae (`renders/stages/01-bones-revised/12-humeral-fossae.png`) | The isolated humerus gives the clearest view of the proximal recesses and trochlear spool. |

Camera, resolution and pixel provenance (`renders/stages/01-bones-revised/manifest.json`)

## Muscles over bone, inspected after muscles-001

| Raw Blender still | Builder observation |
| --- | --- |
| 01-full-dorsal-scale (`renders/stages/02-muscles/01-full-dorsal-scale.png`) | Complete dorsal extensor mass and the 200 mm graduated rule share the frame. |
| 02-full-palmar (`renders/stages/02-muscles/02-full-palmar.png`) | The full palmar view shows superficial bellies narrowing into tendons and the exposed palm. |
| 03-flexor-pronator (`renders/stages/02-muscles/03-flexor-pronator.png`) | The long flexor bellies have glossy bands and abrupt interfaces with pale tendons. |
| 04-deep-flexors (`renders/stages/02-muscles/04-deep-flexors.png`) | Removing superficial muscles exposes the deep finger flexors and the transverse distal pronator. |
| 05-carpal-tunnel (`renders/stages/02-muscles/05-carpal-tunnel.png`) | The uncovered tunnel reveals a central bundle. Deeper tendons overlap in projection. |
| 06-flexor-roof (`renders/stages/02-muscles/06-flexor-roof.png`) | The identical camera shows the retinacular roof crossing the same bundle. |
| 07-extensor-compartments (`renders/stages/02-muscles/07-extensor-compartments.png`) | Individual dorsal channels and the oblique thumb extensor are visible around the wrist. |
| 08-dorsal-hand (`renders/stages/02-muscles/08-dorsal-hand.png`) | The dorsal fan and connecting slips cross the metacarpals over the interossei. |
| 09-index-flexors (`renders/stages/02-muscles/09-index-flexors.png`) | The isolated index resolves two FDS slips around FDP. The pale materials have low internal contrast. |
| 10-index-expansion (`renders/stages/02-muscles/10-index-expansion.png`) | The hood, central slip and paired lateral courses can be followed along the index. |
| 11-thumb-first-web (`renders/stages/02-muscles/11-thumb-first-web.png`) | Both adductor heads appear. The transverse fan has a jagged recessed edge and a sharp corner. |
| 12-palm-intrinsics (`renders/stages/02-muscles/12-palm-intrinsics.png`) | The thenar and hypothenar muscles are distinct. Several free edges have torn-looking seams and narrow pointed ends. |
| 13-dorsal-interossei (`renders/stages/02-muscles/13-dorsal-interossei.png`) | The dorsal view shows four interosseous bellies in their metacarpal spaces. |
| 14-elbow-radial (`renders/stages/02-muscles/14-elbow-radial.png`) | The terminal muscles expose the radial wrap. Broad highlights accentuate banding on the bellies. |
| 15-mcu-03-palm (`renders/stages/02-muscles/15-mcu-03-palm.png`) | Calibrated palmar full sensor at 1224 × 1024 showing forearm tendons feeding the palm. |
| 16-mcu-06-dorsum (`renders/stages/02-muscles/16-mcu-06-dorsum.png`) | Calibrated dorsal full sensor at 1224 × 1024 showing thumb routing and the extensor fan. |

Camera, resolution and pixel provenance (`renders/stages/02-muscles/manifest.json`)

These are anatomical checkpoints. The first independent complete-hand review follows the first skin render.

## Complete-hand round one

**Ready for the first independent review.** The successful batch was `hand-round-001-retry`. Its twenty original PNGs are direct RTX 4060 Cycles output. The previous process produced the exposure reading. A separate retry restored the full dissection and camera state and saved the native scene. Packed static scene (`checkpoints/03-hand-round-001.blend`) · Raw render manifest (`renders/round-1/manifest.json`) · Editable sources (`checkpoints/03-hand-round-001-retry-source.zip`)

| Raw Blender still | Size | Builder observation |
| --- | --- | --- |
| 01-full-hero (`renders/round-1/01-full-hero.png`) | 1800 × 1050 | The diagonal view shows the whole limb and all five fingertip silhouettes. The uneven proximal cuff and broad elbow bulges are conspicuous. |
| 02-close-beauty (`renders/round-1/02-close-beauty.png`) | 1280 × 1600 | Finger spacing and thumb opposition are readable. The first web pinches into a notch, and the broad palmar creases are unusually clean. |
| 03-palm-detail (`renders/round-1/03-palm-detail.png`) | 1440 × 1320 | The three traced thumb-web folds converge into a hard shadow. The transverse creases look carved and the pad-to-palm transitions are broad. |
| 04-dorsal-nails (`renders/round-1/04-dorsal-nails.png`) | 1440 × 1560 | The four dorsal nail plates are visible against the skin. Their bright borders dominate; the knuckle wrinkles and dorsal hair are understated. |
| 05-radial-profile (`renders/round-1/05-radial-profile.png`) | 1520 × 970 | The narrow radial aspect exposes the thumbnail in profile. The plate stands proud and the first-web contour has a small step. |
| 06-ulnar-profile (`renders/round-1/06-ulnar-profile.png`) | 1520 × 970 | The opposite side shows the hypothenar thickness and fingertip stagger. The underside has an abrupt plane behind the pad group. |
| 07-fingertip-detail (`renders/round-1/07-fingertip-detail.png`) | 1500 × 1060 | Full resolution shows a dark proximal seam and bright, angular margins on several nails. Distal pulp projects beyond each plate. |
| 08-metric (`renders/round-1/08-metric.png`) | 1620 × 850 | The 0–200 mm rule, the whole forearm and the five unequal rays fit in one orthographic frame. The proximal contour remains irregular. |
| 09-bone-overview (`renders/round-1/09-bone-overview.png`) | 1440 × 800 | The 32-bone collection and physical scale are isolated. The radial bow, carpal arc and splayed thumb are legible. |
| 10-muscles-whole (`renders/round-1/10-muscles-whole.png`) | 1440 × 840 | The full palmar preparation shows the change from muscle to wrist tendons. The fundus of the palm and the elbow share the frame. |
| 11-muscle-first-web (`renders/round-1/11-muscle-first-web.png`) | 1024 × 880 | At the same camera as the original stage, the transverse adductor fan now has a continuous free surface. The lower head retains a broad trough. |
| 12-muscle-palm-intrinsics (`renders/round-1/12-muscle-palm-intrinsics.png`) | 1000 × 920 | The torn-looking adductor and hypothenar margins are substantially smoother. An abrupt narrow lumbrical junction and rippling on palmaris brevis remain. |
| 13-muscle-flexor-pronator (`renders/round-1/13-muscle-flexor-pronator.png`) | 1220 × 720 | The superficial bellies have softer highlights and the distal pigment fades into the tendons. Some banding and a dark proximal interface remain. |
| 14-mcu-01 (`renders/round-1/14-mcu-01.png`) | 2448 × 2048 | MCU_01 views the palm from the wrist. The tips register closely; the model is lighter, with a less distinct palmar heel. |
| 15-mcu-02 (`renders/round-1/15-mcu-02.png`) | 2448 × 2048 | MCU_02 separates the ulnar edge and little finger. The palm shows stronger drawn-looking creases and less varied pads than the source. |
| 16-mcu-03 (`renders/round-1/16-mcu-03.png`) | 2448 × 2048 | MCU_03 resolves the same finger spread and thumb angle. The model has a sharper first web and smoother central palm. |
| 17-mcu-04 (`renders/round-1/17-mcu-04.png`) | 2448 × 2048 | MCU_04 is the strongest edge-on test. The radial/thumb base has angular, pinched relief; the original has a rounder, softer edge. |
| 18-mcu-05 (`renders/round-1/18-mcu-05.png`) | 2448 × 2048 | MCU_05 shows the dorsal thumb-side silhouette. The central knuckle warmth and dorsal ridges are less pronounced in the model. |
| 19-mcu-06 (`renders/round-1/19-mcu-06.png`) | 2448 × 2048 | MCU_06 shows the dorsal four-nail arrangement. The nail margins are brighter and the photographed ulnar wrist hair is denser. |
| 20-mcu-07 (`renders/round-1/20-mcu-07.png`) | 2448 × 2048 | MCU_07 shows the rotated thumbnail from the wrist. Its ivory rim and sharp cuticle contrast with the deeper, subdued nail color in the photograph. |

### Private matched photography

The seven MCU files above retain the entire original 2448 × 2048 sensor at 100%. The manifest contains each original intrinsic matrix, world- and hand-to-camera transforms, actual Blender transform, principal-point shifts, pixel aspect and source-to-upright affine. Maximum calibration residual across the six control landmarks is 0.002894 native pixels. The independently modeled forearm continues beyond the photographed wrist boundary.

Each link below shows the scout’s original 760 × 960 photographic crop on the left and the registered render crop on the right. Areas beyond the native sensor take a neutral fill in this comparison layout. The raw PNGs preserve the original sensor framing. PALM photographs by Zicong Fan, Edoardo Remelli, David Dimond, Fadime Sener, Liuhao Ge, Bugra Tekin, Cem Keskin and Shreyas Hampali, via Voxel51 XR20A, CC BY-NC 4.0. Source credit and transforms (`references/views.json`) · Private comparison manifest (`diagnostics/hand-round-001/private-comparisons/manifest.json`)

MCU_01 (`diagnostics/hand-round-001/private-comparisons/MCU_01-comparison.jpg`) · MCU_02 (`diagnostics/hand-round-001/private-comparisons/MCU_02-comparison.jpg`) · MCU_03 (`diagnostics/hand-round-001/private-comparisons/MCU_03-comparison.jpg`) · MCU_04 (`diagnostics/hand-round-001/private-comparisons/MCU_04-comparison.jpg`) · MCU_05 (`diagnostics/hand-round-001/private-comparisons/MCU_05-comparison.jpg`) · MCU_06 (`diagnostics/hand-round-001/private-comparisons/MCU_06-comparison.jpg`) · MCU_07 (`diagnostics/hand-round-001/private-comparisons/MCU_07-comparison.jpg`)

## Round 2 corrections prepared for the next static render

I inspected the signed complete-hand raw set, all seven calibrated original photographs and the four independent annotated plates. The ranked handoff records the actual web, nail, palmar, dorsal, elbow, exposed muscle and bone changes, the measured result at each site and specific areas for visual reinspection. The largest remaining numeric mismatch is MCU_04. Skin shine, cuticle visibility, the revised adductor proportion and elbow silhouette await the actual second-round Blender images. Ranked corrections and residuals (`diagnostics/hand-round-002/corrections.md`) · Mesh and camera point checks (`diagnostics/hand-round-002/mesh-checks.json`) · Independent Round 1 report (`judgements/round-1.md`)

The twenty requested outputs include the seven native sensors, both hand profiles, full and close beauty views, palm, dorsum, fingertips, ruler, bones and three targeted dissections. Shot 10 is the requested posterior elbow close-up. The nineteen repeated cameras retain their area lights. The previous whole-muscle overview is available in Round 1. Round 2 shot definitions (`scripts/round2_shots.py`) · Round 1 raw manifest (`renders/round-1/manifest.json`)

## Round 2 rendered evidence for independent review

The packed static scene and 20 raw Cycles PNGs passed file-by-file checks. I inspected the studio set, all seven registered photographic comparisons, and native details from the original judge marks. Nineteen evaluated cameras reproduced their signed Round 1 projections with zero measured drift. The maximum six-landmark error against the seven source cameras was 0.003238 native pixels. Packed Round 2 scene (`checkpoints/04-hand-round-002.blend`) · Raw render manifest and hashes (`renders/round-2/manifest.json`) · Portable editable source (`checkpoints/04-hand-round-002-retry-source.zip`) · Builder inspection record (`diagnostics/hand-round-002/builder-inspection.json`)

### What changed in the images

The former thumb-web flap and dorsal index–middle hook have receded. A smaller notch remains visible in the MCU_02 first web. All five nail borders sit closer to the skin. The middle and index beds still look pale and tapered in the fingertip macro, and the photographed fan of fine joint folds is only faintly visible. The ulnar wrist now has a clear growth direction, but its concentrated, parallel band is heavier than the photographed hair. The palm pads are softer around the hollow. The photographed fingertips and knuckles show more variation relative to adjoining skin. Native first-web comparison (`diagnostics/hand-round-002/private-comparisons/MCU_02-native-first-web.jpg`) · Middle nail (`diagnostics/hand-round-002/private-comparisons/MCU_06-native-nail.jpg`) · Middle knuckle (`diagnostics/hand-round-002/private-comparisons/MCU_06-native-joint.jpg`) · Wrist hair (`diagnostics/hand-round-002/private-comparisons/MCU_06-native-wrist.jpg`)

The palmaris brevis now reads as a transverse slip. Longitudinal variation replaces the concentric and crosswise bands in the dissected muscles. The smaller adductor head has a residual notch at its carpal end. The clean proximal cut is visible in the metric plate, while the three posterior elbow landmarks remain subdued. The source photographs cover the hand and wrist. The 260 mm radiale–stylion proportion and the modeled elbow surface remain estimates. Studio skin and elbow comparisons (`diagnostics/hand-round-002/inspection/skin-studio-comparison.jpg`) · Studio muscle comparisons (`diagnostics/hand-round-002/inspection/muscle-studio-comparison.jpg`) · Posterior elbow (`renders/round-2/10-posterior-elbow.png`)

### Raw Round 2 stills

| Image | Native pixels | Builder observation |
| --- | --- | --- |
| 01-full-hero (`renders/round-2/01-full-hero.png`) | 1800 × 1050 | Whole forearm and all five fingertips fit the diagonal frame. The closed proximal end has a cleaner edge, and a dark band of hair draws attention along the ulnar wrist. |
| 02-close-beauty (`renders/round-2/02-close-beauty.png`) | 1280 × 1600 | The thenar mound and hypothenar heel now enclose a shallow palm hollow. The bright palm and pads still have less local contrast than the photographed hand. |
| 03-palm-detail (`renders/round-2/03-palm-detail.png`) | 1440 × 1320 | The open first-web saddle replaces the prominent flap. Long palmar grooves are softer, while the small folds on the thumb side remain faint. |
| 04-dorsal-nails (`renders/round-2/04-dorsal-nails.png`) | 1440 × 1560 | The index–middle hook has disappeared and the MCP elevations are staggered. The back of the hand and the broad finger joints still look smoother than the reference. |
| 05-radial-profile (`renders/round-2/05-radial-profile.png`) | 1520 × 970 | The radial view retains the projecting thumb pad, inward-facing nail and full thenar profile. A narrow shadow is still visible beneath the thumb root. |
| 06-ulnar-profile (`renders/round-2/06-ulnar-profile.png`) | 1520 × 970 | The ulnar view preserves the palm thickness and stepped pads. A long, dark band of similarly oriented hairs dominates the nearer wrist. |
| 07-fingertip-detail (`renders/round-2/07-fingertip-detail.png`) | 1500 × 1060 | The former double nail rims are gone. The index and middle plates still present pale, tapered wedges with conspicuous longitudinal highlights. |
| 08-metric (`renders/round-2/08-metric.png`) | 1620 × 850 | The 200 mm rule and millimetre divisions are legible beside the entire limb. The proximal cut is straight across with a short rounded edge. |
| 09-bone-overview (`renders/round-2/09-bone-overview.png`) | 1440 × 800 | The radial head, ulna, carpal cluster, thumb ray and four finger chains are readable. Central carpal faces remain block-like and the fingertip tufts still appear similar at this scale. |
| 10-posterior-elbow (`renders/round-2/10-posterior-elbow.png`) | 1440 × 1040 | The new posterior view shows a continuous beveled cut and a broad elbow prominence. The olecranon and flanking epicondyles remain difficult to distinguish beneath the hair. |
| 11-muscle-first-web (`renders/round-2/11-muscle-first-web.png`) | 1024 × 880 | The smaller oblique adductor head has a smoother central surface and blunter end. A small notch around a pale attachment remains at its left edge. The broad transverse head stays distinct. |
| 12-muscle-palm-intrinsics (`renders/round-2/12-muscle-palm-intrinsics.png`) | 1000 × 920 | Palmaris brevis crosses the hypothenar muscles as a thin transverse slip. Its concentric rings have disappeared. Its broad edge is sharply outlined and looks sheet-like against the underlying belly. |
| 13-muscle-flexor-pronator (`renders/round-2/13-muscle-flexor-pronator.png`) | 1220 × 720 | The superficial flexor surfaces show longitudinal variation in place of the crosswise bands. Tendons begin at different levels. Some borders at the common origin and colour transitions remain abrupt. |
| 14-mcu-01 (`renders/round-2/14-mcu-01.png`) | 2448 × 2048 | The oblique view retains the photographed spread and thumb rotation. The source has deeper thumb folds and stronger fingertip-to-palm colour variation. |
| 15-mcu-02 (`renders/round-2/15-mcu-02.png`) | 2448 × 2048 | The triangular first-web lip and deep pit have receded. A small displaced shadow pocket remains at the thumb edge. The central palm has broader relief. |
| 16-mcu-03 (`renders/round-2/16-mcu-03.png`) | 2448 × 2048 | The near-overlap of the central fingers is preserved. The three photographed folds at the thumb base are much fainter in the render. |
| 17-mcu-04 (`renders/round-2/17-mcu-04.png`) | 2448 × 2048 | The end-on view retains the leading thumb pad and has a smoother web. The fingers and heel still differ in edge thickness from the photograph. |
| 18-mcu-05 (`renders/round-2/18-mcu-05.png`) | 2448 × 2048 | The dorsal oblique shows a continuous index–middle cleft. The finger joints and the central dorsal knuckles have lower local contrast than in the photograph. |
| 19-mcu-06 (`renders/round-2/19-mcu-06.png`) | 2448 × 2048 | The stepped fingertips and nail orientation match. The middle nail has lost its separate outline, but the beds remain pale. The ulnar wrist hair is darker, denser and more parallel than the photograph. |
| 20-mcu-07 (`renders/round-2/20-mcu-07.png`) | 2448 × 2048 | The inward-facing thumbnail retains its orientation and has a softer perimeter. Its bed still contrasts strongly with nearby skin, and the knuckle relief is subdued in the wrist view. |

### Private photographic comparisons

The raw MCU files above retain the entire 2448 × 2048 sensor. The three panels below each use the scout’s exact 760 × 960 upright registration. They show the credited photograph, signed Round 1 render and current Round 2 render. The original color and lighting in each panel are preserved. Photographs by Zicong Fan, Edoardo Remelli, David Dimond, Fadime Sener, Liuhao Ge, Bugra Tekin, Cem Keskin and Shreyas Hampali via the Voxel51 PALM subset, CC BY-NC 4.0. Source transforms and credit (`references/views.json`) · Private comparison manifest (`diagnostics/hand-round-002/private-comparisons/manifest.json`)

MCU_01 (`diagnostics/hand-round-002/private-comparisons/MCU_01-comparison.jpg`) · MCU_02 (`diagnostics/hand-round-002/private-comparisons/MCU_02-comparison.jpg`) · MCU_03 (`diagnostics/hand-round-002/private-comparisons/MCU_03-comparison.jpg`) · MCU_04 (`diagnostics/hand-round-002/private-comparisons/MCU_04-comparison.jpg`) · MCU_05 (`diagnostics/hand-round-002/private-comparisons/MCU_05-comparison.jpg`) · MCU_06 (`diagnostics/hand-round-002/private-comparisons/MCU_06-comparison.jpg`) · MCU_07 (`diagnostics/hand-round-002/private-comparisons/MCU_07-comparison.jpg`)


## Complete hand, Round 3

The third complete-hand set contains twenty raw <build-host> Cycles PNGs. I opened all twenty, compared the seven matched views with the original photographs and the signed Round 2 images, and inspected native crops at the judge’s marks. The signed input SHA-256 is `e19cd63173353f9d3630a1ea67e9311a04708778b7ffdd0bc3f21e28b4add9c7`. The new packed scene SHA-256 is `1e37a4c29d7e500c1287ef2dabf48242debc40a37c4df380aca9468b8c746ba7`. The twenty evaluated cameras have zero measured image-space drift. The seven photographic files retain the full 2448 × 2048 sensors and carry the exact private 760 × 960 comparison affine. Packed scene (`checkpoints/05-hand-round-003.blend`) · Portable source (`checkpoints/05-hand-round-003-source.zip`) · Raw manifest (`renders/round-3/manifest.json`) · Checksums and cameras (`diagnostics/hand-round-003/verified-render-files.json`)

The nail-width check on the curved model gave 33.0, 39.8, 35.8 and 26.5 upright pixels for the index through little fingers in MCU_06, and 51.2 for the thumb in MCU_07. The scout measured 33, 40, 36, 27 and 52 pixels in those photographs. In MCU_05 the inward index and middle margins now match within one upright pixel. Measurements from the actual studio 07 pixels put the exposed index plate at approximately 11,600 px², up from 5,500, and the middle at 10,000 px², up from 5,100. The ring and little plates measure about 4,800 and 3,700 px². The studio macro is approximately 24° from MCU_05, so the photographic comparison uses its registered camera. The ring bed-to-proximal-skin luma difference in MCU_06 is about 17 displayed levels, against 30 in Round 2 and 22 in the photograph. The thumbnail reflection is quieter, though the plates still have distinctly outlined, pale beds and a relatively bright, continuous free edge. Scout’s measurements (`references/surface-landmarks/round-2-nails.md`) · Visible boundaries in the raw studio macro (`diagnostics/hand-round-003/private-comparisons/studio07-visible-boundaries.jpg`) · Actual pixel measurements (`diagnostics/hand-round-003/rendered-nail-areas.json`) · Measured oblique crops (`diagnostics/hand-round-003/private-comparisons/MCU_05-measured-nails.jpg`)

The three thumb-web folds are visible in MCU_03. The dorsal cleft stays open, and the ring/little Y no longer cuts deeply across the palmar pad. The revised wrist hair breaks into individual groups but looks sparser than the photograph. At the middle PIP, crossing folds now appear, though they are coarser than the source. The estimated elbow has a smoother silhouette and several narrow surface lines across the posterior joint. Native joint and hair crops (`diagnostics/hand-round-003/private-comparisons/nails-hair-recheck.jpg`) · Web and palm crops (`diagnostics/hand-round-003/private-comparisons/webs-palm-recheck.jpg`) · Elbow comparison (`diagnostics/hand-round-003/private-comparisons/elbow-recheck.jpg`)

The former white sliver at the oblique adductor origin is covered at both previously open control rays. View 11 also reveals a larger dark diagonal cleft and curved banding on the smaller head. These remain visible despite a closed manifold, open profundus corridor and zero detected contacts with adjacent solids. The transverse head, palmaris brevis and superficial flexors retain their prior appearance. Dissection comparison (`diagnostics/hand-round-003/private-comparisons/muscles-recheck.jpg`) · Actual muscle still (`renders/round-3/11-muscle-first-web.png`) · Attachment measurements (`diagnostics/hand-round-003/anatomy-changes.json`)

The wrist remains 57.91 × 44.27 mm and the photographed wrist-to-middle fingertip span is 194.82 mm. The proximal 260 mm radiale–stylion estimate comes from independent anatomy. The skin encloses all 142 internal surfaces. Metric audit (`diagnostics/hand-round-003/mesh-checks.json`) · Ranked construction record (`diagnostics/hand-round-003/corrections.md`)

| Raw still | Native pixels | Builder’s observation |
| --- | --- | --- |
| 01-full-hero.png (`renders/round-3/01-full-hero.png`) | 1800 × 1050 | The complete elbow and fingertips fit the diagonal frame. The arm tapers gradually toward the joint, and the former dark wrist stripe has gone. Hair now fades almost completely at this scale. |
| 02-close-beauty.png (`renders/round-3/02-close-beauty.png`) | 1280 × 1600 | The thenar and hypothenar mounds frame a broad palm hollow. Three creases converge at the first web. Under this light the middle crease reads as a dark ridge along one bank. |
| 03-palm-detail.png (`renders/round-3/03-palm-detail.png`) | 1440 × 1320 | The long arm of the ring/little Y has faded into the distal pad. A short diagonal crease remains. The thumb fan is visible, with a tightly pinched corner near its radial end. |
| 04-dorsal-nails.png (`renders/round-3/04-dorsal-nails.png`) | 1440 × 1560 | The four dorsal nail beds span more of their fingertips, with the thumb seen on edge. There is more knuckle relief and quieter wrist hair. The nail borders still stand out against the surrounding skin. |
| 05-radial-profile.png (`renders/round-3/05-radial-profile.png`) | 1520 × 970 | The thumb ball projects below the long fingers, and the wrist-to-palm transition stays continuous. A fine nail lip catches light on the thumb edge. |
| 06-ulnar-profile.png (`renders/round-3/06-ulnar-profile.png`) | 1520 × 970 | The little-finger profile separates the four pads, and bare skin breaks up the ulnar wrist. The photographed wrist tufts are darker and closer together. |
| 07-fingertip-detail.png (`renders/round-3/07-fingertip-detail.png`) | 1500 × 1060 | All four long-digit plates wrap farther around their pads. The index and middle show the largest newly exposed areas. Their free edges and proximal arcs remain sharp, and the beds appear more uniformly pale than the photographed nails. |
| 08-metric.png (`renders/round-3/08-metric.png`) | 1620 × 850 | The 200 mm physical ruler is legible with millimetre graduations. The corrected proximal contour narrows progressively from the single cut plane into the joint. |
| 09-bone-overview.png (`renders/round-3/09-bone-overview.png`) | 1440 × 800 | The radius, ulna, carpal rows, five metacarpals and individual phalanges remain visible at scale. The small carpal and apical refinements are subtle in this overview. |
| 10-posterior-elbow.png (`renders/round-3/10-posterior-elbow.png`) | 1440 × 1040 | The proximal cut joins a smoother taper. The former deep oblique hollow and dense hairs have receded. Several shallow, near-parallel lines cross the posterior joint, and the epicondyles are softly defined. |
| 11-muscle-first-web.png (`renders/round-3/11-muscle-first-web.png`) | 1024 × 880 | The index metacarpal is covered at the former white sliver. A larger diagonal cleft now crosses the proximal oblique adductor, and curved bands are visible on its belly. The transverse head remains continuous. |
| 12-muscle-palm-intrinsics.png (`renders/round-3/12-muscle-palm-intrinsics.png`) | 1000 × 920 | Palmaris brevis and the thenar and hypothenar bellies remain identifiable over their tendons. The oblique adductor also shows some banding at the edge of this view. |
| 13-muscle-flexor-pronator.png (`renders/round-3/13-muscle-flexor-pronator.png`) | 1220 × 720 | The superficial flexor bellies retain their fine lengthwise fibers and staggered transitions into tendon. Some borders at the common origin remain abrupt. |
| 14-mcu-01.png (`renders/round-3/14-mcu-01.png`) | 2448 × 2048 | The photographed thumb rotation and fingertip ordering hold. Web creases are visible from this oblique, while the palm and pads show less local tonal contrast than the source. |
| 15-mcu-02.png (`renders/round-3/15-mcu-02.png`) | 2448 × 2048 | The long diagonal on the ulnar pad has softened. The first-web folds converge into a sharper crease corner than is apparent in the photograph. |
| 16-mcu-03.png (`renders/round-3/16-mcu-03.png`) | 2448 × 2048 | Three unequal thumb folds and the near-overlap of the middle and ring digits now read in the same view. The two longer folds remain more uniformly channel-shaped than their photographed counterparts. |
| 17-mcu-04.png (`renders/round-3/17-mcu-04.png`) | 2448 × 2048 | The projecting thumb ball, end-on finger stack and smooth dorsal web opening are visible. The wrist and heel still read differently from the photo at this grazing angle. |
| 18-mcu-05.png (`renders/round-3/18-mcu-05.png`) | 2448 × 2048 | Broader index and middle plates reach the photographed inward sidewalls. The open dorsal cleft is preserved. The photographed keratin blends gradually into darker sidewalls, and wrist hair is denser in the source. |
| 19-mcu-06.png (`renders/round-3/19-mcu-06.png`) | 2448 × 2048 | The middle knuckle crest, its adjacent valley and crossing PIP folds are clearer. The PIP marks are heavier and fewer than the fine photographic network. The former wrist stripe has broken into fine hairs. |
| 20-mcu-07.png (`renders/round-3/20-mcu-07.png`) | 2448 × 2048 | The inward-turned thumbnail keeps its short pad projection and has a more diffuse reflection. The distal line remains bright and more even than in the source, and the bed remains pale. |

The private photographic comparisons are credited to Zicong Fan, Edoardo Remelli, David Dimond, Fadime Sener, Liuhao Ge, Bugra Tekin, Cem Keskin and Shreyas Hampali via Voxel51 XR20A, CC BY-NC 4.0. They are stored separately from the raw scene renders. All seven photographic comparisons (`diagnostics/hand-round-003/private-comparisons/manifest.json`) · Builder inspection (`diagnostics/hand-round-003/builder-inspection.json`)

Round 3 is ready for the independent visual judge.
