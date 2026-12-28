"""The 8 step 0 tasks. Every check is stated in the task text the model reads."""
from dataclasses import dataclass

from formats import from_sprita, to_grid

INK = {"ink": ["#1b1630"]}
STEEL = {"steel": ["#56658a", "#93a7c6", "#e2edf7"]}
RED = {"red": ["#7d2140", "#c73b50", "#f2776b"]}
GREEN = {"green": ["#24483a", "#4f8a4d", "#a5cf6b"]}
SKIN = {"skin": ["#b8683f", "#eda675", "#ffd6a8"]}
GOLD = {"gold": ["#a8622a", "#f0b541"]}
BROWN = {"brown": ["#4a2c2a", "#7a4a32"]}
WHITE = {"white": ["#ffffff"]}

OUTLINE = "Outline: every sprite pixel that has a transparent pixel or the canvas edge directly above, below, left or right of it is ink."
PIECE = "The sprite is one connected piece (diagonal contact counts)."


@dataclass
class Task:
    id: str
    kind: str
    text: str
    colors: dict
    check: object
    size: tuple
    frames: int = 1
    source: dict = None     # format -> starting file, for edits


class Look:
    """Helpers over one frame. Problems are collected in a shared list."""

    def __init__(self, frame, colors):
        self.f, self.h, self.w = frame, len(frame), len(frame[0])
        self.pts = {(x, y): c for y, row in enumerate(frame) for x, c in enumerate(row) if c}
        self.colors = colors
        xs, ys = [p[0] for p in self.pts], [p[1] for p in self.pts]
        self.x0, self.x1, self.y0, self.y1 = min(xs), max(xs), min(ys), max(ys)

    def of(self, ramp, tone=None):
        want = self.colors[ramp] if tone is None else [self.colors[ramp][tone]]
        return {p for p, c in self.pts.items() if c in want}

    def groups(self, pts, diagonal=True):
        steps = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a or b) and (diagonal or not (a and b))]
        left, out = set(pts), []
        while left:
            stack, comp = [left.pop()], set()
            while stack:
                x, y = stack.pop()
                comp.add((x, y))
                for a, b in steps:
                    q = (x + a, y + b)
                    if q in left:
                        left.remove(q)
                        stack.append(q)
            out.append(comp)
        return out

    def outline_errors(self):
        return sorted(p for p, c in self.pts.items() if c != self.colors["ink"][0] and any(
            (p[0] + a, p[1] + b) not in self.pts for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))))

    def symmetric(self):
        return all((self.x0 + self.x1 - x, y) in self.pts for x, y in self.pts)

    def runs(self, y):
        row = [(x, y) in self.pts for x in range(self.w)]
        return sum(1 for x, v in enumerate(row) if v and (x == 0 or not row[x - 1]))


def mean(pts, i):
    return sum(p[i] for p in pts) / len(pts) if pts else 0


def score(task, frames):
    """Return a list of problems; an empty list means solved."""
    w, h = task.size
    sizes = {(len(f[0]), len(f)) for f in frames}
    if sizes != {(w, h)}:
        return [f"the image must be {w}x{h}, but it is " + ", ".join(f"{a}x{b}" for a, b in sorted(sizes))]
    if len(frames) != task.frames:
        return [f"expected {task.frames} frame(s), got {len(frames)}"]
    allowed = {c for r in task.colors.values() for c in r}
    out, looks = [], []
    for i, f in enumerate(frames):
        tag = f"frame {i + 1}: " if len(frames) > 1 else ""
        used = {c for row in f for c in row if c}
        if not used:
            return [tag + "the image is empty"]
        if "partial" in used:
            out.append(tag + "there are partly transparent pixels")
        if used - allowed - {"partial"}:
            out.append(tag + "colours outside the list: " + ", ".join(sorted(used - allowed - {"partial"})[:4]))
        look = Look(f, task.colors)
        looks.append(look)
        bad = look.outline_errors()
        if bad:
            out.append(tag + f"{len(bad)} pixels break the outline rule, for example (x, y) = {bad[0]}")
        n = len(look.groups(look.pts))
        if n != 1:
            out.append(tag + f"the sprite has {n} separate pieces, it must be 1")
    need = lambda ok, msg: None if ok else out.append(msg)
    task.check(looks if len(looks) > 1 else looks[0], need)
    return out


def potion(s, need):
    height, mid = s.y1 - s.y0 + 1, (s.y0 + s.y1) / 2
    need(height >= 14, f"the sprite is {height} px tall, it must be at least 14")
    need(s.symmetric(), "the silhouette is not left-right symmetric")
    cork, red, glass = s.of("brown"), s.of("red"), s.of("glass")
    need(len(cork) >= 4, f"only {len(cork)} brown cork pixels, at least 4 are needed")
    need(all(y < s.y0 + 5 for _, y in cork), "cork pixels must be in the top 5 rows of the sprite")
    need(len(red) >= 20, f"only {len(red)} red liquid pixels, at least 20 are needed")
    need(all(y >= mid for _, y in red), "liquid pixels must be in the lower half of the sprite")
    need(all(s.of("red", t) for t in range(3)), "the liquid must use all 3 red tones")
    need(len(glass) >= 4, f"only {len(glass)} glass pixels, at least 4 are needed")


def sword(s, need):
    steel, gold, grip = s.of("steel"), s.of("gold"), s.of("brown")
    has = lambda xs, ys: any((x, y) in s.pts for x in xs for y in ys)
    need(has(range(13, 16), range(3)), "no sprite pixel in the top right 3x3 corner")
    need(has(range(3), range(13, 16)), "no sprite pixel in the bottom left 3x3 corner")
    need(not has(range(5), range(5)), "the top left 5x5 corner must be empty")
    need(not has(range(11, 16), range(11, 16)), "the bottom right 5x5 corner must be empty")
    need(len(steel) >= 12, f"only {len(steel)} steel pixels, at least 12 are needed")
    need(s.of("steel", 0) and s.of("steel", 2), "the blade must use both the darkest and the lightest steel tone")
    need(len(gold) >= 4, f"only {len(gold)} gold pixels, at least 4 are needed")
    need(len(grip) >= 3, f"only {len(grip)} brown pixels, at least 3 are needed")
    if steel and gold and grip:
        need(mean(steel, 0) > mean(gold, 0) > mean(grip, 0) and mean(steel, 1) < mean(gold, 1) < mean(grip, 1),
             "from bottom left to top right the order must be grip, guard, blade")


def heart(s, need):
    size = (s.x1 - s.x0 + 1, s.y1 - s.y0 + 1)
    need(size == (14, 13), f"the heart is {size[0]}x{size[1]}, it must be 14x13")
    need(s.x0 == 1, f"the heart starts at column {s.x0}, it must start at column 1")
    need(s.symmetric(), "the silhouette is not left-right symmetric")
    need(s.runs(s.y0) == 2, f"the top row has {s.runs(s.y0)} separate runs, it must have 2")
    last = sum((x, s.y1) in s.pts for x in range(s.w))
    need(last <= 2, f"the bottom row is {last} px wide, at most 2 is allowed")
    need(all(s.of("red", t) for t in range(3)), "all 3 red tones must be used")
    light = s.of("red", 2)
    left = sum(x < 8 for x, _ in light)
    need(left >= 3, f"only {left} lightest-red pixels in the left half, at least 3 are needed")
    need(left > len(light) - left, "the left half must have more lightest-red pixels than the right half")


def slime(s, need):
    wide, high = s.x1 - s.x0 + 1, s.y1 - s.y0 + 1
    need(s.y1 == 23, "the slime must stand on the bottom row of the canvas")
    base = sum((x, s.y1) in s.pts for x in range(s.w))
    need(base >= 12, f"the bottom row is {base} px wide, at least 12 is needed")
    need(wide > high, f"the slime is {wide}x{high}, it must be wider than tall")
    need(high >= 12, f"the slime is {high} px tall, at least 12 is needed")
    need(s.symmetric(), "the silhouette is not left-right symmetric")
    need(all(s.of("green", t) for t in range(3)), "all 3 green tones must be used")
    eyes = sorted(s.groups(s.of("white")), key=min)
    need(len(eyes) == 2, f"there are {len(eyes)} separate groups of white pixels, there must be 2 (the eyes)")
    if len(eyes) == 2:
        rows = [{y for _, y in e} for e in eyes]
        need(len(eyes[0]) == len(eyes[1]) and rows[0] == rows[1], "the eyes must have the same number of white pixels, on the same rows")
        mid = (s.x0 + s.x1) / 2
        need(max(x for x, _ in eyes[0]) < mid < min(x for x, _ in eyes[1]), "one eye must be left and one right of the middle")
        ink = s.of("ink")
        need(all(any((x + a, y + b) in ink for x, y in e for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) for e in eyes),
             "each eye needs an ink pupil that touches its white pixels")


def knight(s, need):
    high = s.y1 - s.y0 + 1
    need(s.y1 == 27, "the knight must stand on the bottom row of the canvas")
    need(high >= 22, f"the knight is {high} px tall, at least 22 is needed")
    need(s.runs(s.y1) == 2, f"the bottom row has {s.runs(s.y1)} separate runs, it must have 2 (the feet)")
    for name, n in (("steel", 20), ("red", 20), ("skin", 6), ("gold", 3)):
        need(len(s.of(name)) >= n, f"only {len(s.of(name))} {name} pixels, at least {n} are needed")
    skin, red, steel = s.of("skin"), s.of("red"), s.of("steel")
    if skin and red:
        need(mean(skin, 1) < mean(red, 1), "the face must be above the tunic")
        edge = max(x for x, _ in skin)
        best = 0
        for x in range(edge + 1, s.w):
            run = 0
            for y in range(s.h):
                run = run + 1 if (x, y) in steel else 0
                best = max(best, run)
        need(best >= 6, f"the longest vertical steel run right of the face is {best} px, the blade needs at least 6")


def mushroom(looks, need):
    a, b, c, d = looks
    need(a.f == d.f, "frames 1 and 4 must be identical")
    need(b.f == c.f, "frames 2 and 3 must be identical")
    need(a.f[-2:] == b.f[-2:], "the bottom 2 canvas rows must be the same in all frames")
    need(a.y1 == 15, "the mushroom must stand on the bottom row of the canvas")
    need(b.y0 == a.y0 + 1, f"the top of the sprite is at row {a.y0} in frame 1 and row {b.y0} in frame 2, it must be exactly 1 lower")
    need(a.f[a.y0:a.y0 + 5] == b.f[a.y0 + 1:a.y0 + 6], "the top 5 rows of the cap must look the same in frame 2, moved down by 1")
    for name, n in (("red", 20), ("white", 4), ("skin", 8)):
        need(len(a.of(name)) >= n, f"only {len(a.of(name))} {name} pixels in frame 1, at least {n} are needed")
    need(a.y1 - a.y0 + 1 >= 12, f"the sprite is {a.y1 - a.y0 + 1} px tall in frame 1, at least 12 is needed")


# ---- the edit tasks start from this sprite, written in all three formats

GUARD = {"sprita": '''palette(
  ink   = "#1b1630",
  steel = ["#56658a", "#93a7c6", "#e2edf7"],
  red   = ["#7d2140", "#c73b50", "#f2776b"],
  skin  = ["#b8683f", "#eda675", "#ffd6a8"],
  brown = ["#4a2c2a", "#7a4a32"],
)

legs = rect(3, 4, steel)
  | rect(3, 4, steel, at=(5, 0))
  | joint(hip=top)

body = rect(10, 7, red)
  | rect(10, 1, brown.dark, at=(0, 6))
  | joint(neck=top, hip=bottom)

head = rect(8, 6, skin)
  | rect(8, 2, brown.light)
  | rect(1, 2, ink, at=(2, 3))
  | rect(1, 2, ink, at=(5, 3))
  | joint(neck=bottom)

guard = legs
  | attach(body, hip)
  | attach(head, neck)
  | outline(ink)
  | canvas(24, 24, align=bottom)
''', "python": '''from PIL import Image, ImageDraw

INK = "#1b1630"
STEEL = ["#56658a", "#93a7c6", "#e2edf7"]
RED = ["#7d2140", "#c73b50", "#f2776b"]
SKIN = ["#b8683f", "#eda675", "#ffd6a8"]
BELT = "#4a2c2a"
HAIR = "#7a4a32"

img = Image.new("RGBA", (24, 24), (0, 0, 0, 0))
d = ImageDraw.Draw(img)


def block(x, y, w, h, ramp):
    """Shaded rectangle: light top and left, dark bottom and right."""
    dark, mid, light = ramp
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=mid)
    d.line((x, y, x + w - 2, y), fill=light)
    d.line((x, y, x, y + h - 2), fill=light)
    d.line((x + 1, y + h - 1, x + w - 1, y + h - 1), fill=dark)
    d.line((x + w - 1, y + 1, x + w - 1, y + h - 1), fill=dark)


def flat(x, y, w, h, color):
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=color)


# legs
block(8, 19, 3, 4, STEEL)
block(13, 19, 3, 4, STEEL)
# body
block(7, 12, 10, 6, RED)
flat(7, 18, 10, 1, BELT)
# head
flat(8, 6, 8, 2, HAIR)
block(8, 8, 8, 4, SKIN)
flat(10, 9, 1, 2, INK)
flat(13, 9, 1, 2, INK)

# outline
src = img.copy().load()
for y in range(24):
    for x in range(24):
        if src[x, y][3] == 0:
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < 24 and 0 <= ny < 24 and src[nx, ny][3]:
                    img.putpixel((x, y), (27, 22, 48, 255))
                    break

frames = [img]
'''}
GUARD_FRAMES = from_sprita(GUARD["sprita"])
GUARD["grid"] = to_grid(GUARD_FRAMES)
BASE = GUARD_FRAMES[0]
TOP = next(y for y, r in enumerate(BASE) if any(r))
CLOTH = [y for y, r in enumerate(BASE) if set(r) & set(RED["red"])]


def taller(s, need):
    first, last = CLOTH[0], CLOTH[-1]
    need(s.f[last + 1:] == BASE[last + 1:], "the belt and everything below it must stay exactly the same")
    need(s.f[TOP - 2:first - 2] == BASE[TOP:first], "the head must look the same, moved up by exactly 2")
    need(not any(any(r) for r in s.f[:TOP - 2]), "there must be nothing above the head")
    red = set(RED["red"])
    rows = [y for y, r in enumerate(s.f) if set(r) & red]
    need(len(rows) == len(CLOTH) + 2, f"the red tunic is {len(rows)} rows tall, it must be {len(CLOTH) + 2}")
    span = [x for x, c in enumerate(BASE[first + 2]) if c in red]
    ok = all([x for x, c in enumerate(s.f[y]) if c in red] == span for y in range(first - 2, last + 1))
    need(ok, "the tunic must keep its width and position on every row")


def recolor(s, need):
    new = dict(zip(RED["red"], GREEN["green"]))
    want = [[new.get(c, c) for c in row] for row in BASE]
    eye = min((x, y) for y, row in enumerate(BASE) for x, c in enumerate(row)
              if c == INK["ink"][0] and x > 11 and 0 < y - TOP < CLOTH[0] - TOP and row[x - 1] in SKIN["skin"]
              and row[x + 1] in SKIN["skin"])
    want[eye[1]][eye[0]] = SKIN["skin"][1]
    diff = [(x, y) for y in range(24) for x in range(24) if s.f[y][x] != want[y][x]]
    need(not diff, f"{len(diff)} pixels differ from the requested result" +
         (f", for example (x, y) = {diff[0]}: found {s.f[diff[0][1]][diff[0][0]]}, expected {want[diff[0][1]][diff[0][0]]}" if diff else ""))


BLUE = {"glass": ["#3f6f8f", "#a9d8e6"]}
TASKS = [
    Task("potion", "item", f"""Draw a round potion bottle with a cork, seen from the front, on a 16x16 canvas.
- The sprite is at least 14 px tall and its silhouette is left-right symmetric.
- At least 4 brown cork pixels, all in the top 5 rows of the sprite.
- At least 20 red liquid pixels, all in the lower half of the sprite, using all 3 red tones.
- At least 4 glass pixels.""", {**INK, **RED, **BLUE, **BROWN}, potion, (16, 16)),
    Task("sword", "item", f"""Draw a sword that lies diagonally on a 16x16 canvas, with its tip at the top right and its grip at the bottom left.
- There are sprite pixels in the top right 3x3 corner and in the bottom left 3x3 corner.
- The top left 5x5 corner and the bottom right 5x5 corner are empty.
- Steel blade: at least 12 pixels, using at least the darkest and the lightest tone.
- Gold guard: at least 4 pixels. Brown grip: at least 3 pixels. The order from bottom left to top right is grip, guard, blade.""",
         {**INK, **STEEL, **GOLD, **BROWN}, sword, (16, 16)),
    Task("heart", "icon", f"""Draw a heart icon for a health bar on a 16x16 canvas.
- With its outline the heart is exactly 14 px wide and 13 px tall. Its leftmost column is column 1 (counting from 0).
- The silhouette is left-right symmetric. The top row has 2 separate bumps. The bottom row is at most 2 px wide.
- Use all 3 red tones. The lightest tone is a highlight: at least 3 pixels in the left half of the canvas, and more there than in the right half.""",
         {**INK, **RED}, heart, (16, 16)),
    Task("slime", "character", f"""Draw a friendly green slime, seen from the front, on a 24x24 canvas.
- It stands on the bottom row of the canvas, and that row is at least 12 px wide.
- It is wider than tall, at least 12 px tall, and its silhouette is left-right symmetric.
- Two white eyes, one on each side of the middle: exactly 2 separate groups of white pixels (diagonal contact counts as connected), with the same number of pixels, on the same rows. Each has an ink pupil that touches the white directly. Use white for nothing else.
- Use all 3 green tones.""", {**INK, **GREEN, **WHITE}, slime, (24, 24)),
    Task("knight", "character", f"""Draw a small knight, seen from the front, on a 28x28 canvas: steel helmet with a visible face, red tunic, two legs, and a sword held upright on the right side of the image.
- He stands on the bottom row of the canvas, which has exactly 2 separate runs of pixels (the feet). He is at least 22 px tall.
- At least 20 steel, 20 red, 6 skin and 3 gold pixels. On average the skin pixels are higher than the red pixels.
- The blade contains a straight vertical run of at least 6 steel pixels, further right than every skin pixel. Gold is for the sword guard.""",
         {**INK, **STEEL, **RED, **SKIN, **GOLD}, knight, (28, 28)),
    Task("taller", "edit", """Change the guard in the file below: make the red tunic exactly 2 px taller.
- The belt, the legs and everything below stay exactly where they are.
- The head moves up by 2 px and looks the same.
- The tunic keeps its width. The canvas stays 24x24.""",
         {**INK, **STEEL, **RED, **SKIN, **BROWN}, taller, (24, 24), 1, GUARD),
    Task("recolor", "edit", """Change the guard in the file below in two ways and leave every other pixel as it is.
- The tunic becomes green: replace each red tone with the green tone of the same brightness.
- The guard winks: of the eye on the right side of the image, the upper ink pixel becomes the middle skin tone. The lower one stays ink.""",
         {**INK, **STEEL, **GREEN, **SKIN, **BROWN}, recolor, (24, 24), 1, GUARD),
    Task("mushroom", "animation", f"""Draw a walking-mushroom creature with a 4-frame idle animation. Every frame is 16x16.
- A red cap with white spots sits on a skin-coloured stem with a face. The cap is at least 6 rows tall including its outline.
- In frame 1 it is at least 12 px tall and stands on the bottom row of the canvas. At least 20 red, 4 white and 8 skin pixels.
- In frames 2 and 3 the cap is exactly 1 px lower than in frames 1 and 4. The top 5 rows of the cap look the same in both positions.
- The bottom 2 canvas rows are the same in all frames. Frames 1 and 4 are identical, and so are frames 2 and 3.""",
         {**INK, **RED, **WHITE, **SKIN}, mushroom, (16, 16), 4),
]


def describe(task):
    colors = "\n".join(f"- {k}: {', '.join(v)}" for k, v in task.colors.items())
    return f"""{task.text}

Rules for the image:
- Use only these colours (tones go from dark to light):
{colors}
- Every pixel is fully opaque or fully transparent. The background is transparent.
- {OUTLINE}
- {PIECE}"""
