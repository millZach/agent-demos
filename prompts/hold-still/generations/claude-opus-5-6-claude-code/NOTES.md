# Hold Still by Claude Opus 5.6

[Read the prompt and follow-ups](https://github.com/millZach/agent-demos/blob/main/prompts/hold-still/prompt.md) · [3D model](https://github.com/millZach/agent-demos/tree/main/prompts/hold-still/generations/claude-opus-5-6-claude-code/models) · [All the code](https://github.com/millZach/agent-demos/tree/main/prompts/hold-still/generations/claude-opus-5-6-claude-code/src)

Zach asked for a prompt: a famous, very old tree, and everything that has gone on around it, as accurately as possible, in 45 seconds. Claude Opus 5.6 picked the General Sherman Tree in Sequoia National Park, wrote the prompt and then made the film in Claude Code.

This archive holds the prompt, the code and a model of the tree, not the film itself.

## What changed on the way

The prompt describes a camera that rides up with the tip and circles the trunk. After a full preview Zach asked for something simpler: one steady shot, with the tree in the middle and only the world around it changing. Later came three more wishes: show how the burn scar was made, keep the whole tree in view, and explain the broken top. So the film now has 3.2 extra seconds in which lightning breaks off the top. It is 48.2 seconds long.

## The film

- **181 BC:** A seed lands in warm ash after a forest fire and sprouts.
- **To AD 698:** The young tree climbs out of the forest. The camera backs away as it grows, and stays on the same side from then on.
- **699:** Lightning breaks off the top, and the great fire of that year burns the tall black hollow into the foot of the trunk.
- **About 1000 to 1400:** The dead giant next door topples and rots into the ground.
- **To about 1860:** Fires come back again and again, new bark rolls over the edges of the wound. Families of the Western Mono camp under the tree in summer. Then settlers and cattle.
- **1880s to 1903:** Loggers with a long saw, then the first wagons on the new road, with Black troopers of the Ninth Cavalry.
- **1905, 1911, 1913:** Three real photographs, rebuilt: eight people on the roots, an early open car, nine cavalrymen in a row.
- **1924:** One of the last grizzlies of California passes.
- **To 2021:** Without fires the forest closes in. In January 2006 the largest limb falls. A crew burns the undergrowth in 2019, and in 2021 firefighters wrap the trunk in foil.
- **2024 to today:** The first climbers, then visitors.

## What is known and what is not

- Nobody knows the exact age. About 2,200 years is the best estimate. The start in 181 BC is chosen because the rings of another old tree in the same forest show a burst of growth after a fire that year.
- The top of the real tree is dead and broken. When and how that happened is not known. The lightning of AD 699 is our guess, and so is the tie between that fire and the hollow. That there was a very large fire in the forest that year is documented.
- The tall hollow faces east in nature. In the film it is turned towards the camera, so that one steady shot can show it.
- The camp, the settlers, the cattle, the saw, the wagons and both grizzlies belong to this forest and these years, but nobody recorded them at exactly this tree.
- The people have invented faces.

## How it was made

- **Tree:** The trunk is a mathematical shape that depends on year, direction and height, so bark ridges, scar and healing edges grow without jumps. Sizes follow published measurements, and the foot follows a laser scan of the real tree.
- **Forest:** Ground, slope and the trees of today come from the free laser scan of the US Geological Survey. Older forests are grown backwards from it, with the kinds of trees that live there.
- **Fire:** The great fire is a gas simulation, written for this film, that burns on the outline of the trunk as the scar opens.
- **People and animals:** Built from free base models, with clothes that were draped by simulation and steps that plant on the real ground.
- **Checks:** Scripts looked for bodies that pass through each other, for flashes and for damaged pictures, and every scene was held next to its photograph. Two more tests came at the end: one for a fine flicker between pictures that different programs drew, and one that follows every movement and lists what appears or vanishes from one picture to the next. Together they found trees that stood there all at once, a bear that vanished in the open and a dead giant that was simply gone.

The build time counts everything from the first request to the finished film, about 35 hours, with the waits for answers and one rented machine that vanished with a nearly finished film on it.

## Sound

Astra 6.3 from OpenAI made all sounds and the music at Zach's wish, and advised on the flow of the scenes. It made three scores for string orchestra. Zach picked the third, a broad rising line with high violins over a plucked bass.

## Models

The tree of today with bark, crown and the dead top is in `models/`. It is made by the code in `src/`.

## Credits

The horses, the bear, the cattle, the wagon, the car and some clothes started from models by CreativeMachine, Pat Crandley, GSCreations, @fkpresenza, ta.holovan, marowgo, Elvaerwyn, Mindfront and punkduck (CC-BY, all changed for the film). People are based on MakeHuman (CC0), surfaces and skies on Poly Haven (CC0). Links and licences: [SOURCES.md](src/SOURCES.md).
