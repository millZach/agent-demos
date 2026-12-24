"""Moments that picture and sound share. Film seconds. Everybody reads them from here (from events import WHEN), nobody copies them. A beat of the music is 0.6 s.
The foam shot runs across the loop: 57.6 = 0.0, so inside the places foam and nest add 57.6 to times below 6."""
WHEN = {
    # ---- the universe turns to soap
    "first_shine": 52.2,           # the reflection (bright disc with a thin line) starts to slide over the walls; where it has passed the skin is wet
    "wet": 54.6,                   # from here on it is soap, everywhere in the picture
    "pop_1": 54.9,                 # a small bubble at the edge of the picture bursts
    "pop_2": 56.4,                 # a large wall near the middle snaps, two bubbles become one, the neighbours jolt
    "pop_3": 57.3,                 # a small one
    # ---- the first frame is 0.0: calm, wet, swelling
    "pop_4": 0.6,                  # a pea-sized bubble in the front, right of the middle
    "tunnel": 1.2,                 # a narrow tunnel of film between two bubbles pinches off and flings out a droplet
    "pop_5": 1.8,
    "nest_join": 3.0,              # in the larger foam two large bubbles become one, slow and soft
    "nest_pop": 3.6,
    # ---- proton
    "skin_over_lens": 4.5,         # its skin stretches over the lens and lets us go: thick, wet
    "strand_snaps": 6.3,
    "pair_leaves": 6.9,            # slips out through the skin as a droplet
    "pair_swallowed": 7.5,         # the neighbour swallows it and wobbles
    # ---- field
    "gust_1": 13.8, "gust_2": 14.7, "gust_3": 15.6,
    # ---- cabin
    "wobble": 19.35,               # the planet trembles for the first time, slightly
    "wobble_big": 19.8,            # unmistakably
    "bubble_free": 22.5,           # it leaves the wire with a tiny pop, shivers until about 24
    "grin": 23.4,                  # a short laugh
    "pane": 25.2,                  # the lens passes the glass: from here on no sound but music
    # ---- the breath: somebody is blowing. Runs across the loop
    "breath": (55.0, 59.6),
}
