"""One valid Sprita answer per task, to prove that every task can be solved."""
from tasks import GUARD

P = '''palette(ink="#1b1630", steel=["#56658a", "#93a7c6", "#e2edf7"], red=["#7d2140", "#c73b50", "#f2776b"],
  green=["#24483a", "#4f8a4d", "#a5cf6b"], skin=["#b8683f", "#eda675", "#ffd6a8"], gold=["#a8622a", "#f0b541"],
  brown=["#4a2c2a", "#7a4a32"], white="#ffffff", glass=["#3f6f8f", "#a9d8e6"])
keys(k=ink, r=red, w=white, b=brown, g=gold, s=skin, L=red.light, m=red.mid, d=red.dark)
'''
REFS = {
    "potion": P + '''flask = ellipse(12, 9, glass) | cut(rect(12, 5, ink)) | add(ellipse(12, 9, glass))
  | rows("""
  .rrrrrrrrrr.
  .rrrrrrrrrr.
  ..rrrrrrrr..
  """, at=(0, 5)) | joint(n=top)
neck = rect(4, 2, glass) | rect(4, 2, brown, at=(0, -2)) | joint(n=bottom)
potion = flask | attach(neck, n) | outline(ink) | canvas(16, 16)
''',
    "sword": P + '''sword = line((5, 9), (13, 1), steel.light) | line((6, 9), (13, 2), steel.dark)
  | line((3, 8), (7, 12), gold) | line((3, 9), (6, 12), gold) | line((1, 14), (4, 11), brown.light)
  | line((2, 14), (4, 12), brown.dark) | outline(ink) | canvas(16, 16, at=(0, 0))
''',
    "heart": P + '''heart = rows("""
  .mmm....mmm.
  mLLmm..mmmmm
  mLmmmmmmmmmd
  mLmmmmmmmmmd
  mmmmmmmmmmmd
  .mmmmmmmmmd.
  .mmmmmmmmmd.
  ..mmmmmmmd..
  ...mmmmmd...
  ....mmmd....
  .....md.....
  """) | outline(ink) | canvas(16, 16)
''',
    "slime": P + '''eye = rect(3, 3, white) | rect(1, 2, ink, at=(1, 1))
slime = ellipse(20, 26, green) | cut(rect(20, 13, ink), at=(0, 13)) | add(eye, at=(5, 5)) | add(eye, at=(12, 5))
  | outline(ink) | canvas(24, 24, align=bottom)
''',
    "knight": P + '''legs = rect(3, 5, steel) | rect(3, 5, steel, at=(5, 0)) | joint(hip=top)
body = rect(10, 8, red) | joint(hip=bottom, neck=top, hand=(10, 4))
head = ellipse(10, 9, steel) | rect(6, 3, skin, at=(2, 4)) | rect(1, 1, ink, at=(3, 5)) | rect(1, 1, ink, at=(6, 5)) | joint(neck=bottom)
sword = rect(1, 9, steel.light) | rect(3, 1, gold, at=(-1, 9)) | joint(grip=(0, 9))
knight = legs | attach(body, hip) | attach(head, neck) | attach(sword, grip, to=hand) | outline(ink) | canvas(28, 28, align=bottom)
''',
    "taller": GUARD["sprita"].replace("rect(10, 7, red)", "rect(10, 9, red)").replace("at=(0, 6)", "at=(0, 8)"),
    "recolor": GUARD["sprita"].replace('["#7d2140", "#c73b50", "#f2776b"]', '["#24483a", "#4f8a4d", "#a5cf6b"]')
    .replace("rect(1, 2, ink, at=(5, 3))", "rect(1, 1, ink, at=(5, 4))"),
    "mushroom": P + '''stem = rect(8, 6, skin) | rect(1, 2, ink, at=(2, 2)) | rect(1, 2, ink, at=(5, 2)) | joint(n=(3, 0))
cap = ellipse(14, 12, red) | cut(rect(14, 6, ink), at=(0, 6)) | rect(2, 2, white, at=(4, 2)) | rect(2, 2, white, at=(9, 3)) | joint(n=(6, 5))
mush = stem | attach(cap, n) | outline(ink) | canvas(16, 16, align=bottom)
idle = mush | animate(cap=[0, 1, 1, 0], fps=6)
''',
}
