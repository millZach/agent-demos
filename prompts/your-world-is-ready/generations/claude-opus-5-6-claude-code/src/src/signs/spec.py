"""Names and sizes of all signs (metres, exactly those of src/city/standin.py), what kind each one is and how wide its picture is. Plain Python."""
ROOT = "/root/worlds"
CACHE = ROOT + "/cache/signs"
PARTS = CACHE + "/parts"
FONTS = ROOT + "/src/common/fonts/"

# name: w, h, kind, picture width in points, gain (what white is in linear light)
S = {
    "earth": (18, 10.125, "led", 2560, 3.6),
    "news": (19.4, 1.5, "ribbon", 0, 3.4),
    "news2": (16, 1.4, "ribbon", 0, 2.6),
    "chips": (15.6, 8.2, "led", 2560, 3.6),
    "travel": (15, 9, "led", 2560, 3.6),
    "top": (12, 12, "led", 2048, 3.6),
    "coat": (14, 9, "led", 2560, 3.6),
    "flame": (10.5, 13.5, "led", 2048, 3.6),
    "musical": (2.4, 8, "bulbs", 1024, 2.6),
    "soda": (9, 4.6, "led", 2048, 3.6),
    "pizza": (1.3, 2.2, "lightbox", 1024, 2.0),
    "phone": (3.2, 8.5, "led", 1200, 3.6),
    "watch": (8, 6, "led", 2048, 3.6),
    "bank": (2.6, 7, "lightbox", 1024, 2.0),
    "airline": (12, 8, "led", 2560, 3.6),
    "ink": (6.5, 4.4, "lightbox", 2560, 1.7),
    "hotel": (2.2, 17, "bulbs", 1024, 3.4),
    "painted": (11, 10, "print", 2560, 1.0),
    "deli": (7, 1.1, "lightbox", 2048, 1.8),
    "marquee": (9, 1.7, "lightbox", 2560, 2.2),
    "marqueeside": (3, 1.7, "lightbox", 1400, 2.2),
    "play": (8.8, 1.8, "lightbox", 2560, 2.2),
    "playside": (3, 1.8, "lightbox", 1400, 2.2),
    "sneakers": (10, 5.6, "led", 2560, 3.6),
    "parking": (1.1, 2.6, "lightbox", 1024, 2.0),
    "ticker": (24, 1.6, "ribbon", 0, 3.0),
    "bar": (1.7, 5.2, "bulbs", 1024, 3.0),
    "loans": (8, 1.5, "ribbon", 0, 3.0),
    "shoes": (9, 1.5, "lightbox", 2560, 1.7),
    "optic": (1.9, 3.4, "lightbox", 1200, 2.2),
    "news3": (14, 1.2, "ribbon", 0, 3.0),
    "poster": (1.08, 1.8, "lightbox", 1200, 1.7),
    # second round (art_ads.py): shapes of the places where they hang. No stand-ins in the city: without a picture they show their mean colour
    "loop": (14, 9, "led", 2560, 3.6),
    "smallworld": (12, 12, "led", 2048, 3.6),
    "goldfish": (9, 4.6, "led", 2048, 3.6),
    "snail": (15, 9, "led", 2560, 3.6),
    "unravel": (4.2, 7.5, "led", 1200, 3.6),
    "dusk": (8, 5.4, "led", 2048, 3.6),
    "odd": (15.6, 8.2, "led", 2560, 3.6),
    "sequel": (6.75, 9, "led", 1536, 3.6),
    # second round, lettering only (art_more.py)
    "longstory": (3.2, 8.5, "led", 1200, 3.6),
    "maststay": (10, 5.6, "led", 2048, 3.6),
    "keys": (1.9, 3.4, "lightbox", 1200, 2.2),
    "goingout": (15, 9, "led", 2048, 3.6),
    "umbrellas": (10, 5.6, "led", 2048, 3.6),
    "naps": (15.6, 8.2, "led", 2048, 3.6),
    "lamps": (12, 12, "led", 1400, 3.6),
    "quiet": (8, 6, "led", 1400, 3.6),
    "pool": (2.6, 7, "lightbox", 1024, 2.2),
    "diner": (2.2, 17, "bulbs", 1024, 3.0),
    "jazz": (2.2, 17, "bulbs", 1024, 3.0),
    "halffull": (12, 8, "led", 2560, 3.6),
    "hats": (2.4, 8, "lightbox", 1024, 2.4),
    "open": (12, 6.6, "led", 2048, 3.6),
}


def size_px(name):
    w, h, k, W, _ = S[name]
    return W, int(round(W * h / w))
