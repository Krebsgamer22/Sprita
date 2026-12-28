"""Round 2 of the step 0 benchmark. Uses your Claude Code login and counts against your usage.

python bench/round2/run2.py sources            starting files, written by Opus
python bench/round2/run2.py edits  [--models .. --runs 3 --out edits.jsonl]
python bench/round2/run2.py create [--models .. --runs 3 --out create.jsonl]
Finished work is skipped, so a stopped run can be continued with the same command.
"""
import argparse
import json
import pathlib
import random
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import formats  # noqa: E402
import sprita2  # noqa: E402
from run import EDIT, FULL, MODELS, ask, find_claude  # noqa: E402
from tasks import TASKS, describe, score  # noqa: E402
from tasks2 import PARTS, RULES, SERIES, compare, expected  # noqa: E402

FORMATS, Bad = formats.FORMATS, formats.Bad
EXT = {"sprita": "sprita", "python": "py", "grid": "txt"}
LOCK = threading.Lock()


def build(fmt, src):
    if fmt != "sprita":
        return formats.build(fmt, src)
    try:
        return sprita2.run(src).frames
    except sprita2.SpritaError as e:
        raise Bad(str(e)) from None


def guide(fmt):
    return f"# File format\n\n{(HERE / 'guides' / f'{fmt}.md').read_text(encoding='utf-8')}\n"


def attempt(exe, model, fmt, prompt, base, judge, repairs=1):
    """Ask, check, and let the model repair. Returns (attempts, accepted source or None)."""
    attempts, now, p = [], base, prompt(base)
    for i in range(repairs + 1):
        r, src = ask(exe, model, p), None
        try:
            src = formats.extract(r["text"], now)
            problems = judge(build(fmt, src))
        except Bad as e:
            problems = [str(e)]
        except Exception as e:  # a bug in the prototype or the benchmark
            problems = [f"internal error: {type(e).__name__}: {e}"]
        attempts.append({**r, "source": src, "problems": problems})
        if not problems:
            return attempts, src
        now = src or now
        shown = f"Your file is now:\n\n```\n{now}```" if now else f"Your answer was:\n\n{r['text']}"
        listed = "\n".join(f"- {x}" for x in problems[:8])
        p = f"{prompt(base)}\n\n# Your attempt\n\n{shown}\n\nThe check found these problems:\n{listed}\n\nFix them. {EDIT if now else FULL}"
    return attempts, None


def source_path(char, fmt, run):
    return HERE / "sources" / (f"{char}.txt" if fmt == "grid" else f"{char}_{run}.{EXT[fmt]}")


def make_source(exe, char, fmt, run):
    path = source_path(char, fmt, run)
    if path.exists():
        return None
    want = expected(char, set())
    if fmt == "grid":
        path.write_text(formats.to_grid(want), encoding="utf-8", newline="\n")
        return None

    def prompt(_):
        return f"""{guide(fmt)}
# Task

Write a file that draws exactly this image, pixel by pixel:

```
{formats.to_grid(want)}```

It shows: {PARTS[char]}

The ink outline surrounds the finished character: every transparent pixel directly above, below, left or right of a part is ink.

The file will be changed many times later: parts will be moved, resized, recoloured, exchanged and animated, and variants of the character will be added. Write it so that each such change needs only a small edit.

{FULL}"""
    attempts, src = attempt(exe, "claude-opus-5-6", fmt, prompt, None, lambda f: compare(f, want), repairs=4)
    row = {"char": char, "format": fmt, "run": run, "ok": bool(src), "tries": len(attempts), "out": sum(a["out"] for a in attempts)}
    save("sources.jsonl", {**row, "attempts": attempts})
    if src:
        path.write_text(src, encoding="utf-8", newline="\n")
    print(row, flush=True)
    return None if src else f"no source for {char} {fmt} {run}"


def save(name, row):
    with LOCK, open(HERE / "results" / name, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(row) + "\n")


def edit_prompt(char, fmt, text):
    return lambda src: f"""{guide(fmt)}
# The file

{PARTS[char]}

```
{src}```

# Request

{text}

{RULES}

{EDIT}"""


def run_series(exe, out, model, name, fmt, run):
    char, steps = SERIES[name]
    src, on, rows = source_path(char, fmt, run).read_text(encoding="utf-8"), set(), []
    for step in steps:
        switch, text, needs = step[0], step[1], step[2:]
        if any(n not in on for n in needs):     # builds on a failed step
            rows.append({"step": switch, "attempts": [], "ok": False})
            continue
        want = expected(char, on | {switch})
        attempts, new = attempt(exe, model, fmt, edit_prompt(char, fmt, text), src, lambda f: compare(f, want))
        if new:
            src = new
            on.add(switch)
        rows.append({"step": switch, "attempts": attempts, "ok": bool(new)})
    save(out, {"model": model, "series": name, "format": fmt, "run": run, "steps": rows})
    marks = " ".join("".join("x" if a["problems"] else "+" for a in r["attempts"]) or "-" for r in rows)
    print(f"{model:18} {name:9} {fmt:7} {run} {marks}", flush=True)


def run_create(exe, out, model, fmt, run):
    task = next(t for t in TASKS if t.id == "knight")
    prompt = lambda _: f"{guide(fmt)}\n# Task\n\n{describe(task)}\n\n{FULL}"
    attempts, src = attempt(exe, model, fmt, prompt, None, lambda f: score(task, f))
    save(out, {"model": model, "series": "create", "format": fmt, "run": run,
               "steps": [{"step": "knight", "attempts": attempts, "ok": bool(src)}]})
    print(f"{model:18} create    {fmt:7} {run} " + "".join("x" if a["problems"] else "+" for a in attempts), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("sources", "edits", "create"))
    ap.add_argument("--models", nargs="+", default=MODELS)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--formats", nargs="+", default=FORMATS)
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--out")
    a = ap.parse_args()
    for d in ("results", "sources"):
        (HERE / d).mkdir(exist_ok=True)
    exe, runs, out = find_claude(), range(1, a.runs + 1), a.out or f"{a.what}.jsonl"
    path = HERE / "results" / out
    rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()] if path.exists() and a.what != "sources" else []
    done = {(r["model"], r["series"], r["format"], r["run"]) for r in rows}
    if a.what == "sources":
        jobs = [(make_source, (exe, c, f, r)) for c in PARTS for f in FORMATS for r in runs if f != "grid" or r == 1]
    elif a.what == "edits":
        jobs = [(run_series, (exe, out, m, s, f, r)) for r in runs for m in a.models for s in SERIES for f in a.formats
                if (m, s, f, r) not in done]
    else:
        jobs = [(run_create, (exe, out, m, f, r)) for r in runs for m in a.models for f in a.formats
                if (m, "create", f, r) not in done]
    random.Random(2).shuffle(jobs)

    def work(j):
        try:
            return j[0](*j[1])
        except RuntimeError as e:
            return str(e)
    with ThreadPoolExecutor(a.jobs) as pool:
        failed = [e for e in pool.map(work, jobs) if e]
    print(f"{len(jobs) - len(failed)} done, {len(failed)} failed", *failed[:5], sep="\n")


if __name__ == "__main__":
    main()
