# Order: twelve repaints of three famous paintings

You draw twelve pictures for a short film series called "If they had painted it". Each film shows a public-domain masterpiece, then how four other artists might have painted the same subject. One picture melts into the next, so the main shapes must stay in the same places.

Work only in `looks/`. Write nowhere else. Start no subagents. Use your built-in image tool (skill imagegen, built-in mode, NOT the CLI or an API key).

## How
- For every picture, load the original with `view_image` and use it as the edit target. Always start again from the ORIGINAL, never from another repaint.
- One call per picture. Look at each result yourself at full size. If it breaks a rule below, redo it once with one clear correction. Keep the better one.
- Highest resolution the tool offers, same width-to-height ratio as the original. If the tool cannot give the exact ratio, take the nearest and do NOT crop or stretch it yourself; tell me the size.
- If the tool refuses an artist's name, describe the technique without the name.

## Rules for all twelve
1. Not a filter. The artist builds the picture new: their own shapes, light, colour, brushwork, material and simplifications. Someone who knows art should name the artist in one second with no caption.
2. Locked composition: camera, crop and the listed landmarks stay in the same place and size (within about 3 % of the picture width).
3. The painting itself fills the whole image, straight on, edge to edge. No frame, wall, canvas edge, border, shadow, mock-up, glare.
4. No text, no signature, no monogram, no stamp or seal anywhere.
5. Do not copy a specific existing work by the artist, and do not paste in their most famous props (no melting clocks, no copied figures). Borrow how they paint.
6. Real material at close range: brush hairs, ridges, wood grain, paper fibre, whatever that artist's surface has. No smooth plastic look, no digital glow.

## A. Starry Night: original `starry-0-original-2048.png`
Landmarks: crescent moon top right; big double swirl in the middle of the sky and the small swirl right of it; the ten glowing stars; tall dark cypress left; church spire just right of centre; rolling hills; village along the bottom.
- `starry-1-monet.png` Claude Monet: cool misty dawn, small broken dabs of lavender, peach, blue-green and pale gold, no black and no outlines. The swirls loosen into drifting cloud that catches light, the stars are soft trembling touches, the cypress is violet and deep green, the village dissolves in haze.
- `starry-2-hokusai.png` Katsushika Hokusai: colour woodblock print on warm handmade paper. Flat Prussian blue and indigo shapes with fine key lines, smooth hand-wiped gradation in the sky, faint wood grain. The swirls become curling currents with small clawed foam fingers. Moon and stars are plain paper-coloured discs with thin rings. The church spire becomes a slender pagoda with its spire in exactly the same place, the houses get Edo-period roofs, the cypress is a dark, crisply cut tree.
- `starry-3-dali.png` Salvador Dalí: flawless, razor-sharp oil, a silent desert plain in low amber side light with very long shadows, deep blue-green evening sky fading to gold at the horizon. The swirls are smooth solid ribbons floating in the air. The stars are soft and heavy like warm wax and drip slowly downward. The cypress is a tall, eroded, half bone, half rock figure held up by a thin wooden crutch. A tiny lonely church throws an enormous shadow. No clocks.
- `starry-4-klimt.png` Gustav Klimt: gold leaf. The sky is hammered gold with great spiral scrolls exactly where the swirls are, stars and moon are jewelled concentric discs in gold, silver and enamel colours, the cypress is a tall robe-like shape filled with black, silver and gold rectangles and triangles, the hills are flower mosaics, the village a dense patchwork of small coloured facades. Real leaf seams and small cracks.

## B. Mona Lisa: original `mona-0-original-2048.png`
Landmarks: head, eyes, nose and mouth in exactly the same place and size; shoulders; crossed hands at the bottom. She must stay recognisable as the Mona Lisa in every version, looking at us with the same small smile. Adult woman, clothed as in the original in the way each artist would dress her.
- `mona-1-vermeer.png` Johannes Vermeer: soft daylight from a window on the left just outside the picture, pearly skin with hardly a line in it, small round touches of light. Ultramarine and lemon-lead yellow cloth, a cloth over her hair, a pearl grey plaster wall with nail holes. The original landscape is now a painted landscape hanging on that wall behind her. Quiet, cool shadows.
- `mona-2-vangogh.png` Vincent van Gogh: thick, separate, directional strokes that run around her face like water around a stone, face in greens, ochres, pinks and pale yellow, dark blue contours, dress in deep blue-green stripes of paint, the landscape turned into a rolling, swirling field and sky. Heavy ridges of paint.
- `mona-3-kahlo.png` Frida Kahlo: frontal calm intensity, smooth, precise, folk-painting oil on metal. A wall of big veined jungle leaves behind her, exactly drawn, a few insects and dry twigs. Fresh flowers and a woven ribbon in her hair, an embroidered Mexican blouse and shawl in red, ochre and green, a plain stone necklace. It is still the Mona Lisa's own face, NOT Frida Kahlo's: no joined eyebrows, no moustache, no portrait of the artist.
- `mona-4-picasso.png` Pablo Picasso around 1937: the head breaks into large flat planes, front view and profile in one face, one eye seen from the front and one from the side, both eyes and the mouth still near their places. Strong black contours, acid yellow, violet, green, red and blue, striped and hatched areas, hands turned into sharp fans of fingers, the landscape cut into angular pieces like a room. Visible, quick, matte oil paint.

## C. The Great Wave: original `wave-0-original-2048.png`
Landmarks: the huge wave on the left and its breaking crest; the hollow under it; the small peaked wave in front; Mount Fuji small in the centre right; the long boats; the rising swell on the right. The box with writing and the signature at top left must be GONE in every repaint: plain sky there.
- `wave-1-turner.png` J. M. W. Turner: a storm of light. Wet, scraped, scumbled oil, white-gold sun burning through spray, umber and slate water, everything drawn into one turning vortex. The boats are nearly lost in foam, Fuji a pale ghost.
- `wave-2-seurat.png` Georges Seurat: only small, separate, regular dots of pure colour, clearly visible as dots: blue beside orange, violet beside yellow. Still, stiff, almost geometric calm, late-afternoon light, simplified smooth contours. No dotted border.
- `wave-3-matisse.png` Henri Matisse's late paper cut-outs: sheets of gouache-painted paper cut with scissors and pinned on. A few big, bold, flat shapes in cobalt, ultramarine, white, black, coral, leaf green and sunny yellow. The foam fingers become seaweed-like, leafy cut shapes. Slightly uneven brushed gouache on each piece, thin real paper edges with tiny shadows.
- `wave-4-pollock.png` Jackson Pollock: dripped, flung and poured enamel on raw canvas, long looping skeins of black, white, aluminium, deep blue and a little ochre and rust, splashes and puddles that dried with wrinkled skins. No drawn outlines and no brush strokes, but the density and colour of the threads still let you see the great wave, its crest and the tiny Fuji when you step back.

## When finished
Write `PROMPTS.md` with the exact prompt used for every kept picture. Then answer with one line per picture: file, pixel size, what you would still criticise. Be honest about weak ones.
