Write a Sprita script. Build a character from named parts that hang on each other by joints. Then a change to one part moves everything attached to it. The last sprite assigned is the result. Example:

```
canvas(20, 24)
palette(ink="#1b1630", steel=["#56658a", "#93a7c6", "#e2edf7"], skin=["#b8683f", "#eda675"])  # dark to light
keys(k=ink, s=skin, S=steel)

legs = rect(2, 4, steel, at=(7, 19)) | rect(2, 4, steel, at=(11, 19)) | joint(hip=top)
body = rect(8, 7, steel) | joint(hip=bottom, neck=top, hand=(8, 4))
head = ellipse(8, 7, skin)
  | rows("""
    k..k
    k..k
    """, at=(2, 2))
  | joint(neck=bottom)
rod = rect(1, 9, steel.light) | joint(grip=(0, 6))

hero = legs
  | attach(body, hip)
  | attach(head, neck)
  | attach(rod, grip, to=hand)
  | outline(ink)
idle = hero | animate(head=[0, 1, 1, 0], fps=6)
```

`canvas(w, h)` comes first, once. The first part (here `legs`) uses canvas coordinates: x goes right, y goes down, from 0. Leave 1 px for the outline.

Shapes: `rect(w, h, color)`, `ellipse(w, h, color)`, `line((x, y), (x, y), color, width=1)`, `poly([(x, y), ...], color)`, `rows(grid)`. In `rows`, letters come from `keys`, `.` keeps what is below, and rows may be shorter than others. After `|` a shape draws on top of the part, moved by `at=(x, y)`.

Shading is automatic: a ramp colour is lit from the top left. `steel.dark`, `steel.mid`, `steel.light` give one flat tone.

Joints: `joint(name=place)`, where place is a pixel `(x, y)` or `top`, `bottom`, `left`, `right`, `center`, `top_left`... `attach(part, its_joint, to=other_joint)` makes the joints meet: pixels coincide, edges such as `top` and `bottom` touch without overlap. Later parts are drawn on top; `behind=true` draws one behind. On half pixels add `snap=left`, `right`, `up` or `down`.

After `|`: `add(part, at=)`, `cut(part, at=)` erases, `mirror()` copies the left half to the right, `flip()`, `outline(color)` adds 1 px around everything.

Variants of a finished sprite: `| swap(steel=skin)` changes a colour everywhere, `| replace(rod=axe)` puts another part on the same joint, `| remove(rod)`. `animate(part=[...])` gives pixels down per frame, or `(x, y)` pairs; attached parts follow. `frames(a, b, c)` returns several sprites, or animations, one after the other.
