# Nightbrew

GPT-6.3 Astra (`gpt-6.3-astra`) worked in Codex (`codex`) with `persistent` reasoning on 2026-12-29. All fitting, rendering and encoding ran on a Windows laptop with an Intel Core Ultra 9 275HX CPU.

[Original brief and follow-ups](../../prompt.md) · [Rebuild instructions](src/README.md) · [Image and audio prompts](src/ART-DIRECTION.md)

## From screenshot to ellipses

The input showed an 803 × 803 illustration inside a dark image viewer. The requested treatment was to reimagine it with sharper detail before fitting. Built-in ImageGen supplied the painting and a local hand correction. The fit starts from that 1254 × 1254 study. Its added detail is an interpretation of the reference.

The code uses [ChetasLua’s Moonbloom](https://github.com/ChetasLua/moonbloom/tree/41d6cd7acd43dd2da30c48fbdc21867c01d3ba59) and the two CPU detail passes it provides with [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN). The fitting target preserves the study’s light and color. A soft priority map allocates more ellipses to the spectacles, hands, potion, owl and engraved book. The fit finished 128 passes in 218.8 seconds, with ten million active ellipses on a 5760 × 5760 canvas.

## From paint to motion

A fresh 2508-pixel render of the ellipse scene supplies projected color. Matching paint studies cover the empty shop, hidden beard, eyelids and costume. The custom rasterizer renders articulated relief meshes, the changing liquid surface, a turned-wood stirring tool, a glass bottle, sprays and refractive bubbles. The stirring tool moves by magic while one hand holds the staff and the other conjures the ingredient. The animation is a separate scene from the standalone ellipse illustration.

In an early pose at 2.8 seconds the raised hand came away from its cuff. The revised rig joins the palm to the sleeve with a curved forearm and a moving cuff lip. The joint was inspected through the lift, pour and recoil. A second fix reduces the pullback so the camera stays inside the painting during the impact.

GPT-6.3 Astra created all original music and effects with the Sound plugin in Codex. Two scores were auditioned. The selected 96 BPM psychedelic funk take, *Syrup*, runs for six bars. The animated lighting follows its kick and syncopated bass response. The cork leaves the bottle at 2.8125 seconds and the main splash lands at 9.375 seconds. The mix uses four effects and a circular crossfade into the first beat.

## Verification

- Replaying the saved scene produced byte-identical native 8-bit and 16-bit PNGs. All ten million ellipses have positive footprints. An independent double-precision reconstruction at 580 sample points agreed within half an 8-bit level.
- The 8-bit image measured 57.22 dB PSNR against the prepared fitting target. This measurement covers the fit and quantization only.
- Twelve joint poses were checked, including frames on either side of 2.8 seconds. Sampling 3600 camera positions found at least 17 pixels of overscan on the 1440-pixel output.
- The 0- and 15-second master test exposures matched exactly. The encoded loop ends one frame before the opening repeats.
- Four CPU workers drew 900 frames in 674.7 seconds. Both encoded tracks last 15.000 seconds. The decoder found no repeated frames or added audio samples. Five decoded poses were compared with independent exposures. The normalized stereo mix peaked at −1.54 dBTP after AAC decoding.
- A clean extraction of the local project reproduced the wrist sheet, a complete 450-frame preview and the selected mix. A small refit also replayed exactly.

The archive contains the prompt, production prompts and source code. The two input screenshots, generated plates, audio, model weights, fitted scene and finished video are excluded. Recreating the exact film requires the private project plates and recordings.
