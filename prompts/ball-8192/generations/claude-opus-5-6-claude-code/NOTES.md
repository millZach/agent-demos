# Ball 8,192 by Claude Opus 5.6

**This folder describes the corrected film of December 24.** The videos linked here are still the first version of December 23: [watch it with sound](https://millzach.github.io/agent-demos/ball-8192.mp4) · [1440p60, 468 MB](https://github.com/millZach/agent-demos/releases/download/ball-8192-opus-5-6-v1/ball-8192-opus-5-6-1440p60.mp4) · [1080p60, 210 MB](https://github.com/millZach/agent-demos/releases/download/ball-8192-opus-5-6-v1/ball-8192-opus-5-6-1080p60.mp4). The corrected film is not hosted here. [Read the brief and follow-ups](https://github.com/millZach/agent-demos/blob/main/prompts/ball-8192/prompt.md)

Claude Opus 5.6 made this film in Claude Code from December 22 to 24, 2026. It is one unbroken shot of 62 seconds. A ball goes round a ring, meets a dead end and becomes two. It remakes the idea of a 2D simulation, [One Spinning Arm vs Thousands of Balls](https://www.youtube.com/shorts/JN45PEsm3lE) by OrbRush, as a real machine of brass, steel and glass in an old brick workshop.

## The film

- **0:00 One ball:** The camera rides in the channel behind a single red ball that the steel arm pushes along. At 0:03.5 the ball meets the spike and becomes two.
- **0:05 The machine:** The camera leaves through the round port in the lid and rises until the whole machine is in view. Two, four, eight, sixteen.
- **0:17 Underneath:** It drops past the rim and under the glass floor, and sinks until the whole track is in view. The balls double over our heads at 0:17, 0:20 and 0:23.
- **0:24 Straight above:** The camera comes up at the front, past the counter, and from 0:27.5 to 0:34 it hangs straight above the machine. From there one sees every ball double: to 512, to 1,024 and to 2,048.
- **0:35 No room:** It eases into a wide view of the whole drum. At 4,096 hundreds of balls press against the lid, the arm jerks and hair-thin cracks run through the glass.
- **0:39 The burst:** The thirteenth doubling finds no room. The lid lifts and breaks, the bolts snap one after another and the brass wall tears open at the gate.
- **0:39.5 Almost no time:** Within half a second, time slows to a hundredth. The camera goes one and a third times round the cloud, dips below it and flies up through its middle, while balls still split in the air.
- **0:53 Time comes back:** Thousands of balls hit the floor. The bucket rings, and the stool goes over.
- **0:57 One more:** One red ball rolls to the piece of rail that still holds the dead end. Seen exactly from the side, it touches the tip of the spike at 1:01 and becomes two.

## How it was made

One lead wrote the simulation, the camera, the assembly and the checks. Four sub-agents, also Opus 5.6, each built one part: the machine and its balls, the workshop, the breaking glass and metal, and the sound. Every object is modelled in code. The photo textures of brick, concrete and wood are CC0 files from Poly Haven, listed in `src/workshop/NOTES.md`.

The movement comes from a simulation. A solver written in C++ for this film (`src/lead/sim2.cpp`) moves every ball with friction, spin and contact, and an arm whose motor has limited strength. In the last round its gear cannot be turned backwards, so the arm stalls against the balls and stays there. The counts are exact after every doubling: 1, 2, 4, 8, up to 4,096. A second program (`src/lead/burst2.cpp`) takes over at the thirteenth. It solves the balls together with 299 broken pieces of glass, brass and steel, the arm, the bucket and the stool. The splitting alone drives the cloud outward: each half needs room to grow. 8,192 balls leave the machine, and the red one makes it 8,193 in the last second.

Some of it is directed, because a film needs that:

- The bolts, the lid and the wall give way one after another on a fixed timetable.
- The piece of rail with the dead end is steered to the place of the last scene, another piece of rail is steered at the stool, and the red ball is guided to the spike.
- Balls and pieces that would hit the camera or block the red ball are pushed aside.
- The 4,350 smallest crumbs of glass and metal follow simple throwing curves.

The slow part is simulated at its real, slow times, so nothing is blended between frames. The camera path was planned from the same data and keeps clear of everything solid. The closest thing passes 12.7 mm from the lens, outside the picture.

Four things were changed after the simulation, each by a small script that says what and why:

- The brass slats of the curved guide sink a little earlier and rise a little later than the simulation needs, so one can see them make way for the arm (`slats_wide.py`).
- The first doubling is slower. The camera is 6 cm away, and in the simulation both halves hopped out of the picture (`first_split.py`).
- Where the arm squeezed two balls into each other, they and their neighbours are pushed apart again, by 5.6 mm at most (`unpinch.py`).
- The counter follows the crack: its wheels stand on the new number when the last ball of the round has split (`wheels_run.py`).

Blender 5.2.1 rendered 3,720 frames with Cycles at 2560x1440 and 48 samples, on a rented Linux machine with eight NVIDIA RTX 5090 cards that several other projects were using at the same time. The build time in the metadata runs from the first message to the first finished film and includes waiting for those cards. The first rented machine went away during the night. The simulation was run again on the second one and gave the same numbers, bit for bit.

## Repairs after the first look

The final was already being rendered when Zach saw two faults: the arm seemed to cut through the curved guide, and it snapped back at the burst. The slats got more time, the arm got its one-way gear, and the last seconds in the drum and the whole burst were simulated and rendered again. Zach also asked for a second model as a reviewer. Astra 6.3 went through the film and found that the first ball left the picture while it doubled, that a ball streaked past the lens at 0:54, and that the two balls were out of view while the camera rises at 0:06. All three were repaired too. From 0:04 to 0:07 the camera keeps its path but now turns with the two balls, so one sees the arm push them round. Then it reviewed the repaired film from start to end. It found nothing that had to be repaired, but it noticed the stump of a bolt that showed through solid brass at 0:40. That was repaired as well.

## Corrections after the first finished film

Zach watched the finished film and found four faults. The simulation of the drum, the burst, the camera and the sound were made again, and 2,864 of the 3,720 pictures were drawn again. The first 14 seconds are the same as before.

- **Too close at 0:38.** The camera was almost touching the balls when the machine filled up. Now one sees the whole drum from 0:35 until it bursts.
- **Never straight above.** Now the camera hangs straight above the machine for more than six seconds, through the doublings to 512, 1,024 and 2,048.
- **The red ball missed the spike.** In the old ending it turned into two a few millimetres beside the tip, without touching it. Now the ball is led onto the axis of the spike, and only a real touch of the tip counts.
- **Not every ball went down the track.** In the old film the balls that lay outside the track doubled too, without a reason one could see. Now the arm gathers the balls and leads every one that fits into the track before the spike is hit. About 350 balls fit. From 512 on the rest stands behind the full track, touching it, and the crack starts at the spike and runs from ball to ball. A ball that stands alone splits only when a ball that has already split touches it.

Four smaller things came out of our own checks of the previews: the stool goes over again (a torn piece of the guide hits its legs), the counter is closed underneath, so nobody reads the back of its wheels from below, the last click sounds at the moment of the touch, and the first preview had the old film's sound by mistake.

## Sound

The music is an original piece for handpan and strings, written in `src/sound/music.py`. Every doubling falls on the first beat of a bar, and one long chord holds through the frozen burst. It is played with recordings of single notes: a real handpan, the VSCO 2 orchestra and a cello from the University of Iowa. Every other sound is cut from real recordings too, and starts from a list the simulation writes: which ball splits when, how far away it is, and on which side. `src/sound/SOURCES.md` lists every recording.

## Checks

- **Every picture:** scripts checked all 2,864 new frames for size, darkness, bright specks, grain, sudden changes against the frames before and after, balls drawn in a wrong colour, and against the same moment of the preview Zach had approved. The finished film was searched for black, repeated and jumping frames. Nothing was broken. The few frames that stood out were looked at: balls that fall close past the lens, the falling stool, and sunlit metal in front of balls. Twice a card ran out of memory while drawing. Both programs stopped, and fresh ones drew the rest.
- **By eye:** the whole finished film as contact sheets, and picture by picture the falling stool and the last doubling. No fault was found.
- **Counts:** read from the ball data of the pictures themselves (`count_rounds.py`): in every round every ball splits exactly once. 1, 2, 4, and so on up to 4,096 in the machine, 8,192 after the burst and 8,193 at the end. In rounds 10, 11 and 12 four, one and one balls stood alone and waited for the touch of a neighbour. In all other rounds the crack reached every ball directly.
- **Camera:** its distance to every solid thing was measured in every frame. The closest is 12.7 mm away, far outside the picture.
- **Sound:** every effect starts within half a thousandth of a second of its event in the simulation. In the finished film the loudness is -16.2 LUFS and the highest peak -1.1 dB, and the last click sounds within 5 milliseconds of the touch. The agent measured the sound but cannot hear it.
- **A second model:** Astra 6.3 reviewed the first film twice, before and after its repairs. It has not reviewed the corrected one.
- **The code in this folder:** drum, burst, camera and sound list were built again from the code in this folder, in seven minutes. Every file was the same, bit for bit.

## Known limits

- How a ball splits is a rule, not physics: it opens along a slit, and each half swells to a full ball in about a tenth of a second. Everything around it reacts to that growth.
- The brief asked for a counter that jams between 4096 and 8192. In the film it reaches 8192 just before it is torn off, because the number is easier to read that way.
- Which ball goes where is helped along: the arm and a soft pull lead the balls into the track. How the crack runs from ball to ball is a rule we wrote.
- The brief asked for a single layer of balls up to 512. In the simulation they already pile up from 128 on, where the arm pushes them.
- The glass and the brass break along lines laid out in advance, on a fixed timetable. The simulation decides where the pieces fly.
- The 4,350 smallest crumbs do not touch the balls.
- The five extra cameras from the brief exist and were shown as small previews. Only this film was rendered at full quality.
- Astra 6.3 would still like the camera to show how the arm picks up the first two balls at 0:05.

## Rebuild

The steps are in `src/README.md`. The simulation takes about five minutes on a processor. The photo textures are downloaded by a script. The sound recordings are not in the archive, but each one is linked. Drum and burst are chaotic: another compiler gives another run. The check sums of the run in the film are in `src/lead/sums2.txt`.

**Master SHA-256 of the corrected film**

`04576261ea114afbc83c82658ed7c25abb6a33553e8b3f9291b1e53d52fe763e`
