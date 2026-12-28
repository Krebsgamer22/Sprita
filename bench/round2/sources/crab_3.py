from PIL import Image, ImageDraw

SIZE = (44, 32)

PALETTE = {
    "k": "#1b1630",  # ink
    "a": "#f0b541",  # gold
    "b": "#a8622a",  # gold shadow
    "d": "#e2edf7",  # steel light
    "e": "#93a7c6",  # steel
    "c": "#56658a",  # steel shadow
    "f": "#4f74c4",  # blue
    "g": "#2b3f7a",  # blue shadow
    "i": "#f2776b",  # red light
    "h": "#c73b50",  # red
    "j": "#7d2140",  # red shadow
    "l": "#7a4a32",  # brown
    "m": "#4a2c2a",  # brown shadow
}

# Sprites: one letter per pixel, "." is transparent. The outline is added later.
EYE_PANEL = [
    "hhiihh",
    "hiiiih",
    "hhhhhh",
    "jhhhhj",
]
PUPIL = [
    "kk",
    "kk",
]
BALL = [
    "aa",
    "ab",
]
PINCER = [
    "ff..ff",
    "ff..fg",
    "ffffgg",
    ".ffgg.",
]
WRIST = [
    "eeee",
]
FOOT = [
    "ll",
    "mm",
]

# Default character. Pass any of these to draw_crab() to change them for one
# frame or variant. All (dx, dy) values are shifts from the normal place.
DEFAULTS = {
    "body": (13, 17, 18, 8),        # x, y, width, height; other parts follow it
    "eye": (0, 0),
    "pupil": (0, 0),                # shift within the eye panel
    "rod_height": 3,
    "antenna": (0, 0),
    "claw_left": (0, 0),
    "claw_right": (0, 0),
    "leg_x": (1, 4, 12, 15),        # leg 1 to 4, from the left edge of the body
    "leg_length": (3, 3, 3, 3),     # steel part of leg 1 to 4, without the foot
    "sprites": {},                  # replacements, e.g. {"pincer": NEW_PINCER}
    "colors": {},                   # palette replacements, e.g. {"f": "#4fa06a"}
}
SPRITES = {
    "eye": EYE_PANEL,
    "pupil": PUPIL,
    "ball": BALL,
    "pincer": PINCER,
    "wrist": WRIST,
    "foot": FOOT,
}


def stamp(img, rows, x, y, pal):
    """Draw a sprite with its top left pixel at (x, y)."""
    d = ImageDraw.Draw(img)
    for dy, row in enumerate(rows):
        for dx, key in enumerate(row):
            if key != ".":
                d.point((x + dx, y + dy), fill=pal[key])


def draw_body(img, x, y, w, h, pal):
    """Steel box: light on the top and left edges, shadow on the bottom and right."""
    d = ImageDraw.Draw(img)
    r, b = x + w - 1, y + h - 1
    d.rectangle((x, y, r, b), fill=pal["e"])
    d.line((x, y, r - 1, y), fill=pal["d"])
    d.line((x, y, x, b - 1), fill=pal["d"])
    d.line((x + 1, b, r, b), fill=pal["c"])
    d.line((r, y + 1, r, b), fill=pal["c"])


def draw_leg(img, x, y, length, foot, pal):
    """Steel shin of the given length with a foot below it."""
    shin = ["ee"] * (length - 1) + ["ec"]
    stamp(img, shin, x, y, pal)
    stamp(img, foot, x, y + length, pal)


def draw_antenna(img, x, base_y, rod_height, ball, pal):
    """Rod ending just above base_y, with the ball on top."""
    rod_y = base_y - rod_height
    stamp(img, ["cc"] * rod_height, x, rod_y, pal)
    stamp(img, ball, x, rod_y - len(ball), pal)


def draw_claw(img, x, y, pincer, wrist, pal):
    stamp(img, wrist, x + 1, y + len(pincer), pal)
    stamp(img, pincer, x, y, pal)


def add_outline(img, color):
    """Put ink on every transparent pixel directly beside a part."""
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    mask = img.getchannel("A")
    for offset in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        out.paste(color, offset, mask)
    out.alpha_composite(img)
    return out


def draw_crab(**changes):
    p = {**DEFAULTS, **changes}
    pal = {**PALETTE, **p["colors"]}
    spr = {**SPRITES, **p["sprites"]}
    img = Image.new("RGBA", SIZE, (0, 0, 0, 0))
    x, y, w, h = p["body"]

    # Later parts cover earlier ones.
    for leg_x, length in zip(p["leg_x"], p["leg_length"]):
        draw_leg(img, x + leg_x, y + h, length, spr["foot"], pal)

    dx, dy = p["antenna"]
    draw_antenna(img, x + w // 2 - 1 + dx, y + dy, p["rod_height"], spr["ball"], pal)

    draw_body(img, x, y, w, h, pal)

    dx, dy = p["eye"]
    eye_x = x + (w - len(spr["eye"][0])) // 2 + dx
    eye_y = y + 2 + dy
    stamp(img, spr["eye"], eye_x, eye_y, pal)
    dx, dy = p["pupil"]
    stamp(img, spr["pupil"], eye_x + 2 + dx, eye_y + 1 + dy, pal)

    # Each claw overlaps the side of the body by one pixel.
    claw_w = len(spr["pincer"][0])
    dx, dy = p["claw_left"]
    draw_claw(img, x + 1 - claw_w + dx, y + 1 + dy, spr["pincer"], spr["wrist"], pal)
    dx, dy = p["claw_right"]
    draw_claw(img, x + w - 1 + dx, y + 1 + dy, spr["pincer"], spr["wrist"], pal)

    return add_outline(img, pal["k"])


# One entry per frame or variant, e.g. draw_crab(pupil=(1, 0), claw_left=(0, -1)).
frames = [
    draw_crab(),
]
