"""Which house stands where, how high, in which style; which sign hangs where. Numbers only.

HOUSES: side, s0, s1 (metres behind the bend, negative = in front of it, there the street is straight), depth, height, style
SIGNS:  name -> place. Names after a dot ("sneakers.2") show the same picture again. Kinds of places:
   wall   flat on a facade:      (side, s of the middle, z of the middle)
   flank  on a wall facing us:   (side, s, metres from the street corner to the middle, z)
   blade  sticks out over the pavement and faces us: (side, s, metres out from the facade to the middle, z)
   wedge  starts at the wall and swings out over the pavement: (side, s of the end at the wall, z, angle to the cross line in degrees)
   face   on a wall straight across our view: (x, y, z of the middle)

What one sees at t = 0: only what stands out over the pavement, or hangs above a LOWER house in front. Signs flat on a facade are nearly edge-on.
"""
HOUSES = {
    # right, from near to far
    "R0": dict(side="R", s=(-21, 0), depth=24, h=17.0, style="modern"),
    "R1": dict(side="R", s=(0, 18), depth=22, h=12.4, style="theatre"),
    "R2": dict(side="R", s=(18, 34), depth=20, h=12.8, style="brick3"),
    "R3": dict(side="R", s=(34, 54), depth=26, h=52.0, style="stone"),
    "R4": dict(side="R", s=(54, 76), depth=24, h=24.0, style="brick5"),
    "R5": dict(side="R", s=(76, 100), depth=26, h=33.0, style="loft"),
    "R6": dict(side="R", s=(100, 126), depth=26, h=61.0, style="office"),
    # left
    "L0": dict(side="L", s=(-21, -10), depth=22, h=10.2, style="scaffold"),
    "L1": dict(side="L", s=(0, 16), depth=26, h=11.4, style="brick5"),
    "L2": dict(side="L", s=(16, 32), depth=24, h=33.0, style="theatre2"),
    "L3": dict(side="L", s=(32, 52), depth=26, h=60.0, style="hotel"),
    "L4": dict(side="L", s=(52, 70), depth=22, h=24.0, style="scaffold"),
    "L5": dict(side="L", s=(70, 102), depth=30, h=138.0, style="glass"),
    "L6": dict(side="L", s=(102, 126), depth=26, h=34.0, style="loft"),
}
C = dict(warm=(1.25, 1.05, .82), gold=(.42, .24, .09), blue=(.10, .22, .55), red=(.62, .09, .05), white=(.75, .75, .72), green=(.10, .36, .18),
         amber=(.55, .26, .04), dark=(.10, .10, .12), yellow=(.75, .52, .06), cream=(.55, .46, .32))
SIGNS = {
    # no advertisement twice in one view (order of the lead, 2026-12-29). New ones: signs/art_ads.py (eight with a photographed thing) and signs/art_more.py (lettering only)
    # name: (place, args, w, h, colour, really lights the square). w and h only say how much room there is; the picture keeps its own shape.
    # --- right
    "coat": ("wedge", ("R", -17.4, 10.6, 84), 14, 9, C["warm"], True),                 # the main light: comes into the picture from the right edge
    "musical": ("blade", ("R", 15.0, 1.7, 10.8), 2.4, 8.0, C["yellow"], True),
    "flame": ("flank", ("R", 34, 6.3, 26.0), 10.5, 13.5, C["gold"], True),
    "soda": ("wedge", ("R", 19.5, 9.0, 32), 5.4, 2.8, C["red"], True),
    "pizza": ("blade", ("R", 24, 1.0, 5.2), 1.3, 2.2, C["red"], False),
    "keys": ("blade", ("R", 33.0, 1.5, 8.2), 2.4, 4.3, (.17, .15, .52), True),
    "longstory": ("blade", ("R", 50, 2.1, 12.4), 3.8, 10.0, (.42, .13, .06), True),
    "maststay": ("wedge", ("R", 60, 8.0, 30), 6.2, 3.5, (1.0, 1.0, .9), True),
    "bank": ("blade", ("R", 78, 1.8, 16), 3.0, 8, C["green"], True),
    "quiet": ("flank", ("R", 76, 6.0, 28.5), 8, 6, (.05, .05, .06), False),
    "halffull": ("flank", ("R", 100, 7.0, 42), 13, 8.7, (.6, .4, .3), True),
    "shoes": ("wall", ("R", 26, 10.9), 9, 1.5, C["cream"], False),
    "news3": ("wall", ("R", 44, 7.0), 14, 1.2, C["amber"], False),
    # --- left
    "travel": ("flank", ("L", 16, 6.6, 18.6), 11.6, 7.0, (.45, .55, .62), True),
    "ink": ("flank", ("L", 16, 5.6, 26.6), 9.4, 6.4, C["cream"], True),
    "deli": ("wall", ("L", 5, 4.3), 7, 1.1, C["green"], False),
    "sneakers": ("wedge", ("L", 5.0, 8.3, 30), 6.2, 3.5, C["white"], True),
    "parking": ("blade", ("L", 14.2, 1.1, 5.9), 1.3, 3.1, C["blue"], False),
    "bar": ("blade", ("L", 30.5, 1.4, 10.8), 2.1, 6.4, C["red"], True),
    "hotel": ("blade", ("L", 36, 1.7, 19.5), 2.4, 18.5, C["red"], True),
    "loans": ("wall", ("L", 42, 7.4), 8, 1.5, C["amber"], False),
    "phone.2": ("blade", ("L", 51.4, 2.1, 11.6), 3.4, 9.0, C["blue"], True),
    "odd": ("wedge", ("L", 71, 10.5, 30), 8.0, 4.2, (.80, .30, .20), True),
    "ticker": ("wall", ("L", 86, 12), 24, 1.6, C["amber"], False),
    # --- big screens flat on the fronts: narrow bands of light for the camera, wide ones for the street and for the wet ground
    "snail": ("led", ("R", 44, 20.0), 15, 9.0, (.47, .58, .12), True),
    "goingout.2": ("led", ("R", 88, 15.0), 18, 9.4, (.65, .39, .02), True),
    "lamps": ("led", ("R", 65, 16.0), 11, 11.0, (.36, .18, .03), True),
    "airline.3": ("led", ("L", 24, 17.5), 12, 8.0, C["blue"], True),
    "open": ("led", ("L", 43, 17.0), 13, 6.6, C["red"], True),
    "coat.3": ("led", ("L", 86, 24.0), 24, 15.4, C["warm"], True),
    "unravel": ("blade", ("L", 80, 3.6, 27.0), 7.0, 9.0, (.40, .62, .50), True),
    "optic.2": ("blade", ("L", 104, 2.4, 16.0), 4.2, 7.5, C["white"], True),
    "pool": ("blade", ("L", 130, 2.2, 15.0), 3.4, 9.2, (.06, .51, .51), False),
    "sequel": ("wedge", ("L", 150, 16.0, 25), 8.0, 8.0, (.10, .12, .09), False),
    "dusk": ("wedge", ("R", 108, 13.0, 25), 8.0, 5.4, (.16, .08, .15), False),
    "jazz": ("blade", ("R", 128, 1.9, 20.0), 2.6, 20.0, (.16, .10, .07), False),
    "naps": ("wedge", ("R", 150, 14.0, 22), 11.0, 5.8, (.28, .44, .23), False),
    "hats": ("blade", ("R", 176, 2.2, 16.0), 3.4, 11.3, (.55, .18, .25), False),
    "open.2": ("wedge", ("R", 206, 14.0, 20), 11.0, 6.2, C["red"], False),
    "goingout": ("wedge", ("L", 186, 15.0, 20), 11.0, 6.6, (.65, .39, .02), False),
    "diner": ("blade", ("L", 214, 2.2, 20.0), 2.8, 21.6, (.06, .19, .11), False),
    "umbrellas": ("wedge", ("L", 240, 13.0, 18), 11.0, 6.2, (.23, .22, .22), False),
    "quiet.2": ("wedge", ("R", 250, 18.0, 18), 13.0, 8.7, (.05, .05, .06), False),
    # --- on the fronts left and right of the tower, straight across our view
    "top": ("face", (-20.3, 35.4, 17.0), 5.6, 5.6, C["red"], True),
    "smallworld": ("face", (-20.3, 35.4, 11.9), 5.6, 3.4, (.42, .32, .62), True),
    "watch.2": ("face", (19.3, 35.4, 21.8), 4.3, 3.2, C["dark"], True),
    "loop": ("face", (19.3, 35.4, 17.3), 4.3, 2.8, (.75, .32, .40), True),
    "goldfish": ("face", (19.3, 35.4, 13.6), 4.3, 2.2, (.05, .38, .40), True),
}
