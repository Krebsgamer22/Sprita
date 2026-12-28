from PIL import Image, ImageDraw

# ---------------------------------------------------------------- canvas
WIDTH, HEIGHT = 36, 42
CENTER_X = 16   # symmetry axis of the body: between columns 15 and 16
GROUND_Y = 39   # first row below the boots

# ---------------------------------------------------------------- colours
# A ramp runs from light to dark. Digits in sprites pick a ramp entry (1 = first).
INK = "#1b1630"
RED = ("#f2776b", "#c73b50", "#7d2140")
STEEL = ("#e2edf7", "#93a7c6", "#56658a")
BLUE = ("#9cc0f0", "#4f74c4", "#2b3f7a")
GOLD = ("#f0b541", "#a8622a")
SKIN = ("#eda675", "#b8683f")
DARK_BROWN = "#4a2c2a"
BROWN = "#7a4a32"

# ---------------------------------------------------------------- sprites
PLUME = [
    ".112",
    "1123",
    "1223",
]
HELMET = [
    "..111112..",
    ".11222223.",
    "1122222233",
    "1222222223",
    "1222222223",
    "1222222223",
    "1222222223",
    ".22222223.",
]
FACE = [
    "111111",
    "111111",
    "112211",
]
EYES = [
    "1..1",
    "1..1",
]
SHIELD = [
    "111111",
    "122223",
    "122223",
    "122223",
    "122223",
    "122223",
    "122223",
    ".1223.",
    "..33..",
]
CROSS = [
    ".11.",
    ".11.",
    "1111",
    ".11.",
    ".11.",
]
GUARD = ["1112"]

# ---------------------------------------------------------------- characters
# Sizes are (width, height). Set a sprite or an item to None to leave it out.
KNIGHT = {
    "boot_size": (4, 3), "boot_color": DARK_BROWN,
    "leg_size": (4, 5), "leg_ramp": STEEL, "leg_gap": 2,
    "belt_size": (12, 2), "belt_color": BROWN,
    "buckle_size": (2, 2), "buckle_color": GOLD[0],
    "tunic_size": (12, 10), "tunic_ramp": RED,
    "arm_size": (3, 6), "arm_ramp": STEEL, "shoulder_drop": 1,
    "hand_size": (3, 2), "skin_ramp": SKIN,
    "helmet": HELMET, "helmet_ramp": STEEL,
    "face": FACE, "face_offset": (2, 4),    # from the helmet's top left
    "eyes": EYES, "eyes_offset": (1, 0),    # from the face's top left
    "eye_color": INK,
    "plume": PLUME, "plume_ramp": RED,
    "shield": SHIELD, "shield_ramp": BLUE,
    "shield_rise": 5,                       # rows from shield top to hand top
    "emblem": CROSS, "emblem_ramp": GOLD, "emblem_offset": (1, 1),
    "sword": True,
    "blade_size": (2, 11), "blade_ramp": STEEL,
    "guard": GUARD, "guard_ramp": GOLD,
    "grip_size": (2, 2), "grip_color": DARK_BROWN,
}

# ---------------------------------------------------------------- poses
# (dx, dy) per group; groups that are not listed stay in place.
#   body: everything above the legs     head: helmet, face and plume
#   left_arm: arm, hand and shield      right_arm: arm, hand and sword
#   left_leg, right_leg: leg and boot
STAND = {}


# ---------------------------------------------------------------- drawing tools
def box(d, x, y, size, color):
    """Flat rectangle."""
    w, h = size
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=color)


def shaded_box(d, x, y, size, ramp):
    """Rectangle lit from the top left."""
    light, mid, dark = ramp
    w, h = size
    right, bottom = x + w - 1, y + h - 1
    box(d, x, y, size, mid)
    d.line((x, y, right - 1, y), fill=light)
    d.line((x, y, x, bottom - 1), fill=light)
    d.line((right, y + 1, right, bottom), fill=dark)
    d.line((x + 1, bottom, right, bottom), fill=dark)


def sprite(d, x, y, rows, ramp):
    """Digit map; '.' is transparent."""
    for j, row in enumerate(rows or []):
        for i, key in enumerate(row):
            if key != ".":
                d.point((x + i, y + j), fill=ramp[int(key) - 1])


def centered(x, width):
    return x - width // 2


def add_outline(img):
    """Ink on every transparent pixel directly beside a drawn one."""
    mask = img.getchannel("A")
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    for offset in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        out.paste(INK, offset, mask)
    return Image.alpha_composite(out, img)


# ---------------------------------------------------------------- parts
def draw_leg(d, c, x, y):
    shaded_box(d, x, y, c["leg_size"], c["leg_ramp"])
    box(d, x, y + c["leg_size"][1], c["boot_size"], c["boot_color"])


def draw_belt(d, c, cx, y):
    box(d, centered(cx, c["belt_size"][0]), y, c["belt_size"], c["belt_color"])
    box(d, centered(cx, c["buckle_size"][0]), y, c["buckle_size"], c["buckle_color"])


def draw_arm(d, c, x, y):
    """Draws arm and hand; returns the hand's top left."""
    shaded_box(d, x, y, c["arm_size"], c["arm_ramp"])
    hand_y = y + c["arm_size"][1]
    box(d, x, hand_y, c["hand_size"], c["skin_ramp"][0])
    return x, hand_y


def draw_head(d, c, cx, bottom):
    """The helmet stands on row `bottom`; the plume stands on the helmet."""
    x = centered(cx, len(c["helmet"][0]))
    y = bottom - len(c["helmet"])
    sprite(d, x, y, c["helmet"], c["helmet_ramp"])
    face_x, face_y = x + c["face_offset"][0], y + c["face_offset"][1]
    sprite(d, face_x, face_y, c["face"], c["skin_ramp"])
    sprite(d, face_x + c["eyes_offset"][0], face_y + c["eyes_offset"][1],
           c["eyes"], (c["eye_color"],))
    if c["plume"]:
        sprite(d, centered(cx, len(c["plume"][0])), y - len(c["plume"]),
               c["plume"], c["plume_ramp"])


def draw_shield(d, c, hand_x, hand_y):
    """The shield's right edge touches the hand."""
    x = hand_x - len(c["shield"][0])
    y = hand_y - c["shield_rise"]
    sprite(d, x, y, c["shield"], c["shield_ramp"])
    sprite(d, x + c["emblem_offset"][0], y + c["emblem_offset"][1],
           c["emblem"], c["emblem_ramp"])


def draw_sword(d, c, hand_x, hand_y):
    """The guard starts right of the hand, one row above it."""
    x = hand_x + c["hand_size"][0]
    guard_y = hand_y - len(c["guard"])
    cx = x + len(c["guard"][0]) // 2
    blade_w, blade_h = c["blade_size"]
    blade_x = centered(cx, blade_w)
    box(d, blade_x, guard_y - blade_h, c["blade_size"], c["blade_ramp"][1])
    box(d, blade_x, guard_y - blade_h, (1, blade_h), c["blade_ramp"][0])
    sprite(d, x, guard_y, c["guard"], c["guard_ramp"])
    box(d, centered(cx, c["grip_size"][0]), hand_y, c["grip_size"], c["grip_color"])


# ---------------------------------------------------------------- assembly
def draw_character(c, pose=STAND):
    img = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def shift(group):
        return pose.get(group, (0, 0))

    # Legs, stacked up from the ground
    leg_w, leg_h = c["leg_size"]
    leg_y = GROUND_Y - c["boot_size"][1] - leg_h
    left_leg_x = CENTER_X - c["leg_gap"] // 2 - leg_w
    for group, x in (("left_leg", left_leg_x),
                     ("right_leg", left_leg_x + leg_w + c["leg_gap"])):
        dx, dy = shift(group)
        draw_leg(d, c, x + dx, leg_y + dy)

    # Body, stacked on the legs
    body_dx, body_dy = shift("body")
    cx = CENTER_X + body_dx
    belt_y = leg_y + body_dy - c["belt_size"][1]
    tunic_w, tunic_h = c["tunic_size"]
    tunic_x, tunic_y = centered(cx, tunic_w), belt_y - tunic_h
    draw_belt(d, c, cx, belt_y)
    shaded_box(d, tunic_x, tunic_y, c["tunic_size"], c["tunic_ramp"])

    # Head
    dx, dy = shift("head")
    draw_head(d, c, cx + dx, tunic_y + dy)

    # Arms and what they hold
    arm_y = tunic_y + c["shoulder_drop"]
    dx, dy = shift("left_arm")
    left_hand = draw_arm(d, c, tunic_x - c["arm_size"][0] + dx, arm_y + dy)
    dx, dy = shift("right_arm")
    right_hand = draw_arm(d, c, tunic_x + tunic_w + dx, arm_y + dy)
    if c["shield"]:
        draw_shield(d, c, *left_hand)
    if c["sword"]:
        draw_sword(d, c, *right_hand)

    return add_outline(img)


# ---------------------------------------------------------------- output
# One (character, pose) pair per frame. A variant is a changed copy,
# e.g. {**KNIGHT, "tunic_ramp": BLUE, "plume": None}.
FRAMES = [
    (KNIGHT, STAND),
]
frames = [draw_character(character, pose) for character, pose in FRAMES]
