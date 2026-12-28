# Step 0 benchmark, round 2

Round 1 showed that Python scripts solve every single-sprite task, so Sprita could only match them there. Round 2 tests what Sprita is meant for: changing a character again and again.

## What changed

- **Language:** see the top of [sprita2.py](../../prototype/sprita2.py). The guide now starts with a character built from joined parts.
- **Edit series:** 3 series of 5 requests in [tasks2.py](tasks2.py), on a 36x42 knight and a 44x32 robot crab: resizing, recolouring, exchanging parts, variants and animation. The result must match the expected image exactly.
- **Starting files:** Opus 5.6 writes them from the same image, for Sprita and for Python, with the same request to keep later changes small. There are 3 per character and approach; run 1 uses file 1, and so on. The grid has only one possible file.
- **A failed step is undone** after one repair, and the series goes on from the last good file. A step that needs a failed step counts as not solved.
- **Drawing:** the knight from round 1 is drawn again, to see whether the new language and guide help there.

Models, effort and isolation are as in round 1: Haiku 5.5, Sonnet 5.6 and Opus 5.6, 3 runs each.

## Rules, set before any model was run

Sprita passes if all three hold for the edit series (135 steps per approach):

1. It solves at least as many steps as the better alternative, on the first try and after one repair. If only one of the two holds, the result is "unclear".
2. Its average output tokens per step, including thinking and repairs, are at least 15% lower than for both alternatives, and the 95% range of each ratio stays below 1.
3. Its output tokens are lower than for Python with at least 2 of the 3 models.

Input tokens and the drawing task are reported, but do not decide. If Sprita does not pass, the recommendation is to stop.

The pilot (Haiku, 1 run) is only for finding bugs and unclear wording. Its results do not count.

## Running it

```
python prototype/test_sprita2.py
python bench/round2/test_round2.py
python bench/round2/run2.py edits
python bench/round2/run2.py create
python bench/round2/report2.py
```
