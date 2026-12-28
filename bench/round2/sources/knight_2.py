from PIL import Image, ImageDraw

W, H = 36, 42
CX = 16      # body axis: runs between columns CX-1 and CX
GROUND = 39  # first row below the boots

INK = "#1b1630"

# Ramps: (light, mid, dark)
STEEL = ("#e2edf7", "#93a7c6", "#56658a")
RED = ("#f2776b", "#c73b50", "#7d2140")
BLUE = ("#9cc0f0", "#4f74c4", "#2b3f7a")

# Pixel maps: 1 = light, 2 = mid, 3 = dark of the part's ramp, . = empty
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

# Everything a variant or an animation frame can change.
# Sizes are (width, height). Moves are (dx, dy) from the rest position;
# whatever is attached to a part follows it.
KNIGHT = {
    # colours
    "outline": INK,
    "eyes": INK,
    "plume": RED,
    "helmet": STEEL,
    "tunic": RED,
    "arms": STEEL,
    "legs": STEEL,
    "shield": BLUE,
    "blade": STEEL,
    "skin": "#eda675",
    "skin_shade": "#b8683f",
    "belt": "#7a4a32",
    "buckle": "#f0b541",
    "boots": "#4a2c2a",
    "cross": "#f0b541",
    "guard": "#f0b541",
    "guard_shade": "#a8622a",
    "grip": "#4a2c2a",
    # pixel maps (None leaves the part out)
    "plume_map": PLUME,
    "helmet_map": HELMET,
    "shield_map": SHIELD,
    "has_sword": True,
    # sizes
    "leg_size": (4, 5),
    "leg_gap": 2,
    "boot_h": 3,
    "belt_h": 2,
    "tunic_size": (12, 10),
    "arm_size": (3, 6),
    "hand_h": 2,
    "blade_size": (2, 11),
    "grip_h": 2,
    # moves
    "body_move": (0, 0),       # belt, tunic, head, arms
    "head_move": (0, 0),       # with plume
    "left_arm_move": (0, 0),   # with hand and shield
    "right_arm_move": (0, 0),  # with hand and sword
    "left_leg_move": (0, 0),   # with boot
    "right_leg_move": (0, 0),  # with boot
}


# ---------- drawing helpers ----------

def box(d, x, y, w, h, color):
    if w > 0 and h > 0:
        d.rectangle((x, y, x + w - 1, y + h - 1), fill=color)


def bevel(d, x, y, w, h, ramp):
    """Shaded rectangle: light from the top left."""
    light, mid, dark = ramp
    box(d, x, y, w, h, mid)
    box(d, x, y, w - 1, 1, light)
    box(d, x, y, 1, h - 1, light)
    box(d, x + 1, y + h - 1, w - 1, 1, dark)
    box(d, x + w - 1, y + 1, 1, h - 1, dark)


def stamp(d, x, y, rows, ramp):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != ".":
                d.point((x + i, y + j), fill=ramp[int(ch) - 1])


def add_outline(img, color):
    """Colour every transparent pixel directly beside a part."""
    out = img.copy()
    src, dst = img.load(), out.load()
    ink = Image.new("RGBA", (1, 1), color).getpixel((0, 0))
    w, h = img.size
    for y in range(h):
        for x in range(w):
            if src[x, y][3]:
                continue
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= nx < w and 0 <= ny < h and src[nx, ny][3]:
                    dst[x, y] = ink
                    break
    return out


# ---------- parts ----------

def draw_leg(d, c, x, y):
    w, h = c["leg_size"]
    bevel(d, x, y, w, h, c["legs"])
    box(d, x, y + h, w, c["boot_h"], c["boots"])


def draw_belt(d, c, cx, y):
    w = c["tunic_size"][0]
    box(d, cx - w // 2, y, w, c["belt_h"], c["belt"])
    box(d, cx - 1, y, 2, c["belt_h"], c["buckle"])


def draw_tunic(d, c, cx, y):
    w, h = c["tunic_size"]
    bevel(d, cx - w // 2, y, w, h, c["tunic"])


def draw_head(d, c, cx, bottom):
    """bottom: first row below the helmet."""
    rows = c["helmet_map"]
    x, y = cx - len(rows[0]) // 2, bottom - len(rows)
    stamp(d, x, y, rows, c["helmet"])
    draw_face(d, c, cx, y + 4)
    if c["plume_map"]:
        stamp(d, cx - 2, y - len(c["plume_map"]), c["plume_map"], c["plume"])


def draw_face(d, c, cx, y):
    box(d, cx - 3, y, 6, 3, c["skin"])
    box(d, cx - 2, y, 1, 2, c["eyes"])
    box(d, cx + 1, y, 1, 2, c["eyes"])
    box(d, cx - 1, y + 2, 2, 1, c["skin_shade"])


def draw_arm(d, c, x, y):
    """Draws arm and hand, returns the top row of the hand."""
    w, h = c["arm_size"]
    bevel(d, x, y, w, h, c["arms"])
    box(d, x, y + h, w, c["hand_h"], c["skin"])
    return y + h


def draw_shield(d, c, right, hand_y):
    """right: first column to the right of the shield."""
    rows = c["shield_map"]
    x, y = right - len(rows[0]), hand_y - 5
    stamp(d, x, y, rows, c["shield"])
    box(d, x + 2, y + 1, 2, 5, c["cross"])
    box(d, x + 1, y + 3, 4, 1, c["cross"])


def draw_sword(d, c, x, hand_y):
    """x: left column of the guard; the grip starts at hand_y."""
    w, h = c["blade_size"]
    light, mid, _ = c["blade"]
    guard_y = hand_y - 1
    box(d, x + 1, guard_y - h, w, h, mid)
    box(d, x + 1, guard_y - h, 1, h, light)
    box(d, x, guard_y, w + 2, 1, c["guard"])
    box(d, x + w + 1, guard_y, 1, 1, c["guard_shade"])
    box(d, x + 1, hand_y, w, c["grip_h"], c["grip"])


# ---------- character ----------

def render(base=KNIGHT, **changes):
    """Draw one character, e.g. render(tunic=BLUE, head_move=(0, 1))."""
    c = {**base, **changes}
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Rest positions, stacked up from the ground
    leg_w, leg_h = c["leg_size"]
    tunic_w, tunic_h = c["tunic_size"]
    arm_w = c["arm_size"][0]
    leg_y = GROUND - c["boot_h"] - leg_h
    left_leg_x = CX - c["leg_gap"] // 2 - leg_w
    right_leg_x = left_leg_x + leg_w + c["leg_gap"]

    bx, by = c["body_move"]
    body_x = CX + bx
    belt_y = leg_y - c["belt_h"] + by
    tunic_y = belt_y - tunic_h
    tunic_x = body_x - tunic_w // 2
    shoulder_y = tunic_y + 1

    # Back to front
    dx, dy = c["left_leg_move"]
    draw_leg(d, c, left_leg_x + dx, leg_y + dy)
    dx, dy = c["right_leg_move"]
    draw_leg(d, c, right_leg_x + dx, leg_y + dy)

    draw_belt(d, c, body_x, belt_y)
    draw_tunic(d, c, body_x, tunic_y)

    dx, dy = c["head_move"]
    draw_head(d, c, body_x + dx, tunic_y + dy)

    dx, dy = c["left_arm_move"]
    arm_x = tunic_x - arm_w + dx
    hand_y = draw_arm(d, c, arm_x, shoulder_y + dy)
    if c["shield_map"]:
        draw_shield(d, c, arm_x, hand_y)

    dx, dy = c["right_arm_move"]
    arm_x = tunic_x + tunic_w + dx
    hand_y = draw_arm(d, c, arm_x, shoulder_y + dy)
    if c["has_sword"]:
        draw_sword(d, c, arm_x + arm_w, hand_y)

    return add_outline(img, c["outline"])


# One render(...) per animation frame or variant
frames = [
    render(KNIGHT),
]
