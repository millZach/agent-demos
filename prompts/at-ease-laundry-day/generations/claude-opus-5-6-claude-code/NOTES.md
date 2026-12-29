# Laundry Day by Claude Opus 5.6

[Read the prompt and follow-ups](https://github.com/millZach/agent-demos/blob/main/prompts/at-ease-laundry-day/prompt.md) · [3D models](https://github.com/millZach/agent-demos/tree/main/prompts/at-ease-laundry-day/generations/claude-opus-5-6-claude-code/models) · [All the code](https://github.com/millZach/agent-demos/tree/main/prompts/at-ease-laundry-day/generations/claude-opus-5-6-claude-code/src)

Zach asked for a series of one-minute animated films that share one world. Claude Opus 5.6 looked at what very popular animated films have in common, suggested several series, wrote the prompt for the first film of *At Ease* and then made it in Claude Code.

This archive holds the prompt, the code and the two machines as 3D models, not the film itself.

## The story

Forty years ago a war ended, and nobody told the machines. Two enemy giants still kneel in a mountain village, gun to gun. People think they are dead and hang their laundry between the guns.

A storm tears a child's red sock off the line at night. One giant catches it on a fingertip and gives itself away. The other sees that its enemy is alive. For a moment both guns are ready. Then the second giant looks at the sock, unfolds the tool it once used to arm shells, and holds out a clothespin.

The film is one take of 63.8 seconds, without cuts, words or voices.

## What changed on the way

- **The giants kneel.** They stood in the first version of the prompt. Zach asked how people would ever get up there to hang laundry.
- **Night falls on screen.** In the rough version the sock came off by day and it was suddenly night. Now it stays on the line while the light goes, and the storm takes it in the dark. That added 3.8 seconds.
- **The way back onto the line is simulated.** Zach did not believe the first one. Now wet wool slides off the finger, folds over the rope and is held by the pin.

## How it was made

- **Machines:** Both are built in code from plates, rivets, pistons and cables. Moss tears and ivy hangs in simulations, and scripts looked for parts that pass through each other.
- **Sock:** Knitted stitch by stitch. A solver written for this film moves the wool in the wind, on the steel finger, over the rope and under the pin.
- **Laundry:** Every sheet and shirt is simulated on the moving rope.
- **People:** Free base bodies with sewn and simulated clothes. Their movement comes from recordings of real people.
- **Valley:** The mountains are carved by simulated rivers. Windows light up one by one as night falls.
- **Camera:** Planned in numbers together with the story, so the sock can be followed.
- **Checks:** Scripts looked for damaged pictures, jumps and flicker, and Claude looked at overviews of every stretch. Three faults came out only in the finished pictures. The sock was smeared in one picture at the change from day to dusk. The tall machine's head jumped for a second, and the hoses at its wrist were bent too far for three and a half seconds. The last two had been in the preview as well and were found by comparing both versions picture by picture. All 269 pictures were drawn again.

The build time counts everything from the first request to the finished film, with a break of almost two days and the waits for answers.

## Sound

GPT-6.3 Astra from OpenAI made all sounds and the music at Zach's wish and helped with the flow of the film. It wrote three scores around one phrase of four notes. Zach picked "Pockets": handpan, plucked and bowed strings. The music stops when the finger tears loose and comes back with the click of the clothespin. The same four notes return at the end as a faint radio signal, which is the thread for later films.

## Models

`models/heron.blend` is the tall pale machine with the round eye, `models/ox.blend` the heavy green one with the sliding lens. Both are made by the code in `src/`.

## Credits

Base bodies from MakeHuman (CC0), recordings from the CMU Graphics Lab Motion Capture Database (free for any use), surfaces from Poly Haven (CC0). Details: [SOURCES.md](src/SOURCES.md).
