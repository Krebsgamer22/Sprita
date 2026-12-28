from PIL import Image

# ---------------------------------------------------------------- settings
W, H = 36, 42
CLEAR = (0, 0, 0, 0)
INK = "#1b1630"

# Ramps are (light, base, dark)
STEEL = ("#e2edf7", "#93a7c6", "#56658a")
RED = ("#f2776b", "#c73b50", "#7d2140")
BLUE = ("#9cc0f0", "#4f74c4", "#2b3f7a")
SKIN = ("#eda675", "#b8683f")  # (base, dark)
GOLD = ("#f0b541", "#a8622a")  # (base, dark)
BROWN = "#7a4a32"
DARK_BROWN = "#4a2c2a"

# Colours of each part; a variant overrides some of them.
LOOK = {
    "plume": RED,
    "helmet": STEEL,
    "skin": SKIN,
    "eyes": INK,
    "tunic": RED,
    "arms": STEEL,
    "belt": BROWN,
    "buckle": GOLD[0],
    "legs": STEEL,
    "boots": DARK_BROWN,
    "shield": BLUE,
    "emblem": GOLD[0],
    "blade": STEEL,
    "guard": GOLD,
    "grip": DARK_BROWN,
}

# (dx, dy) of each movable group; an animation frame overrides some of them.
# The shield follows the left arm, the sword follows the right arm.
POSE = {
    "body": (0, 0),  # everything except the legs
    "head": (0, 0),
    "arm_l": (0, 0),
    "arm_r": (0, 0),
    "shield": (0, 0),
    "sword": (0, 0),
    "leg_l": (0, 0),
    "leg_r": (0, 0),
}

# Sizes; the positions of neighbouring parts are derived from these.
TUNIC_X, TUNIC_Y = 10, 19
TUNIC_W, TUNIC_H = 12, 10
BELT_H = 2
BUCKLE_W = 2
ARM_W, ARM_H = 3, 6
HAND_H = 2
LEG_W, LEG_H = 4, 5
BOOT_H = 3
LEG_INSET = 1  # from the side of the tunic
BLADE_H = 11

# ---------------------------------------------------------------- sprites
# 1 = light, 2 = base, 3 = dark; other characters are named where drawn.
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
    "sEssEs",
    "sEssEs",
    "ssddss",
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
EMBLEM = [
    ".xx.",
    ".xx.",
    "xxxx",
    ".xx.",
    ".xx.",
]
GUARD = ["gggd"]


# ---------------------------------------------------------------- helpers
def sprite(img, x, y, rows, colors):
    """Draw text rows; colors maps characters to colours, '.' is skipped."""
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch != ".":
                rect(img, x + dx, y + dy, 1, 1, colors[ch])


def rect(img, x, y, w, h, color):
    img.paste(color, (x, y, x + w, y + h))


def shaded_rect(img, x, y, w, h, ramp):
    """Light on the top and left edges, dark on the bottom and right edges."""
    light, base, dark = ramp
    rect(img, x, y, w, h, base)
    rect(img, x, y, w - 1, 1, light)
    rect(img, x, y, 1, h - 1, light)
    rect(img, x + 1, y + h - 1, w - 1, 1, dark)
    rect(img, x + w - 1, y + 1, 1, h - 1, dark)


def shades(ramp):
    return dict(zip("123", ramp))


def outlined(img, color=INK):
    """Ink every transparent pixel directly beside an opaque one."""
    out = img.copy()
    alpha = img.getchannel("A")
    for y in range(img.height):
        for x in range(img.width):
            if alpha.getpixel((x, y)):
                continue
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if (0 <= nx < img.width and 0 <= ny < img.height
                        and alpha.getpixel((nx, ny))):
                    rect(out, x, y, 1, 1, color)
                    break
    return out


# ---------------------------------------------------------------- parts
# Each part is drawn with its top left corner at (x, y).
def draw_leg(img, x, y, look):
    shaded_rect(img, x, y, LEG_W, LEG_H, look["legs"])
    rect(img, x, y + LEG_H, LEG_W, BOOT_H, look["boots"])


def draw_belt(img, x, y, look):
    rect(img, x, y, TUNIC_W, BELT_H, look["belt"])
    rect(img, x + (TUNIC_W - BUCKLE_W) // 2, y, BUCKLE_W, BELT_H,
         look["buckle"])


def draw_tunic(img, x, y, look):
    shaded_rect(img, x, y, TUNIC_W, TUNIC_H, look["tunic"])


def draw_arm(img, x, y, look):
    shaded_rect(img, x, y, ARM_W, ARM_H, look["arms"])
    rect(img, x, y + ARM_H, ARM_W, HAND_H, look["skin"][0])


def draw_head(img, x, y, look):
    skin, skin_dark = look["skin"]
    sprite(img, x + 3, y - len(PLUME), PLUME, shades(look["plume"]))
    sprite(img, x, y, HELMET, shades(look["helmet"]))
    sprite(img, x + 2, y + 4, FACE,
           {"s": skin, "d": skin_dark, "E": look["eyes"]})


def draw_shield(img, x, y, look):
    sprite(img, x, y, SHIELD, shades(look["shield"]))
    sprite(img, x + 1, y + 1, EMBLEM, {"x": look["emblem"]})


def draw_sword(img, x, y, look):
    """(x, y) is the left end of the guard; the blade points up."""
    light, base, _ = look["blade"]
    rect(img, x + 1, y - BLADE_H, 1, BLADE_H, light)
    rect(img, x + 2, y - BLADE_H, 1, BLADE_H, base)
    sprite(img, x, y, GUARD, dict(zip("gd", look["guard"])))
    rect(img, x + 1, y + 1, 2, 2, look["grip"])


# ---------------------------------------------------------------- character
def knight(look=None, pose=None):
    """One finished image; look and pose hold only the changed entries."""
    look = {**LOOK, **(look or {})}
    pose = {**POSE, **(pose or {})}
    img = Image.new("RGBA", (W, H), CLEAR)

    def moved(x, y, group):
        dx, dy = pose[group]
        return x + dx, y + dy

    # Joints
    hip_y = TUNIC_Y + TUNIC_H + BELT_H
    leg_l = moved(TUNIC_X + LEG_INSET, hip_y, "leg_l")
    leg_r = moved(TUNIC_X + TUNIC_W - LEG_INSET - LEG_W, hip_y, "leg_r")
    tx, ty = moved(TUNIC_X, TUNIC_Y, "body")
    head = moved(tx + (TUNIC_W - len(HELMET[0])) // 2, ty - len(HELMET),
                 "head")
    arm_l = moved(tx - ARM_W, ty + 1, "arm_l")
    arm_r = moved(tx + TUNIC_W, ty + 1, "arm_r")
    shield = moved(arm_l[0] - len(SHIELD[0]), arm_l[1] + 1, "shield")
    sword = moved(arm_r[0] + ARM_W, arm_r[1] + ARM_H - 1, "sword")

    # Back to front
    draw_leg(img, *leg_l, look)
    draw_leg(img, *leg_r, look)
    draw_belt(img, tx, ty + TUNIC_H, look)
    draw_tunic(img, tx, ty, look)
    draw_arm(img, *arm_l, look)
    draw_arm(img, *arm_r, look)
    draw_head(img, *head, look)
    draw_shield(img, *shield, look)
    draw_sword(img, *sword, look)

    return outlined(img)


# ---------------------------------------------------------------- output
# More frames or variants, for example:
#   knight(pose={"body": (0, 1)})
#   knight(look={"tunic": BLUE, "plume": BLUE})
frames = [knight()]
