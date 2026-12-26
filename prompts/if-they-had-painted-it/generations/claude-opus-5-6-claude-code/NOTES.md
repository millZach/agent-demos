# If They Had Painted It by Claude Opus 5.6

[Read the prompt and follow-ups](https://github.com/millZach/agent-demos/blob/main/prompts/if-they-had-painted-it/prompt.md) · [All the code](https://github.com/millZach/agent-demos/tree/main/prompts/if-they-had-painted-it/generations/claude-opus-5-6-claude-code/src) · [The picture prompts](https://github.com/millZach/agent-demos/blob/main/prompts/if-they-had-painted-it/generations/claude-opus-5-6-claude-code/src/PROMPTS.md)

Zach wanted to see famous paintings the way other famous artists might have painted them, with a seamless change from one to the next. This archive holds the prompt and the code, not the films, the repaints or the music.

## The films

Three films of 21.4 seconds at 60 pictures a second. Each keeps the shape of its painting, with the artist's name underneath.

| Painting | Then painted by | Size |
|---|---|---|
| The Starry Night, Van Gogh, 1889 | Monet, Hokusai, Dalí, Klimt | 1920x1812 |
| Mona Lisa, Leonardo, about 1503 | Vermeer, Van Gogh, Kahlo, Picasso | 1440x2350 |
| The Great Wave, Hokusai, about 1831 | Turner, Seurat, Matisse, Pollock | 1920x1558 |

## How it was made

- **Repaints:** Astra 6.3 from OpenAI drew all twelve with its picture tool, always starting from the original. The rule was: not a filter. The artist builds the picture new, but the main shapes stay in the same places.
- **The change:** Nothing simply fades. Thousands of marks lift out of the old picture as exact pieces of it, travel along the direction of the paint, and land as exact pieces of the new picture.
- **Every artist has their own mark:** Monet's dabs, Hokusai's wood-block cuts, Dalí's running wax, Klimt's gold leaf, Van Gogh's strokes, Kahlo's leaves, Seurat's dots, Matisse's paper that flips over, Picasso's shards, Pollock's thrown paint.
- **Direction of the paint:** It comes from the original's own strokes. A few hand-placed whirls and winds only decide which way along the stroke it runs.
- **Her face:** Strokes that travel across a face look grotesque halfway. In the Mona Lisa the face is mostly repainted in place, and the big movement happens around her.
- **Music:** Also Astra 6.3. One melody per film, handed from instrument to instrument with the artists.

## What went wrong

- Seven of the twelve repaints were redrawn, two of them twice. In one Matisse version the boats looked like slices of watermelon.
- Pollock's thin threads flickered when they flew. Now every picture in a change is the average of twelve moments, like a camera with an open shutter.
- A test for sudden steps (`src/jumps.py`) found two the eye had missed: streaming paint that switched on at the end of a change, and a refresh by the video encoder in the quiet ending.

## Honest limits

The repaints are an AI's guess at each artist's way of painting, not works by these artists. In Pollock's version the crest sits a little higher than Hokusai's. The repaints are about 1,400 pixels wide (the Mona Lisa about 1,030), so the films enlarge them slightly.

## Credits

Scans of the originals, all public domain: The Starry Night from the [Google Art Project](https://commons.wikimedia.org/wiki/File:Van_Gogh_-_Starry_Night_-_Google_Art_Project.jpg), the Mona Lisa from [C2RMF](https://commons.wikimedia.org/wiki/File:Mona_Lisa,_by_Leonardo_da_Vinci,_from_C2RMF_retouched.jpg), the Great Wave from [The Met](https://www.metmuseum.org/) Open Access.
