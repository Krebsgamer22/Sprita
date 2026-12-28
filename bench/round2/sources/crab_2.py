from PIL import Image, ImageDraw

W, H = 44, 32
CLEAR = (0, 0, 0, 0)
INK = "#1b1630"

# Colour ramps: light, mid, dark
STEEL = ("#e2edf7", "#93a7c6", "#56658a")
BLUE = ("#4f74c4", "#4f74c4", "#2b3f7a")
RED = ("#f2776b", "#c73b50", "#7d2140")
GOLD = ("#f0b541", "#f0b541", "#a8622a")
BROWN = ("#7a4a32", "#7a4a32", "#4a2c2a")

# Pixel maps: L/M/D = light/mid/dark of the main ramp,
# l/m/d = the same of the second ramp, K = ink, . = transparent
EYE = [
    "MMLLMM",
    "MLKKLM",
    "MMKKMM",
    "DMMMMD",
]
CLAW = [
    "LL..LL",
    "LL..LD",
    "LLLLDD",
    ".LLDD.",
    ".mmmm.",  # wrist
]
BALL = [
    "LL",
    "LD",
]

# The whole character. Pass changes to crab(), e.g. crab(claw_colour=RED).
# Part positions follow the body; the *_shift values move single parts (x, y).
CRAB = {
    "body": (13, 17, 18, 8),  # x, y, width, height
    "body_colour": STEEL,

    "eye": EYE,
    "eye_colour": RED,
    "eye_shift": (0, 0),  # from centred, 2 below the body top

    "leg_x": (1, 4, 12, 15),  # leg 1 to leg 4, from the body's left edge
    "leg_heights": (5, 5, 5, 5),  # including the 2 px foot
    "leg_colour": STEEL,
    "foot_colour": BROWN,

    "rod_height": 3,
    "rod_colour": STEEL,
    "ball": BALL,
    "ball_colour": GOLD,
    "antenna_shift": (0, 0),  # from centred on the body top

    "claw_left": CLAW,
    "claw_right": CLAW,
    "claw_colour": BLUE,
    "wrist_colour": STEEL,
    "claw_left_shift": (0, 0),
    "claw_right_shift": (0, 0),
}


def rect(img, x, y, w, h, colour):
    if w > 0 and h > 0:
        ImageDraw.Draw(img).rectangle((x, y, x + w - 1, y + h - 1), fill=colour)


def stamp(img, x, y, rows, ramp, ramp2=STEEL):
    colours = dict(zip("LMDlmd", ramp + ramp2), K=INK)
    d = ImageDraw.Draw(img)
    for dy, row in enumerate(rows):
        for dx, key in enumerate(row):
            if key != ".":
                d.point((x + dx, y + dy), fill=colours[key])


def draw_body(img, x, y, w, h, ramp):
    light, mid, dark = ramp
    rect(img, x, y, w, h, mid)
    rect(img, x, y, w - 1, 1, light)
    rect(img, x, y, 1, h - 1, light)
    rect(img, x + 1, y + h - 1, w - 1, 1, dark)
    rect(img, x + w - 1, y + 1, 1, h - 1, dark)


def draw_leg(img, x, y, h, ramp, foot):
    ankle = y + h - 3
    rect(img, x, y, 2, h - 2, ramp[1])
    rect(img, x + 1, ankle, 1, 1, ramp[2])
    rect(img, x, ankle + 1, 2, 1, foot[1])
    rect(img, x, ankle + 2, 2, 1, foot[2])


def draw_antenna(img, x, y, rod_height, rod, ball_rows, ball):
    """x, y is the left pixel of the row just above the body."""
    top = y - rod_height + 1
    rect(img, x, top, 2, rod_height, rod[2])
    ball_x = x + (2 - len(ball_rows[0])) // 2
    stamp(img, ball_x, top - len(ball_rows), ball_rows, ball)


def outline(img):
    """Ink every transparent pixel directly beside a drawn one."""
    src = img.copy()
    alpha = src.getchannel("A").load()
    d = ImageDraw.Draw(img)
    for y in range(img.height):
        for x in range(img.width):
            if alpha[x, y]:
                continue
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= nx < img.width and 0 <= ny < img.height and alpha[nx, ny]:
                    d.point((x, y), fill=INK)
                    break


def crab(**changes):
    unknown = set(changes) - set(CRAB)
    if unknown:
        raise ValueError("unknown settings: %s" % sorted(unknown))
    c = {**CRAB, **changes}
    img = Image.new("RGBA", (W, H), CLEAR)
    bx, by, bw, bh = c["body"]

    # Drawn back to front
    draw_body(img, bx, by, bw, bh, c["body_colour"])

    dx, dy = c["eye_shift"]
    eye_x = bx + (bw - len(c["eye"][0])) // 2
    stamp(img, eye_x + dx, by + 2 + dy, c["eye"], c["eye_colour"])

    for leg_x, leg_h in zip(c["leg_x"], c["leg_heights"]):
        draw_leg(img, bx + leg_x, by + bh, leg_h, c["leg_colour"], c["foot_colour"])

    dx, dy = c["antenna_shift"]
    draw_antenna(img, bx + (bw - 2) // 2 + dx, by - 1 + dy, c["rod_height"],
                 c["rod_colour"], c["ball"], c["ball_colour"])

    # Each claw overlaps the body by one column
    dx, dy = c["claw_left_shift"]
    left_x = bx + 1 - len(c["claw_left"][0])
    stamp(img, left_x + dx, by + 1 + dy, c["claw_left"],
          c["claw_colour"], c["wrist_colour"])
    dx, dy = c["claw_right_shift"]
    stamp(img, bx + bw - 1 + dx, by + 1 + dy, c["claw_right"],
          c["claw_colour"], c["wrist_colour"])

    outline(img)
    return img


# One crab() per animation frame or variant
frames = [crab()]
