"""Prints the round 2 results as Markdown. python bench/round2/report2.py [edits.jsonl create.jsonl]"""
import json
import pathlib
import random
import sys
from collections import Counter

HERE = pathlib.Path(__file__).parent
FORMATS = ("sprita", "grid", "python")


def load(name):
    p = HERE / "results" / name
    base = {}
    for line in (HERE.parent / "results/full.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r["task"] == "overhead":
            base[r["model"]] = r["in"]
    out = []
    for line in p.read_text(encoding="utf-8").splitlines() if p.exists() else []:
        r = json.loads(line)
        for s in r["steps"]:
            at = s["attempts"]
            out.append({**{k: r[k] for k in ("model", "series", "format", "run")}, "step": s["step"], "ok": s["ok"],
                        "first": bool(at) and not at[0]["problems"], "asked": bool(at),
                        "out": sum(a["out"] for a in at), "answer": sum(a["out"] - a["thinking"] for a in at),
                        "in": sum(a["in"] - base[r["model"]] for a in at),
                        "problems": [p for a in at for p in a["problems"]]})
    return out


def table(head, lines):
    print("| " + " | ".join(head) + " |\n|" + "---|" * len(head))
    for x in lines:
        print("| " + " | ".join(str(c) for c in x) + " |")
    print()


def avg(rows, key):
    rows = [r for r in rows if r["asked"]]
    return sum(r[key] for r in rows) / len(rows) if rows else 0


def ratio_range(rows, other, key="out", n=4000):
    """Sprita tokens / other tokens, resampling whole series (steps in a series are not independent)."""
    groups = {}
    for r in rows:
        groups.setdefault((r["model"], r["series"], r["run"]), []).append(r)
    keys, rnd, vals = list(groups), random.Random(1), []
    for _ in range(n):
        pick = [r for k in rnd.choices(keys, k=len(keys)) for r in groups[k]]
        vals.append(avg([r for r in pick if r["format"] == "sprita"], key) / avg([r for r in pick if r["format"] == other], key))
    vals.sort()
    return f"{vals[int(n * .025)]:.2f} to {vals[int(n * .975)]:.2f}"


def show(rows, title):
    pick = lambda **kw: [r for r in rows if all(r[k] == v for k, v in kw.items())]
    cell = lambda x: f"{sum(r['first'] for r in x)}/{len(x)}, {sum(r['ok'] for r in x)}/{len(x)}, {avg(x, 'out'):.0f}"
    print(f"## {title}\n")
    table(["Approach", "First try", "After one repair", "Output tokens", "of which answer", "Input tokens", "Input + output"],
          [[f, f"{sum(r['first'] for r in x)}/{len(x)}", f"{sum(r['ok'] for r in x)}/{len(x)}", *(f"{avg(x, k):.0f}" for k in ("out", "answer", "in")),
            f"{avg(x, 'in') + avg(x, 'out'):.0f}"] for f in FORMATS for x in [pick(format=f)]])
    if len({r["series"] for r in rows}) > 1:
        table(["Output tokens, Sprita divided by", "Ratio", "95% range"],
              [[o, f"{avg(pick(format='sprita'), 'out') / avg(pick(format=o), 'out'):.2f}", ratio_range(rows, o)] for o in ("grid", "python")])
    print("Cells: solved on the first try, solved after one repair, average output tokens.\n")
    table(["Model", *FORMATS], [[m, *(cell(pick(model=m, format=f)) for f in FORMATS)] for m in sorted({r["model"] for r in rows})])
    steps = list(dict.fromkeys((r["series"], r["step"]) for r in sorted(rows, key=lambda r: r["series"])))
    table(["Step", *FORMATS], [[f"{s}: {t}", *(cell(pick(series=s, step=t, format=f)) for f in FORMATS)] for s, t in steps])
    for f in FORMATS:
        c = Counter(f"{r['step']}: {p.splitlines()[0][:170]}" for r in pick(format=f) for p in r["problems"])
        if c:
            print(f"Problems, {f} ({sum(c.values())}):\n")
            print(*[f"- {n}x {p}" for p, n in c.most_common(12)], "", sep="\n")


if __name__ == "__main__":
    names = sys.argv[1:] or ["edits.jsonl", "create.jsonl"]
    for name, title in zip(names, ("Edit series", "Drawing the round 1 knight again")):
        rows = load(name)
        if rows:
            show(rows, title)
