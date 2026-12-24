# Sounds of Crash Test

No voices, and no paid service.

## Effects: Astra 6.3

All sound effects were generated with OpenAI's Astra 6.3 (its Sound plugin in Codex) on 2026-12-23: 28 sounds of 3 to 17 seconds, 9 better versions of the weak ones, and a rubber neck for the new ending. That is 38 sounds, eight of them in two takes, so 46 files. The orders with the description of every sound are in [astra/ORDER.md](sound/astra/ORDER.md), [ORDER2.md](sound/astra/ORDER2.md), [ORDER3.md](sound/astra/ORDER3.md) and [ORDER4.md](sound/astra/ORDER4.md). The order for the second version of the springs (b19) was not kept. `effects.py` cuts, slows down, layers and places them. The moments of the hits come from the collision simulation (`hits.py`). Astra then listened to the effects twice and named the moments that sounded fake; those were changed. After a third listen with the music it suggested two small volume changes, which were made too.

The letter in front of a name is the round: a = first order, b and d = later orders, c and e = first takes of b and d that were good enough to keep, f and g = the two takes of the rubber neck.

| Part of the film | Sounds |
|---|---|
| Car on its cable, impact | race, impact_deep, impact_metal, headlights |
| Steel | metal_bend, metal_blows, headlights, tyre_burst, breath |
| Glass | glass_cracks, glass_shatter, glass_block |
| Wood | wood_creak, wood_cracks, wood_tear, wood_pile, wood_pegs |
| Ice | frost, ice_boom, ice_cracks, ice_slabs |
| Butter, rubber | butter, rubber_creak, ice_slabs (only its low rumble, as the weight on the rubber), rubber_release |
| Bounce back, landing | rubber_release, car_landing, skid, springs, breath, and the sounds of all materials backwards |
| Head and cable | neck_rubber (creak from g, click from f), cable, race |
| Air of the hall | hall |

## Music: recorded notes of real instruments

- Solo cello: Karoryfer x bigcat cello, CC0, github.com/sfzinstruments/karoryfer-bigcat.cello (bowed notes in four loudnesses, plucked notes)
- Strings (violins, violas, cellos, one double bass): VSCO 2 Community Edition, Versilian Studios, CC0, github.com/sgossner/VSCO-2-CE
- Grand piano: Steinway B of the Versilian Community Sample Library, CC0, github.com/sgossner/VCSL. It plays only in one of the two scores that were not picked, so it is not in the film.

## Echo

- Concert hall for the music: measured echo, freesound.org/s/423803 by johnnyguitar01, CC0
- Crash hall for the effects: measured echo, freesound.org/s/537651 by Tim_Verberne, CC0
