# Sprita: plan

Sprita is a headless pixel art engine for AI agents. An agent sends a short text script and gets back an image plus facts about it. There is no editor, window, display server or graphics card involved.

The approach follows [Sculta](https://github.com/wrong-nebula/sculta), which does the same for 3D models. All code is written from scratch.

- **Status:** step 0 is done. Sprita did **not** pass in [round 1](bench/RESULTS.md) or [round 2](bench/round2/RESULTS.md). By the rule set before round 2, the recommendation is to stop. The real engine is not started.
- **Name:** working title. `sprita` was unregistered on npm and crates.io on 2026-12-28. No trademark check has been done.

## 1. Goals

- An agent can draw, check, fix and export a sprite using text only.
- The same script always produces the same pixels, on every platform.
- Small changes stay small: making a body taller should not mean moving the head by hand.
- Mistakes are caught by the engine and explained with a line number and a fix.
- The language is small enough to teach a model in one prompt.

### Not in the first version

- Sprites larger than 64x64, large scenes and dynamic lighting
- A graphical editor
- Generating images with a diffusion model

## 2. What carries over from Sculta

| Sculta (3D) | Sprita (pixel art) |
|---|---|
| Script language with pipes | Same style, for shapes, tiny grids and joints |
| Rejects models that are not watertight | Rejects sprites that break hard pixel rules |
| Preview from 4 angles | Detail, real size, silhouette, brightness |
| 4 agent tools | The same 4: `eval`, `inspect`, `tx`, `export` |
| One Rust core for every platform | Same |

## 3. The language

Agents are good at naming and structure, and bad at counting pixels. So a script describes parts and how they connect, and the engine works out the coordinates.

```
palette(
  ink   = "#1b1630",
  steel = ["#56658a", "#93a7c6", "#e2edf7"],   # dark to light
  cloth = ["#7d2140", "#c73b50", "#f2776b"],
  moss  = ["#24483a", "#4f8a4d", "#a5cf6b"],
  skin  = ["#b8683f", "#eda675", "#ffd6a8"],
)
keys(k=ink, s=skin, S=skin.dark)

head = ellipse(12, 10, steel)                  # big forms: shapes
  | rows("""
    kkkkkkkk
    kskSSksk
    ssssssss
    .ssssss.
    """, at=(2, 5))                            # small details: a tiny grid
  | joint(neck=bottom, crest=top)

# body, legs and sword are defined the same way

knight = legs
  | attach(body, hip)                          # joints instead of coordinates
  | attach(head, neck)
  | attach(sword, grip, to=hand_r, snap=down)
  | outline(ink)
  | canvas(28, 28, align=bottom)

assert pieces(knight) == 1, "nothing may float"
assert colors(knight) <= 16

moss_knight = knight | swap(cloth=moss)
idle = knight | animate(head=[0, 1, 1, 0], fps=6)
```

### Building blocks

| Group | Operations |
|---|---|
| Colour | `palette`, `keys`, `.dark`, `.light`, `swap` |
| Shapes | `rect`, `ellipse`, `line`, `poly`, `rows` |
| Combining | `add`, `cut`, `mirror`, `flip` |
| Joints | `joint`, `attach` with `to=` and `snap=` |
| Finishing | automatic shading, `outline`, `canvas`, `dither` (step 4) |
| Animation | `animate`, `frames` |
| Tiles (step 4) | `tile`, `repeat`, seeded `scatter` |
| Checks | `assert` with `pieces`, `colors`, `size`, `symmetric` |

### Design rules

- **Familiar syntax.** Function calls and pipes that look like code models already know. Sculta's makers compared this style with a compact custom syntax: 39 against 35 of 48 tasks solved on the first try. That is a small test they ran themselves, so step 3 repeats it for pixel art.
- **Automatic shading.** Each colour is a ramp from dark to light. The engine shades each connected shape within a part, with light from the top left. The direction is fixed in the first version. `.dark` and `.light` override it.
- **No half pixels.** Centring a 5 px part on a 12 px part is an error. The script fixes it by changing a size or adding `snap=`.
- **Safe to run.** Scripts cannot read files, use the network or loop forever. Size and step limits apply.

### Drawing order

A sprite stays a tree of parts until it is drawn. `swap`, `animate`, `outline` and `canvas` are stored as settings and do not change pixels straight away. That is why `swap` and `animate` still work on a sprite that already has an outline and a canvas.

Every frame is redrawn from its parts, always in this order:

1. Apply colour swaps
2. Shade each part on its own, so shading does not flicker when a part moves
3. Place the parts by their joints, including the movement for this frame
4. Draw the outline around the joined result
5. Place it on the canvas

The canvas position is worked out once, from the sprite without movement, and used for every frame. This stops `align=bottom` from making an animation jitter. A frame that then falls outside the canvas is an error.

## 4. Checks

### Hard rules

Breaking one of these undoes the change, and nothing is exported.

- Pixels outside the canvas
- Parts placed on half pixels
- Colours outside the palette, or partly transparent pixels
- Failed `assert` lines
- Tiles that do not repeat cleanly (from step 4)
- Animation frames of different sizes

### Hints

These are matters of taste, so they never block anything and can be silenced for a part.

- Stray single pixels
- Jagged lines and curves
- Weak contrast between neighbouring colours
- Silhouettes that are hard to read

The prototype's stray-pixel check also flagged intentional details such as the eyes. That is why hints must not block.

## 5. What the agent gets back

One short line after every run, plus what changed:

```
OK knight 28x28 colors=12 pieces=1 loose=5
diff: body +20px, head moved up 2
```

Errors name the line and suggest a fix:

```
line 11: unknown name "stel", did you mean "steel"?
line 14: row 2 is 7 wide, row 1 is 8
line 61: "head" has no joint "nek". It has: neck, crest
```

The preview is one image with four views:

1. **Detail:** enlarged, with rulers
2. **Real size:** on dark and light backgrounds
3. **Silhouette:** is the shape readable?
4. **Brightness:** is there enough contrast without colour?

## 6. Agent tools (MCP)

| Tool | Purpose |
|---|---|
| `eval` | Run a script, check it, and optionally render and export in the same call |
| `inspect` | Facts about a sprite, which part and line drew a pixel, hints, extra language topics |
| `tx` | Checkpoint, undo, rollback, reset |
| `export` | Write files or return a preview |

File access is limited to one project folder.

**Size targets:** the language guide stays under 500 tokens, and all tool descriptions together stay under 1,000. Topics such as animation and tiles load only when asked for.

### Command line

```bash
sprita eval knight.sprita --out knight.png --preview preview.png
sprita check knight.sprita
sprita inspect knight.sprita --at 15,13
sprita spec --topic animation
```

## 7. Structure

```
Sprita/
  crates/
    sprita-core/    pixels, palettes, joints, shading, checks, image output
    sprita-lang/    parser, errors, formal grammar, language guide
    sprita-cli/     command line tool
    sprita-mcp/     MCP server
    sprita-wasm/    npm package and browser build
  examples/         sample sprites
  tests/golden/     expected images, compared pixel by pixel
  bench/            tasks and results for steps 0 and 3
  plan.md
```

**Why Rust:** agents get one small program that does not need Node or Python, and the same core compiles to WebAssembly for npm and browsers. Speed is not the reason, since sprites are tiny. Pixel positions and shading use integer maths, so results match on every platform.

### Formats

| Direction | Formats |
|---|---|
| Export | PNG, GIF, sprite sheet with JSON, Aseprite |
| Import | PNG (turned into an editable script), palette files |

## 8. Build order

### Step 0: early benchmark

Tests the main idea with the Python prototype, before any Rust is written.

- [x] Add the prototype to the repository
- [x] 8 tasks: items, characters, icons, edits and one animation
- [x] Compare with plain pixel grids and Python drawing scripts
- [x] 3 models, 3 runs each
- [x] Measure first-try success, success after one repair, and tokens

**Pass mark:** Sprita solves at least as many tasks as the better of the two alternatives, and uses fewer tokens for edits.

**Done when:** the pass mark is met. If it is not, change the language and test again, or stop.

**Result (2026-12-28): not met.** First try: Sprita 57/72, grids 63/72, Python 72/72. Edits took slightly fewer output tokens than Python (594 against 673). Details in [bench/RESULTS.md](bench/RESULTS.md).

**Round 2 (2026-12-28), with a changed language and series of edits: not met.** Sprita and Python solved about the same number of steps (132 and 133 of 135). Sprita used 8% fewer output tokens, which is within chance; at least 15% was required. Details in [bench/round2/RESULTS.md](bench/round2/RESULTS.md).

### Step 1: engine and command line

- [ ] Project setup, tests and automatic builds
- [ ] Parser with line numbers and "did you mean" suggestions
- [ ] Palettes, shapes, `rows`, `add`, `mirror`
- [ ] Joints, `attach`, `snap`
- [ ] Drawing order: shading, joining, outline, canvas
- [ ] `swap` and `animate`
- [ ] Hard rules and `assert`
- [ ] PNG, GIF and the four-view preview

**Done when:** 10 varied sprites render identically on Windows, macOS and Linux.

### Step 2: agent connection

- [ ] MCP server with the 4 tools
- [ ] Undo and checkpoints
- [ ] Change summary after each run
- [ ] Hints, with a way to silence them
- [ ] Language guide and topics

**Done when:** an agent that has only seen the guide can draw a sprite, find a mistake and fix it.

### Step 3: benchmark

- [ ] 20 tasks: items, characters, icons, edits and animations
- [ ] Compare with plain pixel grids and Python drawing scripts
- [ ] Compare the pipe syntax with a compact syntax
- [ ] Several models, several runs each
- [ ] Measure first-try success, tokens, size of edits and blind preference

**Done when:** the results show which parts of the language cause mistakes, and those are fixed. The core syntax may still change until here, but not afterwards. Step 4 may add new operations, but not change existing ones.

### Step 4: game features

- [ ] Tilesets with edge checks
- [ ] Sprite sheets with JSON
- [ ] Aseprite export
- [ ] PNG import
- [ ] `dither`, `scatter`, `repeat`
- [ ] Benchmark tasks for tiles

### Step 5: release

- [ ] npm package and ready-made programs for Windows, macOS and Linux
- [ ] Browser playground
- [ ] Agent skill, examples and documentation

## 9. Risks

| Risk | Answer |
|---|---|
| Agents may not draw better with Sprita than with pixel grids or Python | Step 0 tests this before the engine is built |
| Correct is not the same as beautiful. No check can measure whether a sprite looks good. | Four-view preview, plus blind comparisons in step 3 |
| No model has seen the language before | Familiar syntax, short guide, helpful errors |
| Agents ignore noisy hints | Few hints, silenced per part, never blocking |
| Sculta is MIT since 2026-12-28, but earlier versions were GPL-3.0 | Write everything new. If code is ever reused, take it only from the MIT version and keep its copyright and licence notice |
| Too many features too early | Nothing from step 4 before the step 3 benchmark is done |

## 10. What the prototype showed

**Tested**

- A 28x28 knight from a 72-line script, including a colour variant and a 4-frame idle animation
- The pipe syntax gives exactly the same pixels as an earlier compact syntax
- Making the body 2 px taller changed 3 lines, and all attached parts followed (tested in the earlier syntax)
- Moving the head in the animation moves the plume attached to it
- Errors for wrong names, uneven rows, half pixels and a canvas that is too small

**Not tested yet**

- Other kinds of sprites, tiles and imports
- How well models other than the one that designed the language can use it
- A failing `assert`, for example when a part floats
- `cut`, `mirror`, `flip`, `line`, `poly`, `dither` and everything planned for step 4

## 11. Decisions

**Made**

- Licence: Apache 2.0
- File extension: `.sprita`
- Light direction: fixed at top left for now

**Still open**

- [ ] Final name
- [ ] What a part name means in `animate` when the part is attached twice, such as two arms
- [ ] Whether `.` in `rows` keeps or erases the pixel below
