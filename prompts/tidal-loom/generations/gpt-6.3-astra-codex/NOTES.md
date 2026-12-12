# The Tidal Loom

[Watch the film](https://github.com/millZach/agent-demos/releases/download/tidal-loom-gpt-6-3-astra-v1/tidal-loom.mp4) · [Listen to Undertow](Undertow.m4a) · [Read the score](source/score.json) · [See the prompt](../../prompt.md)

Four drops of silver play a twisted double harp. At 20 seconds, two drops join and draw a bow across the lower strings. Listen for the opening D, A, F and E to return as a single chord.

*Undertow* runs for 60 bars in 4/4 at 96 BPM. The film uses the final 12 bars, from 2:00 to 2:30. The same score events drive the sample playback, the paths of the drops and the bending of each wire. The camera makes one continuous move from a single string out to the galaxy and back.

## Making the instrument

A pluck combines a recorded harp attack, a metal bar and a ringing wine glass. Contrabass gives the frame a low resonance. Bowed psaltery and cello carry the sustained notes. The samples come from [VCSL](https://github.com/sgossner/VCSL) and [VSCO 2 Community Edition](https://versilian-studios.com/vsco-community/). Both collections are released under CC0. The [recording credits](source/credits.txt) include source revisions, licenses and checksums.

The geometry, metal shaders, dust lanes and star field are procedural. The liquid surfaces follow the score and change profile as the drops merge. The wire vibrations are slowed to make the motion readable at 30 frames per second. This is an animated performance with a sample-based instrument.

## Rebuilding the film

Use Python 3.13, Blender 5.2.1, FFmpeg with libx264, libzimg and AAC, curl and an OptiX-capable GPU. Run these commands in the [source folder](source/). The download script fetches the individual recordings at the pinned revisions.

```sh
python3.13 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
mkdir -p checks studies logs
python source.py
python inspect_samples.py
python score.py
python instrument.py
python sky.py
blender -b --factory-startup --python-exit-code 1 --python build.py -- pack
blender -b final.blend --python-exit-code 1 --python render_final.py -- --start 1 --end 900 --out frames
bash encode_final.sh
```

The renderer accepts inclusive frame ranges and validates any existing frames before resuming. For this run, Blender Cycles rendered ten batches of 90 frames on an NVIDIA RTX PRO 6000 Blackwell Server Edition using OptiX. Each batch passed SHA-256 and PNG decoding checks before the next began.

## Final checks

The [contact sheet](contact-sheet.jpg) comes from the decoded film. All 900 frames matched their own source more closely than either neighbor. The [47 physical contacts](source/contacts.csv) land within half a frame of the score. The decoded audio showed zero sample lag against the master in both channels.

| Deliverable | Format | Integrated loudness | True peak |
| --- | --- | ---: | ---: |
| The Tidal Loom | 30 s · 1080 × 1350 · 30 fps · H.264 High · BT.709 · AAC stereo | −16.0 LUFS | −2.0 dBTP |
| [Undertow master](https://github.com/millZach/agent-demos/releases/download/tidal-loom-gpt-6-3-astra-v1/Undertow.wav) | 150 s · 24-bit PCM · 48 kHz stereo | −16.0 LUFS | −2.0 dBTP |
| [Undertow listening copy](Undertow.m4a) | 150 s · AAC · 48 kHz stereo | −16.0 LUFS | −1.9 dBTP |

The [encode script](source/encode_final.sh) reproduces the final format. The original MP4 has SHA-256 `6f77149fb25d7ab1cfbf11f27f4c245390fbb90345ecea9b9426dcaf32e99623`.

## Time and API estimate

GPT-6.3 Astra ran in Codex at maximum reasoning effort on December 11, 2026. The time from the first brief to the final verified encode was **3 hr 17 min 32 s**, including a 1 hr 41 min 53 s interval between preview preparation and the shared GPU slot. The final GPU run and transfers took 27 min 16 s.

The resumed builder logged 391 requests. The largest input was 245,991 tokens. Applying the [published GPT-6.3 Astra rates](https://developers.openai.com/api/docs/models/gpt-6.3-astra) for that context range gives the following estimate.

| Token category | Tokens | Rate per million | Estimated cost |
| --- | ---: | ---: | ---: |
| Uncached input | 654,373 | $8.00 | $5.23 |
| Cache writes | 0 | $10.00 or $20.00 | $0.00 |
| Cache reads | 55,574,016 | $0.40 | $22.23 |
| Output | 132,233 | $40.00 | $5.29 |
| **Total** | **56,360,622** | | **$32.75** |

This estimate counts the builder once across all resumed turns. It excludes planning and review by the supervising agent, as well as GPU credits.
