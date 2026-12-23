# Wide Open by Claude Opus 5.6

[Watch the film with sound](https://millzach.github.io/agent-demos/wide-open.mp4) · [Download the 1440p60 master, 1.04 GB](https://github.com/millZach/agent-demos/releases/download/wide-open-opus-5-6-v1/wide-open-opus-5-6-1440p60.mp4) · [Download in 1080p60, 301 MB](https://github.com/millZach/agent-demos/releases/download/wide-open-opus-5-6-v1/wide-open-opus-5-6-1080p60.mp4) · [Read the brief and follow-ups](https://github.com/millZach/agent-demos/blob/main/prompts/wide-open/prompt.md)

Claude Opus 5.6 made this film in Claude Code on December 22 and 23, 2026. It is one unbroken first-person shot of 107 seconds: a happy ayahuasca trip, seen through the eyes of the person who is having it. An eye looks up at them from the cup. They drink it and travel through space, time and seven other worlds to find out who was looking.

## The trip

- **0:00 The eye in the cup:** Dark brew in a wooden cup mirrors the round roof, and our own head is the pupil. We drink. A healer and eight others sit with us in an open round house on a river.
- **0:07 The blue:** A blue morpho opens its wings on the rim of the cup. The blue runs over our fingers and along the floor, and the healer's song hangs in the smoke as lace.
- **0:14 The bloom:** The posts turn back into trees. Hearts glow, light runs through our raised hands, and the rafters start to turn.
- **0:21 The third eye:** The butterfly lands between our eyes. The black bars above and below the picture turn gold, curve and open. They were eyelids. From here on the picture fills the whole screen.
- **0:29 Space:** We rise through the roof and over the forest. The river bends up into the sky and becomes the Milky Way, and stars open like flowers when our fingers touch them.
- **0:38 Time:** The butterfly becomes one long ribbon of its own wing beats. Seed, sapling and tree are one shape. We see ourselves from baby to old age, on the way to a tower of everything that ever lived.
- **0:47 The flower of worlds:** A lotus opens ring after ring. Its outer petals are windows into other places.
- **0:54 Seven worlds:** A sea where the sky should be, a coral city, a glass forest at night, mountains of feathers, rice terraces, an opal cave and a meadow of giant dandelions. Somebody in each of them is overjoyed to see us.
- **1:18 Who was looking:** The gold opens as an enormous eye, with the rafters, the stars and the flowers in its iris. Behind the pupil is a round window, and our own face looks down through it. We are in the cup.
- **1:29 Home:** The face laughs and drinks us. We pour down through ourselves, past our own heart, and out through our own eyes.
- **1:34 The dance:** Everyone is on their feet, and cords of light join their hearts.
- **1:40 Sunrise:** Everything settles back into what it came from. The stranger takes our hand, the butterfly flies off, and the eye looks up from the last of the brew.

## How it was made

One lead wrote the brief, planned the story, the clock and the joins, and moved the eyes and the head. Fifteen sub-agents, also Opus 5.6, each built one part: the house, the river and the light, the hands and the cup, the butterfly, the two close faces, the healer and the circle, the air, the flowers, space, time, two sets of worlds, the people in those worlds, the great eye, and the sound. Every model, face, texture and movement comes from their code. Nothing was downloaded for the picture: no models, no scans, no textures, no AI images, no reference photos.

Each part is a plain function of time, so any frame can be drawn alone and in any order. When Zach found the other worlds too fast, `src/film.py` stretched the time inside them, and the film grew from 79 to 107 seconds without building those worlds again. Only the lotus was made anew, because the first one stayed closed and the way into it felt abrupt.

There are no cuts. Where one part hands over to the next, a single thing fills the whole view and both parts draw it in the same place at the same speed: the night sky, the heart of a star, the open lotus, the gold.

Zach asked for a second opinion on picture and music, so GPT-6.3 Astra reviewed the timing once. Its best advice: a new world begins for the viewer when the rim of the gate leaves the picture, and not when we cross it. That moment now falls on the beat.

Blender 5.2.1 rendered 6,442 frames with Cycles at 2560x1440, with up to 64 samples, a denoiser and natural motion blur, on a rented Linux machine with eight NVIDIA RTX 5090 cards that several other projects were using at the same time. The build time in the metadata runs from the first go-ahead to the finished film and includes waiting for those cards and for answers.

## Sound

The music is a handpan piece at 102.75 beats a minute, made with ElevenLabs Music and chosen by Zach from six tracks. `src/music/tools/tracks46.py` cut the takes to the film bar by bar. No code plays notes in it. Voices, wings, wood, water and most other effects come from the ElevenLabs effect generator. The rest are recordings with CC0 or public-domain licences, among them the single handpan notes on the stars and at the gates. They are listed in `src/music/NOTES.md`.

## Checks

- The master has 6,442 frames at 2560x1440 and 60 frames per second and lasts 107.37 seconds. It was decoded from start to end without an error, and every one of its frames was compared with the finished picture it was made from.
- Every picture was compared with the next one, with separate tests for flashes, trembling, things that appear or vanish in a single frame, sudden steps of light and patterns that change completely. The strongest places each test found were looked at one by one at full size.
- Those tests found three faults, and all three are repaired: the water in the cup flickered (1:25 to 1:30), two blossoms flew right through the lens and turned single frames pink (0:43), and the light on the lotus bud jumped by two percent (0:46).
- The sound in the film is exactly in time with the finished mix at the four places measured. Loudness is -14.0 LUFS with a -1.2 dB peak.
- Each of the 6,442 frames of `final.mp4` and of the 1080p60 download was compared with the master.

## Where it differs from the brief

- **Length, size and music:** 107 seconds in 1440p at 60 frames per second, to a slow handpan piece. The brief asked for 70 seconds in 1080p at 30, to trance. Zach changed all of that in the follow-ups.
- **The healer's song** is a quiet hum near the start and at the end. The handpan carries the melody.
- **The worlds** pass every three and a half seconds. The brief asked for a new one every bar and then every beat. In the first rough version they were faster, and Zach found that much too fast.
- **The flower of worlds** is a lotus instead of an orchid, and the tower of life has people and birds in it but no jaguars or whales.
- **Most effects are generated.** The brief asked for real recordings of river, birds, wood, wings and breath.

## Known limits

- Stop on a single frame, and faces and hands still give away that this is computer graphics.
- Zach approved a rough version of the whole film with the same sound file. Since then came the motion blur, the three repairs above, smoother light on the blue wings (0:40) and lotus petals that no longer cut through each other (0:48). The final was measured and looked at in single frames, but nobody had watched it from start to end when it was handed over.
- The agents cannot hear. They measured the sound, and Zach judged it by ear.
- `final.mp4` is a small copy, 1024x576 at 60 frames per second, made to fit the archive. The feathers, the falling petals and the dance lose their fine detail in it. The two downloads show the film as it is.

## Rebuild

The steps are in `src/README.md`. The finished models, textures and sound takes are not in the archive because of their size, so the film cannot be rebuilt from this folder alone. `src/` holds the code that made them. This code was tried once in an empty folder: with the finished models and textures linked in beside it, it drew 14 frames from every part of the film, and they show the same pictures as the film. The steps that build the models were not run again there.

**Master SHA-256**

`9e26eedbf61fcd8b3360f56323dfc118547f535e197a8e412d072bae7272d8e4`
