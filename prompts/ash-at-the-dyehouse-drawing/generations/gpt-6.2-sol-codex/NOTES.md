# GPT-6.2 Sol (xhigh) — Build Notes

- **Prompt:** [`ash-at-the-dyehouse-drawing`](../../prompt.md)
- **Model:** `gpt-6.2-sol`
- **Harness:** `codex`
- **Reasoning Effort:** `xhigh`
- **Date:** `2026-11-17`

## Original Build / Review Notes

# Ash at the Dyehouse

- Final drawing.png (`drawing.png`), 3840 × 2160
- Revised thumbnail (`review/round-5/thumbnail.jpg`) and approved fourth-round thumbnail (`review/round-4/thumbnail.jpg`), both 400 × 225
- Canvas source (`drawing.html`)

## Final 1:1 crops

- Fracture, vermilion fountain and reflected bands in the ash (`review/round-5/crop-1930-460.png`)
- Woman’s expression and braced shoulder (`review/round-5/crop-1675-1080.png`)
- The two runners and their footing (`review/round-5/crop-2220-1320.png`)
- Reflected light on tile and stone (`review/round-5/crop-1830-1160.png`)
- Grip and gathered sleeve (`review/round-5/crop-1710-1420.png`)
- Indigo fold and vermilion edge (`review/round-5/crop-1100-470.png`)
- Stone treads and sandals at the threshold (`review/round-5/crop-2940-1420.png`)

## Rounds

1. Set the doorway, cloth and summit against each other, then placed the woman and child in the lane and the two runners farther down. Proof (`review/round-1/proof.jpg`)
2. Replaced the even scallops with overlapping charcoal impressions and gave the steps a steeper diagonal and individual stone joints. Proof (`review/round-2/proof.jpg`)
3. Turned the woman's gaze toward the fracture, added folds that pull in under her fingers, and broke up the red and indigo impressions. Proof (`review/round-3/proof.jpg`)
4. Let the outer ash fall toward the village, planted the woman's feet with contact shadows, and added a few loose threads and worn threshold marks. Proof (`review/round-4/proof.jpg`)

5. Widened the summit fracture and vermilion jets, broke red reflections across the ash, tiles and treads, and gave the woman a tauter expression and the far runner a raised sleeve and shorter, planted stride. Revised proof (`review/round-5/proof.jpg`)

## Verification

Compared the revised whole print, 400-pixel thumbnail and seven 1:1 crops with the approved fourth-round proof. The Node export took 12.1 seconds, and a second render matched it byte for byte. The approved fourth-round PNG is preserved.

The private build host preview (private preview link removed) serves only the finished PNG. Its HTTPS response matched the local file. The checkpoint server uses port 8201 and records its PID under `~/.local/state/zstack-preview/`. While the server is running, `~/.codex/skills/checkpoint/scripts/preview.sh up ash-at-the-dyehouse review/checkpoint` reuses the mapping.
