"""Round 2: series of edits on two larger characters.

The expected image after each step comes from a reference script with switches, one per
step. A failed step is undone, so later steps are judged from the state without it.
"""
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).parents[1]), str(pathlib.Path(__file__).parents[2] / "prototype")]
import sprita2  # noqa: E402

COLORS = {
    "ink": ["#1b1630"], "steel": ["#56658a", "#93a7c6", "#e2edf7"], "red": ["#7d2140", "#c73b50", "#f2776b"],
    "green": ["#24483a", "#4f8a4d", "#a5cf6b"], "blue": ["#2b3f7a", "#4f74c4", "#9cc0f0"],
    "skin": ["#b8683f", "#eda675", "#ffd6a8"], "gold": ["#a8622a", "#f0b541"], "brown": ["#4a2c2a", "#7a4a32"],
}
LETTERS = dict(k="ink", a="steel.dark", b="steel.mid", c="steel.light", r="red.dark", s="red.mid", t="red.light",
               d="green.dark", e="green.mid", f="green.light", x="blue.dark", y="blue.mid", z="blue.light",
               i="skin.dark", j="skin.mid", l="skin.light", g="gold.dark", h="gold.light", m="brown.dark", n="brown.light")
HEAD = "palette(" + ", ".join(f"{k}={v!r}".replace("'", '"') for k, v in COLORS.items()) + ")\nkeys(" + \
       ", ".join(f"{k}={v}" for k, v in LETTERS.items()) + ")\n"

AXE = """.aa.....
.abbccb.
.abbccbc
.abbccbc
.abbccb.
.nn.....
.nn.....
.nn.....
.nn.....
.nn.....
.nn.....
.mm.....
.mm....."""
CROWN = """h..hh..h
hh.hh.hh
hhhhhhhh
gggggggg"""
CANNON = """.aa..aa.
.bb..bb.
.bb..bb.
.bbccbb.
.abccba.
..aaaa.."""


def rows(grid, at="(0, 0)"):
    return f'rows("""\n{grid}\n""", at={at})'


def knight(on):
    """The knight, as Sprita source. `on` holds the switches of all accepted steps."""
    tall, legs = 2 * ("tall" in on), 2 * ("legs" in on)
    face = "jkjjkj\njkjjkj\n" + ("nnnnnn" if "beard" in on else "jjiijj")
    cloth = "green" if "green" in on else "red"
    src = f"""legs = rect(4, {5 + legs}, steel, at=(11, {31 - legs})) | rect(4, {5 + legs}, steel, at=(17, {31 - legs}))
  | rect(4, 3, brown.dark, at=(11, 36)) | rect(4, 3, brown.dark, at=(17, 36)) | joint(hip=top)
belt = rect(12, 2, brown.light) | rect(2, 2, gold.light, at=(5, 0)) | joint(hip=bottom, waist=top)
tunic = rect(12, {10 + tall}, {cloth}) | joint(waist=bottom, neck=top, l=(0, 1), r=(11, 1))
arm = rect(3, 6, steel) | rect(3, 2, skin.mid, at=(0, 6))
arm_l = arm | joint(l=(3, 0), hold=(-1, 1))
arm_r = arm | joint(r=(-1, 0), grip=(3, 6))
head = {rows(chr(10).join(["..cccccb..", ".ccbbbbba.", "ccbbbbbbaa", "cbbbbbbbba"] + ["cb" + f + "ba" for f in face.split()] + [".bbbbbbba."]))} | joint(neck=bottom, crest=top)
plume = rows(\"\"\"
.tts
ttsr
tssr
\"\"\") | joint(crest=bottom)
crown = {rows(CROWN)} | joint(crest=bottom)
shield = {rows(chr(10).join(["zzzzzz", "zyhhyx", "zyhhyx", "zhhhhx", "zyhhyx", "zyhhyx", "zyyyyx", ".zyyx.", "..xx.."]))} | joint(hold=(5, 0))
sword = {rows(chr(10).join([".cb."] * 11 + ["hhhg", ".mm.", ".mm."]))} | joint(grip=(0, 12))
axe = {rows(AXE)} | joint(grip=(0, 11))
k = legs | attach(belt, hip) | attach(tunic, waist) | attach(arm_l, l) | attach(arm_r, r) | attach(head, neck)
  | attach(plume, crest) | attach(shield, hold, to=arm_l.hold) | attach(sword, grip, to=arm_r.grip) | outline(ink)
"""
    if "axe" in on:
        src += "k = k | replace(sword=axe)\n"
    if "shield" in on:
        src += "k = k | animate(shield=[2])\n"
    if "idle" in on:
        d = 2 * ("shield" in on)
        src += f"k = k | animate(head=[0, 1, 1, 0], shield=[{d}, {d}, {d}, {d}])\n"
    if "variants" in on or "armed" in on:
        parts = ["k"]
        if "variants" in on:
            src += "v2 = k | swap(red=green)\nv3 = k | " + ("replace(plume=crown)" if "crown" in on else "remove(plume)") + "\n"
            parts += ["v2", "v3"]
        if "armed" in on:
            src += "v4 = k | replace(sword=axe) | remove(shield)\n"
            parts.append("v4")
        src += f"out = frames({', '.join(parts)})\n"
    return "canvas(36, 42)\n" + HEAD + src


def crab(on):
    """A walking robot crab."""
    wide, high = 2 * ("wide" in on), "high" in on
    w = 18 + 2 * wide
    eye = "eeffee\nefkkfe\neekkee\ndeeeed" if "eye" in on else "ssttss\nstkkts\nsskkss\nrssssr"
    src = f"""body = rect({w}, {8 + high}, steel, at=({13 - wide}, {17 - high})) | {rows(eye, f"(19, {19 - high})")}
  | joint(ant={"(21, %d)" % (16 - high)}, cl=({12 - wide}, {22 - high}), cr=({31 + wide}, {22 - high}),
          a=({14 - wide}, 25), b=(17, 25), c=(25, 25), d=({28 + wide}, 25))
leg = {rows("bb" + chr(10) + "bb" + chr(10) + "ba" + chr(10) + "nn" + chr(10) + "mm")}
leg1 = leg | joint(a=(0, 0))
leg2 = leg | joint(b=(0, 0))
leg3 = leg | joint(c=(0, 0))
leg4 = leg | joint(d=(0, 0))
antenna = {rows("hh" + chr(10) + "hg" + chr(10) + "aa" + chr(10) + "aa" + chr(10) + "aa")} | joint(ant=(0, 4))
claw = {rows("yy..yy" + chr(10) + "yy..yx" + chr(10) + "yyyyxx" + chr(10) + ".yyxx." + chr(10) + ".bbbb.")}
claw_l = claw | joint(cl=(4, 4))
claw_r = claw | joint(cr=(1, 4))
cannon = {rows(CANNON)} | joint(cr=(1, 5))
c = body | attach(leg1, a) | attach(leg2, b) | attach(leg3, c) | attach(leg4, d) | attach(antenna, ant)
  | attach(claw_l, cl) | attach(claw_r, cr) | outline(ink)
"""
    if "cannon" in on:
        src += "c = c | replace(claw_r=cannon)\n"
    if "walk" in on:
        src += "c = c | animate(claw_l=[0, -1, 0, 0], claw_r=[0, 0, 0, -1], antenna=[0, 0, 1, 0])\n"
    return "canvas(44, 32)\n" + HEAD + src


BUILD = {"knight": knight, "crab": crab}
PARTS = {
    "knight": """A knight on a 36x42 canvas, seen from the front. Left and right mean left and right in the image. From bottom to top:
- two legs (steel) with boots (darkest brown)
- a belt (lighter brown) with a gold buckle
- a tunic (red, one shaded rectangle)
- two arms (steel) with hands (skin) at the sides of the tunic
- a head: helmet (steel) with a face (skin, with ink eyes); on top of it a red plume
- a shield (blue with a gold cross) next to the left arm
- a sword (steel blade, gold guard, brown grip) next to the right hand""",
    "crab": """A robot crab on a 44x32 canvas, seen from the front. Left and right mean left and right in the image:
- a body (steel, one shaded rectangle) with an eye panel (red with an ink pupil) on it
- four legs (steel with brown feet) under the body: leg 1 to leg 4 from left to right
- an antenna (steel rod with a gold ball) on top of the body
- a claw (blue with a steel wrist) on the left side and one on the right side of the body""",
}


def legend(grid):
    used = sorted({c for c in grid if c in LETTERS})
    tones = {"dark": 0, "mid": 1, "light": -1}
    hexes = {c: COLORS[LETTERS[c].split(".")[0]][tones.get(LETTERS[c].partition(".")[2], 0)] for c in used}
    return "```\n" + grid + "\n```\n(" + ", ".join(f"{c} = {h}" for c, h in hexes.items()) + ", . = transparent)"


GREENS = "The green tones are, from dark to light: " + ", ".join(COLORS["green"]) + "."
ALL = "This applies to every image in the file."
# id, text, switch, switch that must already be on
SERIES = {
    "grow": ("knight", [
        ("tall", "Make the tunic 2 px taller by inserting 2 copies of its 5th row. The belt and legs stay where they are. Everything above and beside the tunic (arms, hands, shield, sword, head, plume) moves up by 2 px."),
        ("green", f"Change the tunic from red to green, each tone to the green tone of the same brightness. The plume stays red. {GREENS}"),
        ("axe", f"Replace the sword with this axe. Its column 0 goes in the same canvas column as column 0 of the sword's guard (the leftmost gold guard pixel), and its bottom row goes in the same row as the bottom of the sword's grip.\n{legend(AXE)}"),
        ("shield", "Move the shield down by 2 px. Nothing else moves."),
        ("idle", "Turn it into a 4-frame idle animation: in frames 2 and 3 the head with everything on it is 1 px lower and covers what is under it. Frames 1 and 4 are the current image."),
    ]),
    "variants": ("knight", [
        ("variants", f"Make the file produce 3 images: image 1 is the current knight, image 2 has the tunic and the plume in green instead of red (each tone to the green tone of the same brightness), image 3 is the current knight without the plume. {GREENS}"),
        ("legs", f"Make both legs 2 px longer by inserting 2 copies of the 3rd steel row. The boots stay where they are and everything above the legs moves up by 2 px. {ALL}"),
        ("armed", f"Add one more image at the end: the knight of image 1, without the shield and with this axe instead of the sword. Column 0 of the axe goes in the same canvas column as column 0 of the sword's guard (the leftmost gold guard pixel), and its bottom row goes in the same row as the bottom of the sword's grip.\n{legend(AXE)}"),
        ("beard", f"Give the knight a beard: the lowest row of the face (6 skin pixels, below the eyes) becomes the lighter brown. {ALL}"),
        ("crown", f"Image 3, the knight without a plume, gets this crown. It sits on top of the helmet, touching it, and is centred on the helmet.\n{legend(CROWN)}", "variants"),
    ]),
    "walker": ("crab", [
        ("wide", "Make the body 4 px wider: insert 2 copies of its 2nd column on the left side and 2 copies of its 2nd to last column on the right side. The eye panel, the antenna, leg 2 and leg 3 stay where they are. The left claw and leg 1 move left by 2 px, the right claw and leg 4 move right by 2 px."),
        ("walk", "Turn it into a 4-frame animation. Frame 1 is the current image. In frame 2 only the left claw with its wrist is 1 px higher. In frame 3 only the antenna is 1 px lower and covers what is under it. In frame 4 only the right claw with its wrist is 1 px higher."),
        ("eye", f"Change the eye panel from red to green, each tone to the green tone of the same brightness. {GREENS} {ALL}"),
        ("cannon", f"Replace the right claw with its wrist by this cannon. The lowest row of the cannon goes in the row where the wrist was, with its column 0 in the same canvas column as column 0 of the claw (its leftmost pixel). If there is an animation, the cannon moves as the claw did. {ALL}\n{legend(CANNON)}"),
        ("high", f"Make the body 1 px taller by inserting a copy of its 2nd row. The legs stay where they are. The eye panel, the antenna and both arms (claws or cannon) move up by 1 px. {ALL}"),
    ]),
}


def expected(char, on):
    return sprita2.run(BUILD[char](on)).frames


def compare(got, want):
    """Problems, in the same words for every approach."""
    if len(got) != len(want):
        return [f"expected {len(want)} image(s), got {len(got)}"]
    out = []
    for i, (g, w) in enumerate(zip(got, want), 1):
        tag = f"image {i}: " if len(want) > 1 else ""
        if (len(g[0]), len(g)) != (len(w[0]), len(w)):
            out.append(f"{tag}size is {len(g[0])}x{len(g)}, expected {len(w[0])}x{len(w)}")
            continue
        bad = [(x, y) for y, r in enumerate(w) for x, c in enumerate(r) if g[y][x] != c]
        if bad:
            show = bad[:: max(1, len(bad) // 5)][:5]
            out.append(f"{tag}{len(bad)} pixels are wrong, for example " + "; ".join(
                f"(x={x}, y={y}) is {g[y][x] or 'transparent'}, expected {w[y][x] or 'transparent'}" for x, y in show))
    return out


RULES = """Rules for every image:
- All pixels that the request does not mention stay as they are, apart from the outline.
- The outline is redrawn after the change: every transparent pixel directly above, below, left or right of a part becomes ink (#1b1630), and there is no other ink around the sprite.
- The canvas size stays the same."""
