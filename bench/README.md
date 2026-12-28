# Step 0 benchmark

Can a model draw and edit sprites better with Sprita than with a plain pixel grid or a Python (Pillow) script?

- **Tasks:** 8, in [tasks.py](tasks.py). Two items, one icon, two characters, two edits, one animation.
- **Approaches:** `sprita`, `grid`, `python`. Each gets its own short guide from [guides/](guides/); the task text is the same.
- **Models:** Claude Haiku 5.5, Sonnet 5.6 and Opus 5.6, medium effort, no tools, 3 runs each.
- **Repair:** if a check fails, the model gets the list of problems once and may fix its file. It never sees the image.
- **Edits:** for all approaches the model may send short replacement blocks instead of the whole file.

## Rules, set before any model was run

The pass mark in [plan.md](../plan.md) has two parts, read as follows:

1. **Solved tasks.** Sprita must solve at least as many as the better alternative, both on the first try and after one repair. If only one of the two holds, the result is "unclear", not a pass.
2. **Tokens for edits.** Average output tokens on the two edit tasks, including thinking and the repair, must be lower than for both alternatives. Input tokens are reported next to it, because the Sprita guide is longer.

The pilot (Haiku, 1 run) is only for finding bugs and unclear wording. Its results do not count.

## Limits

- The checks measure whether the stated rules are met, not whether a sprite looks good.
- Tasks, checks, guide and prototype were all made by the same author (Claude), and only Claude models are tested.
- 72 answers per approach only show large differences. The report gives 95% ranges; runs of the same task are not independent, so the real ranges are wider.

## Running it

```
pip install pillow
python prototype/test_sprita.py
python bench/test_bench.py
python bench/run.py results/full.jsonl
python bench/report.py results/full.jsonl sheet.png
```

`run.py` uses your Claude Code login and counts against your usage. Python answers are screened to allow drawing only, then run in a separate process.
