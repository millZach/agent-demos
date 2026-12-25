# Inside You by Claude Opus 5.6

[Read the prompt and follow-ups](https://github.com/millZach/agent-demos/blob/main/prompts/inside-you/prompt.md) · [3D models](https://github.com/millZach/agent-demos/tree/main/prompts/inside-you/generations/claude-opus-5-6-claude-code/models) · [All the code](https://github.com/millZach/agent-demos/tree/main/prompts/inside-you/generations/claude-opus-5-6-claude-code/src)

Zach asked for a prompt for a human cell that can be explored in the browser. It grew into seven cells. Claude Opus 5.6 wrote the prompt and then built the first cell in Claude Code: the Purkinje neuron, one of the most richly branched cells in the human body. A film of 26 seconds shows it in one unbroken camera move.

This archive holds the prompt, the code and the models, not the film.

## What is done and what is not

- **Done:** the neuron and three of its parts as models (one connection, a patch of outer membrane, a mitochondrion), a browser viewer with live cutting and a microscope view, and the film.
- **Not done:** the neuron does not work yet in the browser. Signals, the ride and the experiments of the prompt are still to come, and so are the other six cells.

## The film

One move, 26.25 seconds, 2560x1440 at 60 pictures a second:

- **0 to 4 s:** The whole fan of branches, 0.6 mm wide, and down to one bump on one branch.
- **4 to 10 s:** A nerve ending meets the bump. A plane cuts it open and shows the vesicles. One melts into the outer membrane and empties into the gap.
- **10 to 14 s:** A receptor on the other side catches the messenger, opens, and charged atoms pass.
- **14 to 19 s:** Along the edge of the membrane into the branch, to a mitochondrion that is just dividing.
- **19 to 21 s:** The cut turns into a grey electron microscope picture, worked out from the model itself.
- **21 to 26 s:** One dark line of that picture tips into depth: a ridge lined with turning motors that make the fuel of the cell.

## What is measured and what is not

- The tree has 60.7 mm of branches in 2,748 pieces and about 376,000 bumps. A study of human Purkinje cells measured 63.6 ± 4.6 mm and 2,750 ± 247 pieces.
- Sizes in the connection, the membrane and the mitochondrion come from papers that were opened and are linked in the four fact sheets in `src/facts/`. Protein shapes are surfaces of structures from the Protein Data Bank.
- What is simplified or unsure is marked there. The most important points: many numbers for the connection come from rats, real cells are even more crowded, and the output fibre is far longer in life.
- Things this small have no colour. The strong colours are Zach's wish, for showing it. The viewer has a button for quiet, realistic ones.

## How it was made

- **Branches:** grown by a program that fills a flat space and never lets two branches touch, then checked against the published numbers.
- **Closed bodies:** every membrane is a solid with an outer and an inner side, so any cut shows what is really inside.
- **Molecules:** hundreds of thousands of copies of about 30 protein and fat shapes, placed so that they do not overlap.
- **Viewer:** Three.js. The cut and the microscope view are worked out live from the solid bodies. No picture is stored.
- **Rebuilding:** `src/rebuild/setup.sh` makes the whole film again on an empty Linux machine with an NVIDIA card. That was needed: the rented computer vanished on the evening before the film was finished.
- **A lesson:** the first version of the film flickered faintly for half a second. Every copy got its shade from the name of its object, and the name depended on which picture a program had started with. No single picture looked wrong. See `src/NOTES.md`.

## Sound

Astra 6.3 from OpenAI made the music and all sounds at Zach's wish, and advised on the flow of the film. Zach picked the second version, with the warmer cello. The mixing script and the list of cues are in `src/sound/`; the sound files are not here.

## Models

Four Blender files, each at one moment of the film: the neuron, the connection, the membrane and the opened mitochondrion. The largest surfaces have fewer triangles than in the film, so that each file stays under 100 MB. The neuron file has the quiet colours, the other three the strong ones. `models/browser/` holds the small versions for the viewer.
