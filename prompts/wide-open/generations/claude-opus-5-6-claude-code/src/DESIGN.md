# Wide Open: the plan

*Written for the 79 second version of the film. The final is 107.4 seconds long. The times below still hold inside the parts, and `src/film.py` maps them to the final film.*

`prompt.md` is Zach's brief and outranks everything here, except the size: the film is **2560x1440 at 60 frames a second**, **79.33 s, 4,760 frames** since 22 December, 18:05 (it was 70 s; it grew with the slower music and the calmer camera). This page fixes places, times and looks so that parts built separately fit together. Numbers live in `src/clock.py` and `src/eyes.py`.

## In five lines
- We look out through one person's eyes. It must pass for real video, first in a real room, then in places that cannot exist.
- The mood is wonder and joy, never dark, scary or sad. When in doubt: more light, more life, more colour.
- One unbroken take. We never blink. Nothing strobes, flickers, pops or stalls. Something new happens every second or two.
- Every impossible thing is made of real stuff (wood, petals, feathers, scales, smoke, water, glass, stone) with real light on it. Things change by changing shape. No dissolves.
- Colour goes all out, as bright as nature gets: morpho wings, hummingbird throats, reef fish, opals, sunlit stained glass. No flat neon glow.

## The room (metres; +y ahead of us, +x right, +z up, floor top z = 0)
- **We** sit cross-legged at the origin on a mat, eyes at about z = .82, straight under the middle of the roof.
- **The circle:** ten seats on a circle round (0, 1.85), radius 1.85. Seat k is at angle -90 + 36k degrees. Seat 0 is us, **seat 1 the stranger** (1.087, .353), **seat 5 the healer** (0, 3.70), seat 9 our left neighbour (-1.087, .353). The others are 2, 3, 4, 6, 7, 8. Everybody faces the middle of the circle.
- **The maloca:** round. Roof: 28 main rafters from a ring round the smoke hole (radius .75, z = 8.4) down to the eave (radius 8.2, z = 2.2), thin purlins in rings, woven palm thatch above. Eight inner posts at radius 4.4 (angles 22.5 + 45k degrees, so two of them, at (-1.68, 4.07) and (1.68, 4.07), frame the healer), carrying a ring beam; 14 outer posts at radius 6.8. No walls. Raised plank floor out to radius 7.4, boards running along y. Ground 1.2 m lower.
- **Vine and orchids:** the thick brew vine climbs the front right post (1.68, 4.07). Orchids on both front posts.
- **River:** the maloca stands on a point in a bend, so there is water on the front and both sides, from y = 13 to about 95 m away, then a wall of jungle. Behind us, jungle close by.
- **Sun, evening:** azimuth 14 degrees left of ahead, height 7 degrees at 0 s, shining under the eave past the healer straight at us, long shafts through smoke and dust. It sinks while the trip builds: touches the trees at about 13 s, rose and violet dusk by 21 s, first stars at 27 s. **Sun, morning:** azimuth 55 degrees right, just rising at 63 s, 6 degrees high at 70 s.

## People
- **Us:** about 30, warm light-brown skin, loose dark curls to the jaw, kind dark eyes, no make-up, neither clearly man nor woman. Cream linen shirt, sleeves rolled to mid-forearm. **A thin red cotton thread, three turns, on the right wrist.** The thread is how people recognise our hands when we see ourselves from inside the cup.
- **The stranger (seat 1):** a man in his forties, short greying beard, laugh lines, sun-worn skin, faded blue T-shirt, striped wool blanket round the shoulders.
- **The healer (seat 5):** a woman of about 75, brown deeply lined face, laughing eyes, long grey-black hair with a fringe, white blouse, wrapped skirt with a pattern of our own invention, strings of seeds. Shakes a bundle of dry palm leaves in her right hand.
- **The others:** mixed ages and faces, light clothes, blankets.
- **The morpho:** real size, 14 cm across. Blazing structural blue above with black edges and small white dots, brown below with a row of ringed eyes.

## Shapes that come back
- **Eye:** rafters round a dark middle. In the cup, in the roof, in the orchid's heart, in the great eye.
- **Petal, scale, ripple:** our own pattern language, taken from butterfly scales, petals and rings in water. Do not copy real Amazonian designs.
- **Blue** starts everything. Then come rose, gold, leaf green, violet and opal, each from a real material.

## The film
Picture grid: a beat is .438 s, a bar 1.752 s (`clock.BEAT`, `clock.BAR`). Music, dancers, hearts and glow: 102.75 beats a minute, a beat is .584 s, a bar 2.336 s (`clock.MUSIC`, `clock.MUSIC_BAR`). Four bars of the picture are three bars of the music.
Every part keeps its own clock. **`src/film.py` is the map** from a part's own frames to the film's.

| Film time | Own time | Part | What we see | Folder |
|---|---|---|---|---|
| 0 to 7.0 | same | The eye in the cup | The brew mirrors the roof with our own head as its pupil. We drink (one calm movement, 1.1 to 3.1). The room. The stranger's nervous smile (4.3). The healer starts to sing (5.0). The morpho crosses the light and lands on the rim (6.55), folds its wings | room |
| 7.0 to 14.0 | same | The blue | Wings open on 7.0. Blue runs over our fingers, down to the floor and along the boards to the healer. Her song draws lace in the smoke. Dust turns to jewels. The room breathes | room |
| 14.0 to 21.0 | same | The bloom | Posts become trees, orchids open in time, mats fold into flowers, hearts glow, light runs in our veins (hands rise 17.7 to 18.8), the wheel of rafters starts to turn | room |
| 21.0 to 29.8 | same | The third eye | Looking straight up. The morpho comes down and lands between our eyes (24.0). The black bars glow gold, curve and part (27.9 to 29.1): they were the lids of the third eye. The roof opens evenly, we rise through it and through a ring of leaves | room |
| 29.6 to 37.4 | same | Space | Above the jungle. The river bends up into the Milky Way, we trail our fingers through stars that open like flowers, the butterfly as big as a ship | space |
| 37.4 to 44.4 | 35.0 to 42.0 | Time | The star's heart opens like a pupil. The butterfly becomes a ribbon of itself. Seed, sapling and giant tree in one shape. Us from baby to laughing old age. Every life joins one flowering vine | time |
| 44.4 to 56.1 | 42.0 to 53.7 | Dimensions | The vine's orchid opens, every petal a world. We fly through eight of them; in each somebody is overjoyed to see us | worlds (1 to 4), worlds2 (4 to 8) |
| 56.1 to 65.6 | 49.0 to 58.6 | Who was looking | The gold opens as the great eye. Through its pupil to a rippling gold window: our own face, looking down into the cup. It grins and drinks us. A rush of honey gold, a heart as big as a sun | eye |
| 65.6 to 71.5 | 58.6 to 64.5 | The dance | Out through our own eyes into the room with stars, petals and thousands of morphos. Everyone on their feet, laughing. Bright cords join us all | room |
| 71.5 to 79.3 | 64.5 to 72.3 | Sunrise | Everything settles into what it came from. The stranger takes our hand. The morpho flies off. The eye in the cup again, now filling the whole picture | room |

**Black bars:** until about 27.9 s only the middle 2560x1071 of the picture is seen (2.39:1), from 29.1 s all of it. Bars and eyelids are added afterwards; do not build them.

**Joins** between folders: no dissolve, no flash. One thing fills the whole view, and the next part begins with the same thing in the same place at the same speed: sky (29.6), the heart of a star-flower (37.4), an orchid petal (44.4), the gold (56.1 and 65.6). Nothing grows from small to the whole picture in less than about .6 s.

## Eyes, not a camera
Use `eyes.eye(t)` in the room. Outside it, make your own smooth path and add `eyes.life(t)` (breath and drift). Calm glances with a soft start and stop (at most about 45 degrees a second, 60 in the room), focus that moves between near and far. Field of view 60 to 76 degrees. No lens flares, no text.
