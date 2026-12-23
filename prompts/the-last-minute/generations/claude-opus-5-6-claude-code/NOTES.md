# The Last Minute by Claude Opus 5.6

[Watch the film with sound](https://millzach.github.io/agent-demos/the-last-minute.mp4) · [Download the 1440p60 master, 399 MB](https://github.com/millZach/agent-demos/releases/download/the-last-minute-opus-5-6-v1/the-last-minute-opus-5-6-1440p60.mp4) · [Read the prompt and follow-ups](https://github.com/millZach/agent-demos/blob/main/prompts/the-last-minute/prompt.md)

Zach asked for an original idea for a hyper-realistic Blender film of 45 to 60 seconds and picked this one from four. Claude Opus 5.6 then wrote the prompt and made the film in Claude Code, from the afternoon of December 22 to the morning of December 23, 2026.

The film is computer-made from start to end. It is one shot of 60 seconds without a cut. Midnight lands at exactly 0:56, so anyone who presses play at 11:59:04 PM on December 31 reaches it together with the film.

## The film

- **0:00 The pop:** A champagne cork creeps out of a bottle in the snow on a rooftop and pops at 0:01. At 0:02.5 the world stops, with the cork, the spray and the snow hanging in the air.
- **0:04 The fall:** The camera tips over the ledge. The crossroads folds open below, with one traffic cone still stuck to the road, and the camera drops through it.
- **0:08 The Well:** A spinning drum of 365 steel plates, one for each day of the year, is braked to a stop. At 0:12 four lock bolts begin to slam home, one a second.
- **0:16 2026 goes out:** A crane lifts the old year off its axle and sets it into the wall of years at 0:24.
- **0:24 The wall of years:** One decade a second, from the 2010s back to the 1940s. Every drum has worn in its own way: 1969 is gray with moon dust and has one boot print, 1977 has a gold plate grooved like a record, and 2020 is locked in a cage.
- **0:32 The dive:** Steel turns to iron, bronze and stone. At the bottom, more than four kilometers down, lies a flat stone with 365 scratches: the first year anybody counted.
- **0:37 The lift:** 2027 starts to come down from above, and its counterweight pulls the camera back up in about two seconds.
- **0:40 2027 comes in:** The new year is polished like a mirror. It settles into place at 0:43 and the bolts let go one by one.
- **0:48 Back up:** The camera shoots out through the closing road and up the front of the building, to the same cork in the air.
- **0:56 Midnight:** The cork flies on, the snow falls again and the sky over the city fills with fireworks.

## How it was made

One lead planned the camera, the timing and the sound and put the film together. Six sub-agents, also Opus 5.6, each built one part: the drums; the Well and its wall of years; the machine with its brakes, bolts and crane; the rooftop with the bottle and the spray; the city; and the hatch shaft with the first stone. Zach approved the first still, chose the music, asked for a gentler opening and approved a full preview before the final was rendered.

- **Models:** Everything is built, textured and moved by Python scripts. There are no downloaded models, textures or scans, and no AI-generated pictures or video.
- **Years:** Each year from 1940 to 2026 has one line in `source/drum/years.md` that says how its drum has worn, and the model follows it. Leap years have 366 plates, and weekends are a little shinier than weekdays.
- **Camera:** One continuous path through a single space that reaches from the rooftop to the first stone, 4.4 kilometers further down.
- **Render:** Blender 5.2.1 Cycles drew 3,600 frames at 2560x1440 with 64 samples, and 128 for the wall of years. That took about 22 to 25 hours of one NVIDIA RTX 5090, spread over eight cards in about three and a half hours. Other projects were using the same cards.

The build time in the metadata runs from the first message to the finished film. It includes waiting for approvals and cards. It also includes starting the final again from the first frame, because the first rented machine was deleted overnight with about 1,380 finished frames on it.

## Sound

The tune is "Auld Lang Syne". It is hidden in fragments until midnight, when the full orchestra plays it. Music, lock bolts and clock share one pulse of 120 beats per minute. In the wall of years the first two lines are played once, two beats per decade, each in the sound of that decade.

The arrangement in `source/sound/music.py` is played with recorded single notes of real instruments. The bolts, brakes and chains are recordings of drums, anvils, cymbals and chains, slowed down to the size of the machine. The cork, wind, bells and fireworks are recordings too. A few layers under the orchestra were generated with ElevenLabs Music.

## Credits

- Tune: "Auld Lang Syne", traditional, out of copyright.
- Instruments: [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE), recorded by Sam Gossner and Simon Dalzell (CC0).
- Sound effects: [Mixkit](https://mixkit.co/license/) (Mixkit Sound Effects Free License).

Every recording is listed in [source/SOURCES.md](https://github.com/millZach/agent-demos/blob/main/prompts/the-last-minute/generations/claude-opus-5-6-claude-code/source/SOURCES.md).

## Checks

- All 3,600 rendered pictures were opened and read in full. None is missing or damaged.
- Every second picture of the master was compared with the preview that Zach approved. The usual difference is 1 of 255. Only the fast rides differ more, because the exposure is half as long at 60 pictures a second.
- Every year from 1940 to 2026 can be read on a paused picture. Each stands whole in the frame for at least 0.8 seconds, with digits 35 pixels tall or more at 1080p.
- The master has 3,600 frames at 2560x1440 and 60 frames per second and lasts exactly 60 seconds. It was decoded from start to end. Loudness is -14.0 LUFS with a -1.2 dB peak.
- The code in `source/` was unpacked into an empty folder and set up from nothing. The wear maps, the spray and the foam came out identical. Eleven test frames, spread over the whole film, differ from the master's raw pictures by less than 0.1 of 255. The sound recipe was run as well and gives the film's music and effects without the ElevenLabs layers.

## Known limits

- The first seconds differ from the prompt at Zach's request. See the follow-up instructions.
- `final.mp4` is a smaller 1080p encode made to fit the archive. Spray, snow and the night sky are cleaner in the master.
- The recordings and the ElevenLabs layers are not in the archive, so the exact sound cannot be rebuilt from this folder alone.

## Rebuild

The steps are in [source/README.md](https://github.com/millZach/agent-demos/blob/main/prompts/the-last-minute/generations/claude-opus-5-6-claude-code/source/README.md). `source/` holds all the code that made the pictures and the sound.

**Master SHA-256**

`a81ee916842c541c5ba950c2fb91ef483966a8dd1f3ff47aa3a134df1c4fc545`
