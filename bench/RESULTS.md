# Step 0 results (2026-12-28)

**Sprita did not meet the pass mark.** The rules were set in [README.md](README.md) before the run.

| Rule | Result | Met |
|---|---|---|
| Solves at least as many tasks as the better alternative, first try | Sprita 57/72, grid 63/72, Python 72/72 | no |
| The same after one repair | Sprita 64/72, grid 68/72, Python 72/72 | no |
| Fewer output tokens for edits | Sprita 594, Python 673, grid 981 | yes, narrowly |

216 answers: 8 tasks, 3 approaches, 3 models, 3 runs. The final image of every answer (first frame only for animations) is in [results/full.png](results/full.png); a red line marks an answer that still failed after the repair.

## What we learned

- **Models ignored the main idea.** 51 of 54 new Sprita sprites were drawn only with `rows` grids, and 43 of 54 did not use joints. Sprita was mostly used as a pixel grid with extra rules.
- **Python set a high bar.** It never failed. In the answers we read, models placed short strips of pixels or boxes at coordinates and let a small loop draw the outline, so no full-width rows had to be counted.
- **Edits are where Sprita helps, but not for every model.** All approaches solved all edits. Sprita used fewer tokens than Python with Haiku (1,140 against 1,391) and Sonnet (338 against 427), but more with Opus (305 against 200). The gain comes from making the tunic taller (510 against 667); recolouring was equal (679 against 678). With input included, Sprita used the most tokens of all three, because its guide is longer.
- **One prototype choice cost 7 of the 15 first-try failures.** Without `canvas`, empty margins around a grid are cropped, so the image had the wrong size. The guide did not say so. Counting those 7 as solved gives 64/72 on the first try: level with the grid, still behind Python. This check was made afterwards and does not change the result.

## Limits

- The prototype was rebuilt from plan.md, so it can differ from the original one.
- Python solved everything, so these tasks cannot show Sprita beating it, only matching it. A new round needs harder tasks, above all longer series of edits.
- Checks cover the stated rules, not beauty. Only Claude models were tested, and one author made the language, guide and tasks.

## If the language is changed and tested again

1. `rows` accepts rows of different lengths, and margins are kept.
2. Set the canvas size at the start of the script, so that forgetting it is impossible.
3. The guide shows how to build a whole character from shapes and joints, not mainly a list of operations.
4. Harder tasks: several edits in a row on a larger character with many attached parts, and variants of one sprite.

# Full report

### Overall

| Approach | First try | 95% range | After one repair | 95% range |
|---|---|---|---|---|
| sprita | 57/72 | 68-87% | 64/72 | 80-94% |
| grid | 63/72 | 78-93% | 68/72 | 87-98% |
| python | 72/72 | 95-100% | 72/72 | 95-100% |

### Average tokens per task, including the repair

| Tasks | Approach | Output | of which answer | Input | Input + output |
|---|---|---|---|---|---|
| edits | sprita | 594 | 168 | 1605 | 2199 |
| edits | grid | 981 | 285 | 887 | 1868 |
| edits | python | 673 | 295 | 1410 | 2083 |
| new sprites | sprita | 7761 | 489 | 1704 | 9465 |
| new sprites | grid | 7355 | 439 | 711 | 8066 |
| new sprites | python | 4728 | 761 | 624 | 5352 |

### By model (first try, after repair, output tokens)

| model | sprita | grid | python |
|---|---|---|---|
| claude-haiku-5-5 | 19/24, 21/24, 13947 | 19/24, 20/24, 14092 | 24/24, 24/24, 8263 |
| claude-opus-5-6 | 23/24, 24/24, 1838 | 23/24, 24/24, 1514 | 24/24, 24/24, 1595 |
| claude-sonnet-5-6 | 15/24, 19/24, 2124 | 21/24, 24/24, 1678 | 24/24, 24/24, 1284 |

### By task (first try, after repair, output tokens)

| task | sprita | grid | python |
|---|---|---|---|
| potion | 6/9, 8/9, 6261 | 8/9, 8/9, 5925 | 9/9, 9/9, 2858 |
| sword | 7/9, 7/9, 10156 | 9/9, 9/9, 8112 | 9/9, 9/9, 7304 |
| heart | 6/9, 8/9, 5636 | 9/9, 9/9, 5027 | 9/9, 9/9, 2372 |
| slime | 7/9, 8/9, 5199 | 7/9, 8/9, 4824 | 9/9, 9/9, 3054 |
| knight | 5/9, 6/9, 13127 | 4/9, 7/9, 14512 | 9/9, 9/9, 7141 |
| taller | 9/9, 9/9, 510 | 9/9, 9/9, 1153 | 9/9, 9/9, 667 |
| recolor | 9/9, 9/9, 679 | 9/9, 9/9, 810 | 9/9, 9/9, 678 |
| mushroom | 8/9, 9/9, 6189 | 8/9, 9/9, 5729 | 9/9, 9/9, 5636 |

### How new Sprita sprites are built (final answers)

| Model | Sprites | Use joints | Use shapes | Only rows grids |
|---|---|---|---|---|
| claude-haiku-5-5 | 18 | 3 | 3 | 15 |
| claude-opus-5-6 | 18 | 5 | 0 | 18 |
| claude-sonnet-5-6 | 18 | 3 | 0 | 18 |

### Problems in Sprita answers

- 2x potion: the image must be 16x16, but it is 12x16
- 1x knight: the image must be 28x28, but it is 21x26
- 1x knight: line 33: the sprite is 21x26 with outline and does not fit the 28x28 canvas: 3 px at the right, 2 px at the bottom
- 1x knight: 1 pixels break the outline rule, for example (x, y) = (20, 5)
- 1x heart: the image must be 16x16, but it is 14x13
- 1x heart: the heart starts at column 2, it must start at column 1
- 1x slime: 12 pixels break the outline rule, for example (x, y) = (8, 11)
- 1x slime: the sprite has 3 separate pieces, it must be 1
- 1x slime: the bottom row is 6 px wide, at least 12 is needed
- 1x slime: the silhouette is not left-right symmetric
- 1x sword: the image must be 16x16, but it is 15x15
- 1x sword: line 20: the sprite is 15x15 with outline and does not fit the 16x16 canvas: 1 px at the right
- 1x knight: the image must be 28x28, but it is 20x26
- 1x knight: line 32: "canvas" must come after a sprite, as in: part | canvas(...)
- 1x potion: the image must be 16x16, but it is 14x16
- 1x sword: line 6: row 3 is 17 wide, row 1 is 16
- 1x sword: 1 pixels break the outline rule, for example (x, y) = (11, 2)
- 1x heart: line 10: row 7 is 15 wide, row 1 is 14
- 1x heart: the heart starts at column 0, it must start at column 1
- 1x mushroom: the image must be 16x16, but it is 14x16
- 1x knight: line 1: keys: "k" must be a colour name from the palette
- 1x knight: the image must be 28x28, but it is 24x26
- 1x potion: the sprite is 8 px tall, it must be at least 14
- 1x potion: only 0 brown cork pixels, at least 4 are needed
- 1x potion: only 19 red liquid pixels, at least 20 are needed
- 1x potion: liquid pixels must be in the lower half of the sprite
- 1x slime: line 24: row 21 is 25 wide, row 1 is 24
- 1x slime: line 23: row 20 is 25 wide, row 1 is 24

Internal errors: 0
