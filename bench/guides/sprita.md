Write a Sprita script. The last sprite assigned is the result. Example:

```
palette(ink="#1b1630", steel=["#56658a", "#93a7c6", "#e2edf7"], skin=["#b8683f", "#eda675"])  # ramps go dark to light
keys(k=ink, s=skin)
body = rect(8, 6, steel) | joint(neck=top, hand=(7, 3))
head = ellipse(8, 7, skin)
  | rows("""
    k..k
    k..k
    """, at=(2, 2))
  | joint(neck=bottom)
rod = rect(1, 9, steel.light) | joint(grip=(0, 6))
hero = body
  | attach(head, neck)
  | attach(rod, grip, to=hand)
  | outline(ink)
  | canvas(20, 24, align=bottom)
idle = hero | animate(head=[0, 1, 1, 0], fps=6)
```

Shapes: `rect(w, h, color)`, `ellipse(w, h, color)`, `line((x, y), (x, y), color, width=1)`, `poly([(x, y), ...], color)`, `rows(grid)`. In `rows`, letters come from `keys` and `.` keeps what is below. After `|` a shape draws on top of the part; `at=(x, y)` moves it. x goes right, y goes down, from 0.

Shading is automatic: a ramp colour is lit from the top left. `steel.dark`, `steel.mid`, `steel.light` give one flat tone.

After `|`: `add(part, at=)`, `cut(part, at=)` erases, `mirror()` copies the left half to the right, `flip()`, `swap(old=new)` recolours, `outline(color)` adds 1 px around the whole sprite, `canvas(w, h, align=center)` or `canvas(w, h, at=(x, y))`.

Joints: `joint(name=place)`, where place is a pixel `(x, y)` or `top`, `bottom`, `left`, `right`, `center`, `top_left`... `attach(part, its_joint, to=other_joint)` puts the part on top so the joints meet; `top` and `bottom` touch without overlap. Half pixels are an error: add `snap=left`, `right`, `up` or `down`.

`animate(part=[...])` gives pixels down per frame, or `(x, y)` pairs. Attached parts follow. Finish with outline and canvas once, on the whole sprite.
