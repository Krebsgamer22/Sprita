"""Runs the step 0 benchmark through the Claude Code program (counts against your Claude usage).

python bench/run.py results/pilot.jsonl --models claude-haiku-5-5 --runs 1
Finished combinations are skipped, so a stopped run can be continued with the same command.
"""
import argparse
import glob
import json
import os
import pathlib
import random
import shutil
import subprocess
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from formats import FORMATS, Bad, build, extract
from tasks import TASKS, describe, score

HERE = pathlib.Path(__file__).parent
MODELS = ("claude-haiku-5-5", "claude-sonnet-5-6", "claude-opus-5-6")
SYSTEM = "You make pixel art by writing source files. Answer with the requested file only, without explanation."
EDIT = """Answer with one or more edit blocks. Each replaces one piece of text that occurs exactly once in the file:

<<<<
old text
====
new text
>>>>

If you prefer, answer with the complete new file in one code block instead."""
FULL = "Answer with the complete file in one code block."


def find_claude():
    hits = glob.glob(str(pathlib.Path.home() / ".vscode/extensions/anthropic.claude-code-*/resources/native-binary/claude*"))
    exe = os.environ.get("CLAUDE_BIN") or shutil.which("claude") or (sorted(hits)[-1] if hits else None)
    if not exe:
        raise SystemExit("Claude Code was not found. Set CLAUDE_BIN to its path.")
    return exe


def ask(exe, model, prompt, tries=3):
    """One isolated call: no tools, no project files, no memory."""
    cmd = [exe, "-p", "--model", model, "--effort", "medium", "--system-prompt", SYSTEM, "--tools", "", "--safe-mode",
           "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence", "--output-format", "json"]
    why = ""
    for i in range(tries):
        if i:
            time.sleep(20 * i)
        with tempfile.TemporaryDirectory() as cwd:
            try:
                p = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8", timeout=600, cwd=cwd)
            except subprocess.TimeoutExpired:
                why = "timeout after 600 s"
                continue
        try:
            r = json.loads(p.stdout)
        except ValueError:
            why = (p.stderr or p.stdout)[-300:]
            continue
        if r.get("is_error"):
            why = str(r.get("result"))[-300:]
            continue
        u = r["usage"]
        return {"text": r["result"], "stop": r.get("stop_reason"),
                "in": u["input_tokens"] + u["cache_creation_input_tokens"] + u["cache_read_input_tokens"],
                "out": u["output_tokens"], "thinking": u.get("output_tokens_details", {}).get("thinking_tokens", 0),
                "ms": r.get("duration_api_ms")}
    raise RuntimeError(f"{model}: {why}")


def first_prompt(task, fmt):
    guide = (HERE / "guides" / f"{fmt}.md").read_text(encoding="utf-8")
    end = f"The file to change:\n\n```\n{task.source[fmt]}```\n\n{EDIT}" if task.source else FULL
    return f"# File format\n\n{guide}\n# Task\n\n{describe(task)}\n\n{end}"


def judge(task, fmt, answer, base):
    """Return (source or None, problems)."""
    src = None
    try:
        src = extract(answer, base)
        return src, score(task, build(fmt, src))
    except Bad as e:
        return src, [str(e)]
    except Exception as e:  # a bug in the prototype or the benchmark, reported separately
        return src, [f"internal error: {type(e).__name__}: {e}"]


def job(exe, model, task, fmt, run):
    prompt = first_prompt(task, fmt)
    base = task.source[fmt] if task.source else None
    attempts = []
    for _ in range(2):
        r = ask(exe, model, prompt)
        src, problems = judge(task, fmt, r["text"], base)
        attempts.append({**r, "source": src, "problems": problems})
        if not problems:
            break
        listed = "\n".join(f"- {p}" for p in problems[:8])
        now = src or base
        shown = f"Your file is now:\n\n```\n{now}```" if now else f"Your answer was:\n\n{r['text']}"
        prompt = f"{first_prompt(task, fmt)}\n\n# Your first attempt\n\n{shown}\n\nThe check found these problems:\n{listed}\n\nFix them. {EDIT if now else FULL}"
        base = now
    return {"model": model, "task": task.id, "kind": task.kind, "format": fmt, "run": run, "attempts": attempts}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--models", nargs="+", default=MODELS)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    out = HERE / a.out
    out.parent.mkdir(exist_ok=True)
    exe, lock = find_claude(), threading.Lock()
    rows = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines()] if out.exists() else []
    done = {(r["model"], r.get("task"), r.get("format"), r.get("run")) for r in rows}

    def save(row):
        with lock, open(out, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(row) + "\n")

    def work(args):
        model, task, fmt, run = args
        try:
            if task is None:    # tokens Claude Code itself adds to every call
                save({"model": model, "task": "overhead", "format": None, "run": 0, "in": ask(exe, model, "Say ok.")["in"]})
                return None
            row = job(exe, model, task, fmt, run)
        except RuntimeError as e:
            return str(e)
        save(row)
        marks = "".join("x" if t["problems"] else "+" for t in row["attempts"])
        print(f"{model:18} {task.id:9} {fmt:7} {run} {marks}", flush=True)

    todo = [(m, None, None, 0) for m in a.models if (m, "overhead", None, 0) not in done]
    jobs = [(m, t, f, r) for r in range(1, a.runs + 1) for m in a.models for t in TASKS for f in FORMATS
            if (m, t.id, f, r) not in done]
    random.Random(1).shuffle(jobs)
    with ThreadPoolExecutor(a.jobs) as pool:
        failed = [e for e in pool.map(work, todo + jobs) if e]
    print(f"{len(todo) + len(jobs) - len(failed)} done, {len(failed)} calls failed", *failed[:5], sep="\n")


if __name__ == "__main__":
    main()
