# Claude Opus 5.5 (xhigh) — Build Notes

- **Prompt:** [`volcano-village-drawing`](../../prompt.md)
- **Model:** `claude-opus-5-5`
- **Harness:** `claude-code`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-11-17`

## Original Build / Review Notes

# REVIEW — The Moment His Feet Stop

**Final:** `drawing.png` (3840×2160), rendered from `drawing.html` by `node render.mjs drawing.html` in ~14 s. The output is deterministic: two runs gave byte-identical PNGs.

## Crops from the last round (1:1)
- `crop-2250-980.png`: the grip and both faces. Her fist is on his sleeve, and the sleeve's stripes run up from her fist to his shoulder. His hand is lost in the dragged cuff. Her brows are raised, white shows above the pupil, and her mouth is open on the call. He looks back at the village.
- `crop-900-700.png`: the village: the lit doorway with a lamp stand, the tidy rectangle of lamplight on an empty stone step, villagers bunched toward the bridge foot, and the stone embankment.
- `crop-1150-250.png`: the mouth of the mountain: the one hot pale-yellow fleck, vermilion lava cut from the dark cone, and fanning ravines.
- `crop-1150-950.png`: crooked red reflections breaking up between the bridge pilings, with the far deck lit by the fire.
- `crop-0-0.png`: the sheet edge and the indigo sky: the hand-inked block edge on bare kōzo, irregular woodgrain, charcoal hatching and falling ash.
- `crop-2700-1850.png`: the near deck: indigo wax-pencil hatching, long plank cuts, susuki reeds on our bank, and the bottom edge of the print.

## Rounds
- **Round 0:** Built the paper (kōzo tooth, long fibres, baren rubbing, woodgrain) and a pigment printer, so every block catches only the peaks of the tooth. Blocked in the sky, plume, cone and a diagonal bridge composition. Looking at it, the fibres read as a white wormy net and the tear as a clean oval. Toned both down.
- **Round 1:** Added the village, black water, bridge with pilings, and the two figures as silhouettes. The village roofs printed as blobs, everything there was dark on dark, and the figures were stiff dolls. Redrew the village as cut polygons with people, and re-posed the figures.
- **Round 2:** Rebuilt the figures: her lean, kimono with kasuri marks, his striped rust kimono with the stripes converging into her fist, faces, sandals, and a four-finger fist. Fixed a bug that had printed every pupil, the hair bun, the stones and the trees at the wrong opacity. Made the hair solid with fine carved strands at the hairline, and gathered the sleeves with a vermilion tasuki.
- **Round 3:** Lightened the water toward the horizon. Printed the tear in Prussian blue and strengthened the reflections. Darkened the near deck so the sister stands off it. Cut the village out of the volcano block, so the walls read. Drew stone courses, added a dark band wiped along the top of the sky in the woodblock manner, reeds and ash flecks. Added hatching in three directions, ghost construction lines, two rubbed-out marks, thumb smudges and the broken margin. Broke the ripple cuts into tapered pieces and grounded the feet with contact shadows.
- **Round 4** (after an independent critique): The thumbnail read as children walking hand in hand. Now she pitches forward and he leans back on his planted heel, the grip pinned between them so the sleeve visibly stretches. His hand is hidden, which removes the hand-holding read. Gave her brows a fear shape instead of anger, and opened his eye wider. Blew the fountain off-centre with a ragged hot fleck. Removed the tear's outline and dragged ash strands across it. Quieted the concentric woodgrain on the deck and water. Varied the pilings, made the reflections crooked and brighter, and varied the roofs, windows and villager clusters. Made the woodgrain irregular, and cut memory use so the render survives the machine's out-of-memory killer.

## What I would still push
The figures are still flatter and more doll-like than the reference hands and faces. The tear's edge is crisper than a real torn plume, and a few flying lava sparks near the fountain read as red leaves.
