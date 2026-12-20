"""The three looks as data: paint, prints, wear and light. park_paint.py and light_bake.py read this.

Colours are sRGB hex. Light is in the units three.js uses: the key is a spot light in candela,
everything that glows has a radiance (1.0 is white paper in full light at exposure 1).
"""

LOOKS = {
    # ------------------------------------------------------------ freshly painted, big window
    "A": {
        "label": "colourful",
        "prints": {"ink": "#1d2226", "paper": "#f4ead6", "a": "#e2513a", "b": "#efb02e", "c": "#12706c", "d": "#8fc3cf"},
        "paint": {"teal": "#0f6a68", "coral": "#e0523b", "cream": "#f3e6cb", "mustard": "#eda921", "sky": "#86bccb", "ink": "#1f2528"},
        "wood": "#e4c79b",
        "side": "raw",  # what the sides of the ramps look like: raw, stained, sprayed
        "steel": "#b9bcc0",
        "concrete": "#cfcac0",
        "rail_a": "#e0523b", "rail_b": "#f3e6cb",
        "gloss": 0.40,
        "wear": 0.55, "marks": 0.45, "dust": 0.25, "stickers": 1.0,
        "tops": {  # what the desk, the sill and the table are made of; tile in metres, dust: what collects on it
            "desk": {"kind": "plank", "light": "#ead8bd", "dark": "#c9ab82", "pore": "#a98860", "staves": 6, "contrast": 0.8, "px": 1024, "tile": 0.45, "dust": "#d8d2c8"},
            "sill": {"kind": "terrazzo", "base": "#d9d0c0", "chips": ["#c2b8a6", "#ece6da", "#12706c", "#e0523b", "#eda921", "#394246"], "px": 1024, "tile": 0.30, "dust": "#d8d2c8"},
            "table": {"kind": "strips", "tones": ["#efcf98", "#d9a967"], "rows": 16, "gloss": 0.20, "px": 1024, "tile": 0.32, "dust": "#d9cfba"},
        },
        "mat": {"colour": "#0d4b49", "line": "#5fb3a6", "dust": "#c9d2cc"},
        "tape": "#efb02e",
        "wall": "#e9e2d3",
        "swatches": {
            "enamel_mug": ("#f3e6cb", 0.22, 0), "coffee_mug": ("#e0523b", 0.25, 0), "pot_glaze": ("#f2efe6", 0.35, 0), "lamp_enamel": ("#eda921", 0.28, 0),
            "phones_shell": ("#f0ece2", 0.35, 0), "phones_badge": ("#e0523b", 0.3, 0), "tin_side": ("#12706c", 0.35, 0),
            "pot_b": ("#e0523b", 0.5, 0), "pot_c": ("#86bccb", 0.45, 0), "radio_shell": ("#eda921", 0.3, 0), "window_paint": ("#f4f0e6", 0.42, 0), "window_board": ("#f1ece0", 0.38, 0),
            "lath": ("#e8cfa4", 0.5, 0), "desk_leg": ("#f2ede2", 0.45, 0), "cabinet": ("#e9dcc2", 0.5, 0),
        },
    },
    # ------------------------------------------------------------ one warm lamp, moon and monitor from the other side
    "B": {
        "label": "night macro",
        "prints": {"ink": "#14161a", "paper": "#e9dcc2", "a": "#c8452c", "b": "#e0a13a", "c": "#1f5f63", "d": "#4d6f9a"},
        "paint": {"teal": "#1c4c4e", "coral": "#8e3022", "cream": "#dccba8", "mustard": "#b87a22", "sky": "#35587a", "ink": "#1f324c"},
        "wood": "#d2ab74",
        "side": "stained",
        "steel": "#c2c4c8",
        "concrete": "#8f8c86",
        "rail_a": "#8f2c1c", "rail_b": "#c9a24a",
        "gloss": 0.27,
        "wear": 0.85, "marks": 0.5, "dust": 0.35, "stickers": 0.7,
        "tops": {
            "desk": {"kind": "plank", "light": "#46464d", "dark": "#17181c", "pore": "#07080a", "staves": 5, "contrast": 0.7, "px": 1024, "tile": 0.45, "dust": "#8f8a80"},
            "sill": {"kind": "slate", "tone": "#4d5861", "px": 1024, "tile": 0.42, "dust": "#9aa0a6"},
            "table": {"kind": "strips", "tones": ["#8f5733", "#4a2819"], "rows": 10, "gloss": 0.22, "px": 1024, "tile": 0.32, "dust": "#a08a70"},
        },
        "mat": None,
        "tape": "#c9b88c",
        "wall": "#5d6670",
        "swatches": {
            "enamel_mug": ("#274a5c", 0.16, 0), "coffee_mug": ("#d8cdb6", 0.2, 0), "pot_glaze": ("#8f3a26", 0.25, 0), "lamp_enamel": ("#1b3a33", 0.22, 0),
            "phones_shell": ("#1c1d20", 0.3, 0), "phones_badge": ("#b98a3c", 0.25, 1), "tin_side": ("#7c2a20", 0.3, 0),
            "pot_b": ("#274a5c", 0.3, 0), "pot_c": ("#b98a3c", 0.35, 0), "radio_shell": ("#7c2a20", 0.28, 0), "window_paint": ("#2c3a40", 0.35, 0), "window_board": ("#323f45", 0.33, 0),
            "lath": ("#7a4a2a", 0.4, 0), "desk_leg": ("#1c1e22", 0.4, 0), "cabinet": ("#3a2018", 0.4, 0),
        },
    },
    # ------------------------------------------------------------ the same room at dusk, lights off, flash on the camera
    "C": {
        "label": "skate video",
        "prints": {"ink": "#131415", "paper": "#ece8de", "a": "#cf3a2b", "b": "#d8c53a", "c": "#2f6f8f", "d": "#7d8a93"},
        "paint": {"teal": "#35515c", "coral": "#a9382c", "cream": "#d5d0c2", "mustard": "#c2a53a", "sky": "#6d8791", "ink": "#1b1c1e"},
        "wood": "#c9a878",
        "side": "sprayed",
        "steel": "#a9abad",
        "concrete": "#a3a19b",
        "rail_a": "#26282b", "rail_b": "#b9b4a6",
        "gloss": 0.46,
        "wear": 1.5, "marks": 1.5, "dust": 0.8, "stickers": 2.2,
        "tops": {
            "desk": {"kind": "board", "tone": "#8d8f8e", "px": 1024, "tile": 0.45, "dust": "#c9c4ba"},
            "sill": {"kind": "concrete", "tone": "#aeaba4", "px": 1024, "tile": 0.42, "dust": "#c9c4ba"},
            "table": {"kind": "osb", "tone": "#cfa76c", "coat": None, "px": 1024, "tile": 0.40, "dust": "#b8ad98"},
        },
        "mat": None,
        "tape": "#2a2b2d",
        "wall": "#8d949a",
        "swatches": {
            "enamel_mug": ("#e8e4d8", 0.25, 0), "coffee_mug": ("#26282b", 0.25, 0), "pot_glaze": ("#b9b4a6", 0.4, 0), "lamp_enamel": ("#26282b", 0.3, 0),
            "phones_shell": ("#1c1d20", 0.35, 0), "phones_badge": ("#a9abad", 0.3, 1), "tin_side": ("#2f4f6a", 0.35, 0),
            "pot_b": ("#8d8f8c", 0.7, 0), "pot_c": ("#a3331f", 0.5, 0), "radio_shell": ("#26282b", 0.4, 0), "window_paint": ("#cfccc2", 0.55, 0), "window_board": ("#c4c1b7", 0.55, 0),
            "lath": ("#b99a6a", 0.6, 0), "desk_leg": ("#55585b", 0.5, 0), "cabinet": ("#7d7468", 0.6, 0),
        },
    },
}

# the same in every look unless the look says otherwise: (colour, roughness, metal)
SWATCHES = {
    "black_plastic": ("#17181a", 0.42, 0), "lamp_steel": ("#9a9ca0", 0.3, 1), "lamp_inside": ("#f2efe6", 0.5, 0), "lamp_bulb": ("#fff2dc", 0.4, 0),
    "cam_grey": ("#7d8086", 0.42, 0), "cam_black": ("#18191b", 0.5, 0), "cam_glass": ("#0a0d14", 0.05, 0), "phones_pad": ("#1d1c1c", 0.75, 0), "phones_band": ("#202022", 0.6, 0),
    "pen_a": ("#d8452f", 0.35, 0), "pen_b": ("#2a5f9a", 0.35, 0), "pen_c": ("#1c1d20", 0.4, 0), "pen_d": ("#efb02e", 0.35, 0), "wood_light": ("#d8b27c", 0.6, 0),
    "pages": ("#ddd8ca", 0.85, 0), "paper": ("#f2efe6", 0.8, 0), "note_side": ("#e2c24a", 0.85, 0), "card_brown": ("#a5835a", 0.85, 0),
    "spine_0": ("#1f5f63", 0.45, 0), "spine_1": ("#e9dcc2", 0.45, 0), "spine_2": ("#c8452c", 0.45, 0), "spine_3": ("#26282b", 0.45, 0), "spine_4": ("#e0a13a", 0.45, 0),
    "tool_handle": ("#e2762a", 0.22, 0), "raw_metal": ("#b4b6ba", 0.32, 1), "tin_inside": ("#c4c6c9", 0.34, 1),
    "wheel_a": ("#f1ece0", 0.4, 0), "wheel_b": ("#e0523b", 0.4, 0), "wheel_c": ("#efb02e", 0.4, 0), "wheel_d": ("#3f9aa0", 0.4, 0),
    "tape_a": ("#e0523b", 0.5, 0), "tape_b": ("#efe3c4", 0.6, 0), "tape_c": ("#1c1d20", 0.45, 0), "toy_body": ("#f3f0e8", 0.3, 0), "toy_dark": ("#101113", 0.2, 0),
    "soil": ("#2c211a", 0.95, 0), "ply_edge": ("#d9b98a", 0.6, 0), "grip_black": ("#141415", 0.95, 0), "pen_white": ("#efece4", 0.35, 0),
    "paint_a": ("#e0523b", 0.35, 0), "paint_b": ("#12706c", 0.35, 0), "paint_c": ("#efb02e", 0.35, 0), "wax": ("#e8a7a0", 0.35, 0), "coffee": ("#2a150b", 0.08, 0),
    "tape_tab": ("#e9e0c8", 0.6, 0), "gold": ("#d9a93a", 0.24, 1), "brass": ("#c79a4a", 0.3, 1), "stem": ("#5f7a45", 0.6, 0), "copper": ("#b87a4a", 0.35, 1), "fairy": ("#fff1d8", 0.3, 0), "wall": ("#e9e2d3", 0.85, 0),
}
