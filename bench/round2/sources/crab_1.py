from PIL import Image, ImageDraw

WIDTH, HEIGHT = 44, 32
INK = "#1b1630"

# ---------------------------------------------------------------- colours
# One letter per colour; sprites and shapes below refer to these letters.
PALETTE = {
    "k": INK,
    # steel
    "d": "#e2edf7",  # light
    "e": "#93a7c6",  # mid
    "c": "#56658a",  # dark
    # claw blue
    "f": "#4f74c4",
    "g": "#2b3f7a",
    # eye red
    "i": "#f2776b",  # glow
    "h": "#c73b50",
    "j": "#7d2140",  # shade
    # antenna gold
    "a": "#f0b541",
    "b": "#a8622a",
    # feet brown
    "l": "#7a4a32",
    "m": "#4a2c2a",
}

# ---------------------------------------------------------------- sprites
# "." is transparent. The outer outline is added automatically.
EYE = [
    "hhiihh",
    "hihhih",
    "hhhhhh",
    "jhhhhj",
]
PUPIL = [
    "kk",
    "kk",
]
CLAW = [
    "ff..ff",
    "ff..fg",
    "ffffgg",
    ".ffgg.",
    ".eeee.",  # wrist
]
LEG = [
    "ee",
    "ee",
    "ec",
    "ll",  # foot
    "mm",
]
BALL = [
    "aa",
    "ab",
]

# ---------------------------------------------------------------- character
# Default settings; each entry in FRAMES can override any of them.
# Every offset is (x, y) from the part's normal place.
DEFAULTS = {
    "palette": {},              # replaced colours, e.g. {"f": "#40a060"}
    "body": (13, 17, 18, 8),    # x, y, width, height; other parts follow it
    "eye": EYE,
    "eye_pos": (6, 2),          # from the body's top left corner
    "pupil": PUPIL,
    "pupil_pos": (2, 1),        # from the eye's top left corner
    "leg": LEG,
    "leg_xs": (1, 4, 12, 15),   # legs 1 to 4, from the body's left edge
    "leg_offsets": ((0, 0), (0, 0), (0, 0), (0, 0)),
    "ball": BALL,
    "rod_height": 3,
    "antenna_x": 8,             # from the body's left edge
    "claw_left": CLAW,
    "claw_right": CLAW,
    "claw_y": 1,                # from the body's top edge
    "claw_overlap": 1,          # columns of each claw that cover the body
    "claw_left_offset": (0, 0),
    "claw_right_offset": (0, 0),
}

# One dict of overrides per frame or variant; {} is the plain crab.
FRAMES = [
    {},
]


# ---------------------------------------------------------------- helpers
def draw_sprite(img, rows, x, y, colors):
    d = ImageDraw.Draw(img)
    for dy, row in enumerate(rows):
        for dx, key in enumerate(row):
            if key != ".":
                d.point((x + dx, y + dy), fill=colors[key])


def draw_plate(img, x, y, w, h, colors):
    """Steel rectangle: light top and left, dark bottom and right."""
    d = ImageDraw.Draw(img)
    right, bottom = x + w - 1, y + h - 1
    d.rectangle((x, y, right, bottom), fill=colors["e"])
    d.line((x, y, right - 1, y), fill=colors["d"])
    d.line((x, y, x, bottom - 1), fill=colors["d"])
    d.line((x + 1, bottom, right, bottom), fill=colors["c"])
    d.line((right, y + 1, right, bottom), fill=colors["c"])


def add_outline(img, color):
    """Ink every transparent pixel directly beside a drawn one."""
    alpha = img.getchannel("A")
    out = img.copy()
    d = ImageDraw.Draw(out)
    w, h = img.size
    for y in range(h):
        for x in range(w):
            if alpha.getpixel((x, y)):
                continue
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= nx < w and 0 <= ny < h and alpha.getpixel((nx, ny)):
                    d.point((x, y), fill=color)
                    break
    return out


# ---------------------------------------------------------------- parts
def draw_antenna(img, s, colors):
    bx, by, _, _ = s["body"]
    x = bx + s["antenna_x"]
    rod_top = by - s["rod_height"]
    draw_sprite(img, ["cc"] * s["rod_height"], x, rod_top, colors)
    draw_sprite(img, s["ball"], x, rod_top - len(s["ball"]), colors)


def draw_legs(img, s, colors):
    bx, by, _, bh = s["body"]
    for leg_x, (ox, oy) in zip(s["leg_xs"], s["leg_offsets"]):
        draw_sprite(img, s["leg"], bx + leg_x + ox, by + bh + oy, colors)


def draw_body(img, s, colors):
    draw_plate(img, *s["body"], colors)


def draw_eye(img, s, colors):
    x = s["body"][0] + s["eye_pos"][0]
    y = s["body"][1] + s["eye_pos"][1]
    draw_sprite(img, s["eye"], x, y, colors)
    px, py = s["pupil_pos"]
    draw_sprite(img, s["pupil"], x + px, y + py, colors)


def draw_claws(img, s, colors):
    bx, by, bw, _ = s["body"]
    y = by + s["claw_y"]
    overlap = s["claw_overlap"]

    left = s["claw_left"]
    ox, oy = s["claw_left_offset"]
    draw_sprite(img, left, bx + overlap - len(left[0]) + ox, y + oy, colors)

    ox, oy = s["claw_right_offset"]
    draw_sprite(img, s["claw_right"], bx + bw - overlap + ox, y + oy, colors)


# Back to front.
PARTS = [draw_antenna, draw_legs, draw_body, draw_eye, draw_claws]


def draw_crab(**overrides):
    s = {**DEFAULTS, **overrides}
    colors = {**PALETTE, **s["palette"]}
    img = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    for draw_part in PARTS:
        draw_part(img, s, colors)
    return add_outline(img, colors["k"])


frames = [draw_crab(**overrides) for overrides in FRAMES]
