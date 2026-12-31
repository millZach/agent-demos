# Opal Dawn

Open **Opal-Dawn.blend** in Blender 5.2 to edit the character. Press F12 for the 1080 × 1920 front portrait. The first solid view uses vertex paint. The render adds the silk, feather, skin, jewel and night-sky shaders.

The **Opal-Dawn.glb** companion contains the complete rigged character, vertex colours, PBR materials, expressions and three takes. It opens in the portrait if a viewer leaves playback stopped. Some viewers immediately start the first clip. The gallery, cameras and custom Blender shaders stay in the native file.

## Pose and expression controls

The rig is already selected. Toggle Overlays and enter Pose Mode. The Dope Sheet’s Action Editor offers the three takes below. Duplicate a take before editing its keys.

| Take | Use |
| --- | --- |
| 01 Aurora | A four-second sway at 24 fps. Play frames 1–96. Frame 97 repeats frame 1. |
| 02 Moon Pearl | The opening portrait with the raised hand and the opposite wrist turned down. |
| 03 Nightfall | The over-shoulder pose. Choose camera 03. In collection 91, Observatory, make the Sidereal garden object selectable and set its Z rotation to 180° to put it behind the reverse view. Reset it to 0° for the front view. |

The armature properties `Blink.L`, `Blink.R` and `Part lips` run from 0 to 1. Key them on a copy of the action. The mouth control drives both the face and lip geometry. Each finger has three rotation controls. The wrist and forearm share roll through helper joints. The two gold fans each have a root, arc, tip and secondary control. The ponytail has eight joints, with separate ties and ribbon controls. The fabric and brooch have their own controls for poses that pull the hips and shoulders in different directions.

Use camera 04 for the complete wingspan. For a plain inspection render, hide collection 91 in the viewport and in renders and select the Dusk world. The optional source package contains a script for reproducing the front and rear portraits in one pass.

## Checks and limits

- Both files reopened in clean Blender processes. The 38 skinned meshes contain 530,196 triangles, 14 materials and a 108-bone rig. The skin boundary check found one connected, closed surface. Each vertex uses one to four joints.
- The software glTF viewer evaluated the default pose, two loop frames and the reverse pose independently of Blender. The maximum sampled point difference was under 0.001 mm. Browser and game-engine playback were not tested.
- The arm checks covered all 97 keyed and interpolated loop frames and both stills in each format. Beyond 65 mm of the shared shoulder joint, neither arm crossed the torso, thigh, wrap, ponytail or wing surfaces. The ponytail also cleared both wings, the torso and the wrap. The camera left at least 19 mm of horizontal space around the arms and nails. This test excludes the shoulder junction and does not cover every possible pose.
- Twelve painted areas matched the reference within 4.56 ΔE76 after a shared median colour correction. The four raised fingernails measured 0.31 to 2.68 ΔE76. These are local colour comparisons in the Blender portrait.
- The source and models use no image textures or external rig libraries. The file scan found no private filesystem paths. Keep the two accompanying licences with the models.
- The shape is a 3D interpretation of the two drawings. The eyelids, nose and chin are more sculpted in profile. The curls form larger groups, the bust and hip twist are subtler, the gold embroidery is finer and the fitted lining shows below the wrap. The lower fingers curl more tightly in depth. The raised elbow and wrists form more angular bends from some side views. The rear brooch, fan and ponytail are posed specifically for that view.
- The component scan also detects contacts where the lining meets the thighs and waist, where short curls meet the collar and where the rear wing base sits at the shoulder. In the portrait and loop checks, the outer wrap stayed intact. A sliver of the lining shows below the rear hem. Individual chain links and embroidery can read as broken lines in close-ups. Resetting the rig to its construction pose can place the ponytail inside the right fan. Start motion edits from one of the three takes.
- The four-second motion is a standing portrait loop. Hair, cloth and feathers are driven by the rig. There is no cloth solver or foot-contact system. The continuous skin is retained under the opaque bodice. The layered feather vanes, embroidery, hair, facial details and jewellery overlap at their attachment points. Check the waist, lower hem, shoulders and inner wings after large pose edits.

## Attribution

The hand and forearm geometry and pose data are adapted from Mesh Wizard by millZach, copyright 2026, under the included MIT licence. The underlying shapes come from Blender Studio’s Human Base Meshes under CC0. The thumb samples come from Stewart Smith’s handy.js, copyright 2020–2021, under the included MIT licence. Both licence texts are also embedded in the native file.
