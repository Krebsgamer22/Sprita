"""Prints the results as Markdown and draws all images. python bench/report.py results/full.jsonl [sheet.png]"""
import json
import pathlib
import re
import sys
from collections import Counter
from math import sqrt

from formats import FORMATS, build
from tasks import TASKS

HERE = pathlib.Path(__file__).parent


def load(name):
    rows = [json.loads(x) for x in (HERE / name).read_text(encoding="utf-8").splitlines()]
    extra = {r["model"]: r["in"] for r in rows if r["task"] == "overhead"}
    rows = [r for r in rows if r["task"] != "overhead"]
    for r in rows:
        at = r["attempts"]
        r["first"], r["repaired"] = not at[0]["problems"], not at[-1]["problems"]
        r["out"] = sum(t["out"] for t in at)
        r["answer"] = sum(t["out"] - t["thinking"] for t in at)
        r["in"] = sum(t["in"] - extra[r["model"]] for t in at)
    return rows


def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return f"{100 * (mid - half):.0f}-{100 * (mid + half):.0f}%"


def table(head, lines):
    print("| " + " | ".join(head) + " |\n|" + "---|" * len(head))
    for x in lines:
        print("| " + " | ".join(str(c) for c in x) + " |")
    print()


def main(name, sheet=None):
    rows = load(name)
    avg = lambda rs, k: round(sum(r[k] for r in rs) / len(rs)) if rs else "-"
    frac = lambda rs, k: f"{sum(r[k] for r in rs)}/{len(rs)}"
    pick = lambda **kw: [r for r in rows if all(r[k] == v for k, v in kw.items())]

    print("### Overall\n")
    table(["Approach", "First try", "95% range", "After one repair", "95% range"],
          [[f, frac(rs, "first"), wilson(sum(r["first"] for r in rs), len(rs)), frac(rs, "repaired"),
            wilson(sum(r["repaired"] for r in rs), len(rs))] for f in FORMATS for rs in [pick(format=f)]])
    print("### Average tokens per task, including the repair\n")
    kinds = [("edits", [r for r in rows if r["kind"] == "edit"]), ("new sprites", [r for r in rows if r["kind"] != "edit"])]
    table(["Tasks", "Approach", "Output", "of which answer", "Input", "Input + output"],
          [[k, f, avg(x, "out"), avg(x, "answer"), avg(x, "in"), avg(x, "in") + avg(x, "out")]
           for k, rs in kinds for f in FORMATS for x in [[r for r in rs if r["format"] == f]]])
    for title, key, values in (("By model", "model", sorted({r["model"] for r in rows})), ("By task", "task", [t.id for t in TASKS])):
        print(f"### {title} (first try, after repair, output tokens)\n")
        table([key, *FORMATS], [[v] + [f"{frac(x, 'first')}, {frac(x, 'repaired')}, {avg(x, 'out')}"
                                       for f in FORMATS for x in [pick(format=f, **{key: v})]] for v in values])

    print("### How new Sprita sprites are built (final answers)\n")
    new = [r for r in rows if r["format"] == "sprita" and r["kind"] != "edit"]
    lines = []
    for m in sorted({r["model"] for r in new}):
        src = [r["attempts"][-1]["source"] or "" for r in new if r["model"] == m]
        lines.append([m, len(src), sum("attach(" in x for x in src),
                      sum(bool(re.search(r"\b(rect|ellipse|line|poly)\(", x)) for x in src),
                      sum("rows(" in x and not re.search(r"\b(rect|ellipse|line|poly)\(", x) for x in src)])
    table(["Model", "Sprites", "Use joints", "Use shapes", "Only rows grids"], lines)
    print("### Problems in Sprita answers\n")
    seen = Counter(f"{r['task']}: {p.splitlines()[0][:150]}" for r in rows if r["format"] == "sprita" for t in r["attempts"] for p in t["problems"])
    for p, n in seen.most_common(40):
        print(f"- {n}x {p}")
    bugs = [p for r in rows for t in r["attempts"] for p in t["problems"] if p.startswith("internal error")]
    print(f"\nInternal errors: {len(bugs)}", *bugs[:5], sep="\n")
    if sheet:
        draw(rows, sheet)


def draw(rows, path):
    """One row per task; a red line under an image means that it failed its checks."""
    from PIL import Image, ImageDraw
    n, cell = max(Counter((r["task"], r["format"]) for r in rows).values()), 90
    im = Image.new("RGB", (80 + (n * cell + 20) * 3, 20 + cell * len(TASKS)), "#8a8f98")
    d = ImageDraw.Draw(im)
    for fi, f in enumerate(FORMATS):
        x0 = 80 + fi * (n * cell + 20)
        d.text((x0, 4), f, fill="white")
        for ti, t in enumerate(TASKS):
            y = 20 + ti * cell
            d.text((4, y + 40), t.id, fill="white")
            for i, r in enumerate(sorted((r for r in rows if r["task"] == t.id and r["format"] == f), key=lambda r: (r["model"], r["run"]))):
                x = x0 + i * cell
                try:
                    fr = build(f, r["attempts"][-1]["source"])[0]
                    s = max(1, 84 // max(len(fr), len(fr[0])))
                    for yy, row in enumerate(fr):
                        for xx, c in enumerate(row):
                            if c:
                                d.rectangle((x + xx * s, y + yy * s, x + xx * s + s - 1, y + yy * s + s - 1), fill="#f0f" if c == "partial" else c)
                except Exception:
                    d.text((x + 20, y + 35), "error", fill="red")
                if not r["repaired"]:
                    d.rectangle((x, y + 85, x + 84, y + 87), fill="red")
    im.save(path)


if __name__ == "__main__":
    main(*sys.argv[1:])
