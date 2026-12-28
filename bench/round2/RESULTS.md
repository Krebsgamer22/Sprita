# Step 0, round 2 results (2026-12-28)

**Sprita did not pass.** With a better language and guide it is now about as good as Python for changing sprites, but not clearly better. The rules were set in [README.md](README.md) before the full run.

| Rule | Result | Met |
|---|---|---|
| 1. Solves at least as many steps as the better alternative | First try: Sprita 129, Python 124 of 135. After one repair: Sprita 132, Python 133 | unclear |
| 2. At least 15% fewer output tokens per step, 95% range below 1 | 8% fewer than Python (1,343 against 1,458), range 24% fewer to 15% more. 87% fewer than the grid | no |
| 3. Fewer output tokens than Python with at least 2 of 3 models | Yes with Haiku and Sonnet, no with Opus | yes |

The rule agreed for this case is to stop.

## What we learned

- **The new guide works.** All starting files in Sprita were built from joined parts. In round 1, 43 of 54 new sprites used no joints.
- **Sprita files are shorter, but models do not think less.** A Sprita file is about 40% of the size of the Python file. Counting input too, a step took 26% fewer tokens (4,509 against 6,085). This did not count towards the pass mark.
- **Python's first-try result is slightly too low.** Six Python answers, all from Sonnet, failed only because the model wrote a stray `====` line in the benchmark's own edit format. That cost Python 4 first tries and 2 steps after repair. Without it, the first-try results would be about equal and Python would be slightly ahead after repair.
- **The half-pixel rule causes mistakes.** All 3 steps Sprita never solved were the same one: making the crab's body 1 px taller. Parts joined at the centre then sat on half pixels, and Haiku could not resolve it.
- **Plain grids do not work for larger characters:** 97 of 130 steps solved, with 8 times the output tokens.
- **Drawing the round 1 knight:** Sprita solved 6/9 on the first try and 9/9 after a repair (round 1: 5/9 and 6/9). Python solved 9/9 straight away.

## Limits

- One of 81 series is missing (grid, Haiku, walker, run 2), because the run was stopped just before the end. All Sprita and Python series are complete.
- The pilot found mistakes in the benchmark, fixed before the full run: missing colour values, a too strict edit format and a crash on some Python errors. One Sprita error message was also improved.
- Opus wrote all starting files. Files written by weaker models may be harder to change.
- Only Claude models were tested. The checks do not measure beauty.

# Full report

### Edit series

| Approach | First try | After one repair | Output tokens | of which answer | Input tokens | Input + output |
|---|---|---|---|---|---|---|
| sprita | 129/135 | 132/135 | 1343 | 301 | 3167 | 4509 |
| grid | 86/130 | 97/130 | 10675 | 1445 | 2899 | 13574 |
| python | 124/135 | 133/135 | 1458 | 439 | 4627 | 6085 |

| Output tokens, Sprita divided by | Ratio | 95% range |
|---|---|---|
| grid | 0.13 | 0.10 to 0.17 |
| python | 0.92 | 0.76 to 1.15 |

Cells: solved on the first try, solved after one repair, average output tokens.

| Model | sprita | grid | python |
|---|---|---|---|
| claude-haiku-5-5 | 41/45, 42/45, 2628 | 15/40, 17/40, 27538 | 39/45, 45/45, 2973 |
| claude-opus-5-6 | 44/45, 45/45, 660 | 44/45, 45/45, 2561 | 44/45, 45/45, 597 |
| claude-sonnet-5-6 | 44/45, 45/45, 740 | 27/45, 35/45, 4548 | 41/45, 43/45, 803 |

| Step | sprita | grid | python |
|---|---|---|---|
| grow: tall | 9/9, 9/9, 614 | 5/9, 6/9, 14216 | 9/9, 9/9, 651 |
| grow: green | 9/9, 9/9, 338 | 6/9, 7/9, 2983 | 9/9, 9/9, 313 |
| grow: axe | 8/9, 9/9, 2271 | 5/9, 5/9, 12663 | 9/9, 9/9, 1639 |
| grow: shield | 9/9, 9/9, 409 | 5/9, 7/9, 12546 | 9/9, 9/9, 283 |
| grow: idle | 9/9, 9/9, 1222 | 4/9, 5/9, 20187 | 9/9, 9/9, 627 |
| variants: variants | 9/9, 9/9, 1556 | 5/9, 7/9, 8000 | 9/9, 9/9, 1126 |
| variants: legs | 9/9, 9/9, 1275 | 8/9, 8/9, 5891 | 9/9, 9/9, 599 |
| variants: armed | 8/9, 9/9, 2833 | 7/9, 7/9, 19792 | 4/9, 7/9, 3425 |
| variants: beard | 9/9, 9/9, 361 | 9/9, 9/9, 2004 | 8/9, 9/9, 1076 |
| variants: crown | 9/9, 9/9, 1331 | 4/9, 6/9, 3993 | 9/9, 9/9, 1617 |
| walker: wide | 9/9, 9/9, 1536 | 5/8, 6/8, 14934 | 8/9, 9/9, 2534 |
| walker: walk | 9/9, 9/9, 1517 | 5/8, 6/8, 18505 | 8/9, 9/9, 1422 |
| walker: eye | 9/9, 9/9, 431 | 8/8, 8/8, 977 | 9/9, 9/9, 365 |
| walker: cannon | 8/9, 9/9, 2309 | 6/8, 6/8, 11646 | 9/9, 9/9, 2389 |
| walker: high | 6/9, 6/9, 2138 | 4/8, 4/8, 10672 | 6/9, 9/9, 3799 |

Problems, sprita (9):

- 1x axe: 6 pixels are wrong, for example (x=30, y=15) is #93a7c6, expected #e2edf7; (x=31, y=15) is #e2edf7, expected #93a7c6; (x=32, y=15) is #56658a, expected #e2edf7; (x=30, y=
- 1x armed: image 4: 4 pixels are wrong, for example (x=31, y=14) is #56658a, expected #93a7c6; (x=31, y=15) is #56658a, expected #93a7c6; (x=31, y=16) is #56658a, expected #93a7c6; 
- 1x high: line 85: "rod" would sit on half a pixel (horizontally). Add snap=left or snap=right, or change a size by 1
- 1x high: line 87: "eye" would sit on half a pixel in both directions. Use a joint at a pixel such as (3, 4) on both parts, or change its width and height by 1
- 1x high: line 67: "rod" would sit on half a pixel (horizontally). Add snap=left or snap=right, or change a size by 1
- 1x high: line 69: "eye" would sit on half a pixel in both directions. Use a joint at a pixel such as (3, 4) on both parts, or change its width and height by 1
- 1x cannon: line 62: expected "," but found "("
- 1x high: line 81: "eye" would sit on half a pixel in both directions. Use a joint at a pixel such as (3, 4) on both parts, or change its width and height by 1
- 1x high: line 83: "rod" would sit on half a pixel (horizontally). Add snap=left or snap=right, or change a size by 1

Problems, grid (88):

- 4x variants: line 92: this row is 37 wide, the first row is 36
- 3x high: line 32: this row is 45 wide, the first row is 44
- 3x idle: image 4: size is 36x43, expected 36x42
- 2x crown: image 3: 26 pixels are wrong, for example (x=12, y=5) is #b8683f, expected #f0b541; (x=13, y=6) is #b8683f, expected #f0b541; (x=12, y=7) is #b8683f, expected #f0b541; (x
- 2x shield: size is 36x43, expected 36x42
- 2x tall: 86 pixels are wrong, for example (x=2, y=22) is #4f74c4, expected #f0b541; (x=23, y=24) is #93a7c6, expected #eda675; (x=0, y=26) is #1b1630, expected transparent; (x=0, 
- 2x green: line 40: this row is 35 wide, the first row is 36
- 2x wide: line 32: this row is 45 wide, the first row is 44
- 2x walk: line 38: this row is 45 wide, the first row is 44
- 2x wide: line 31: this row is 45 wide, the first row is 44
- 1x variants: image 2: 1 pixels are wrong, for example (x=21, y=28) is #1b1630, expected #24483a
- 1x green: line 44: this row is 37 wide, the first row is 36

Problems, python (22):

- 2x high: image 1: 112 pixels are wrong, for example (x=11, y=15) is transparent, expected #1b1630; (x=15, y=16) is #1b1630, expected #e2edf7; (x=16, y=17) is #e2edf7, expected #93
- 2x high: image 2: 110 pixels are wrong, for example (x=12, y=15) is transparent, expected #1b1630; (x=17, y=16) is #1b1630, expected #e2edf7; (x=18, y=17) is #e2edf7, expected #93
- 2x high: image 3: 110 pixels are wrong, for example (x=11, y=15) is transparent, expected #1b1630; (x=15, y=16) is #1b1630, expected #e2edf7; (x=18, y=17) is #e2edf7, expected #93
- 2x high: image 4: 111 pixels are wrong, for example (x=11, y=15) is transparent, expected #1b1630; (x=16, y=16) is #1b1630, expected #e2edf7; (x=17, y=17) is #e2edf7, expected #93
- 1x armed: line 72: invalid syntax
- 1x armed: image 4: 2 pixels are wrong, for example (x=32, y=15) is #56658a, expected #e2edf7; (x=32, y=16) is #56658a, expected #e2edf7
- 1x armed: line 118: invalid syntax
- 1x armed: line 119: invalid syntax
- 1x armed: image 4: 2 pixels are wrong, for example (x=30, y=15) is #93a7c6, expected #e2edf7; (x=30, y=16) is #93a7c6, expected #e2edf7
- 1x armed: line 80: invalid syntax
- 1x armed: line 79: invalid syntax
- 1x beard: line 41: invalid syntax

### Drawing the round 1 knight again

| Approach | First try | After one repair | Output tokens | of which answer | Input tokens | Input + output |
|---|---|---|---|---|---|---|
| sprita | 6/9 | 9/9 | 9384 | 813 | 2236 | 11619 |
| grid | 6/9 | 8/9 | 12046 | 613 | 996 | 13042 |
| python | 9/9 | 9/9 | 11649 | 1342 | 678 | 12327 |

Cells: solved on the first try, solved after one repair, average output tokens.

| Model | sprita | grid | python |
|---|---|---|---|
| claude-haiku-5-5 | 2/3, 3/3, 21118 | 2/3, 2/3, 28861 | 3/3, 3/3, 29058 |
| claude-opus-5-6 | 3/3, 3/3, 4020 | 2/3, 3/3, 3124 | 3/3, 3/3, 3456 |
| claude-sonnet-5-6 | 1/3, 3/3, 3013 | 2/3, 3/3, 4152 | 3/3, 3/3, 2434 |

| Step | sprita | grid | python |
|---|---|---|---|
| create: knight | 6/9, 9/9, 9384 | 6/9, 8/9, 12046 | 9/9, 9/9, 11649 |

Problems, sprita (3):

- 1x knight: the longest vertical steel run right of the face is 0 px, the blade needs at least 6
- 1x knight: line 4: the sprite is 18x26 with outline and does not fit the 28x28 canvas: 1 px at the bottom. Move the first part with at=(x, y), or use canvas(w, h, align=bottom)
- 1x knight: line 75: "legs" has no joint "top". It has: hip, neck, arm_l, arm_r

Problems, grid (5):

- 1x knight: 1 pixels break the outline rule, for example (x, y) = (24, 16)
- 1x knight: 1 pixels break the outline rule, for example (x, y) = (15, 13)
- 1x knight: the longest vertical steel run right of the face is 0 px, the blade needs at least 6
- 1x knight: line 16: this row is 27 wide, the first row is 28
- 1x knight: the image must be 28x28, but it is 28x27

