"""Turns a model's answer into frames, for each of the three approaches.

A frame is a list of rows; a cell is "#rrggbb", None (transparent) or "partial".
"""
import ast
import json
import pathlib
import re
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "prototype"))
import sprita  # noqa: E402

FORMATS = ("sprita", "grid", "python")


class Bad(Exception):
    """The answer cannot be turned into an image. The text goes back to the model."""


def extract(answer, base):
    """Return the full source: a new file, or edit blocks applied to base."""
    blocks = re.findall(r"^<<<<[ \t]*\n(.*?)^====[ \t]*\n(.*?)^>>>>", answer.replace("\r\n", "\n"), re.S | re.M)
    if blocks:
        if base is None:
            raise Bad("there is no earlier file to edit, write the complete file")
        for old, new in blocks:
            if not old.strip():
                raise Bad("an edit block has an empty old part")
            if base.count(old) != 1 and base.count(old[:-1]) == 1:    # part of a line, without its line break
                old, new = old[:-1], new[:-1]
            if base.count(old) != 1:
                raise Bad(f"the old text of an edit block occurs {base.count(old)} times in the file, it must occur once:\n{old}")
            base = base.replace(old, new)
        return base
    fences = re.findall(r"^```[^\n]*\n(.*?)^```", answer.replace("\r\n", "\n"), re.S | re.M)
    if not fences:
        raise Bad("no code block found in the answer")
    return fences[-1]


def from_grid(src):
    colors, frames, rows = {}, [], []
    for n, raw in enumerate(src.split("\n"), 1):
        s = raw.strip()
        m = re.fullmatch(r"(\S)\s*=\s*(#[0-9a-fA-F]{6})", s)
        if not s:
            continue
        if m:
            colors[m[1]] = m[2].lower()
        elif s == "---":
            frames.append(rows)
            rows = []
        else:
            first = rows[0] if rows else frames[0][0] if frames and frames[0] else None
            if first and len(first) != len(s):
                raise Bad(f"line {n}: this row is {len(s)} wide, the first row is {len(first)}")
            for ch in s:
                if ch != "." and ch not in colors:
                    raise Bad(f'line {n}: "{ch}" is not a defined colour')
            rows.append([colors.get(ch) for ch in s])
    frames = [f for f in [*frames, rows] if f]
    if not frames:
        raise Bad("the grid is empty")
    return frames


IMPORTS = {"PIL", "PIL.Image", "PIL.ImageDraw", "PIL.ImageOps", "PIL.ImageChops", "math", "itertools"}
FROM_PIL = {"Image", "ImageDraw", "ImageOps", "ImageChops"}
BANNED = {"open", "exec", "eval", "compile", "input", "globals", "locals", "vars", "getattr", "setattr",
          "delattr", "breakpoint", "save", "show", "tobitmap", "sys", "os", "builtins", "fp", "preinit", "init"}
CHILD = """
import json, sys
src = sys.stdin.read()
env = {"__name__": "__main__"}
exec(compile(src, "script.py", "exec"), env)
frames = env.get("frames")
if not isinstance(frames, (list, tuple)) or not frames:
    raise ValueError("the script must define frames, a list of images")
out = []
for im in frames:
    if max(im.size) > 256: raise ValueError("image larger than 256 px")
    im = im.convert("RGBA"); w, h = im.size; px = im.load()
    cell = lambda p: None if p[3] == 0 else "partial" if p[3] < 255 else "#%02x%02x%02x" % p[:3]
    out.append([[cell(px[x, y]) for x in range(w)] for y in range(h)])
sys.stdout.write("\\n@@" + json.dumps(out))
"""


def screen(src):
    """Model-written code runs on this computer, so allow drawing and nothing else."""
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        raise Bad(f"line {e.lineno}: {e.msg}") from None
    for n in ast.walk(tree):
        names = []
        if isinstance(n, ast.Import):
            names = [a.name for a in n.names if a.name not in IMPORTS]
        elif isinstance(n, ast.ImportFrom):
            ok = FROM_PIL if n.module == "PIL" else None
            if n.level or n.module not in IMPORTS:
                names = [n.module or "."]
            elif ok:
                names = [a.name for a in n.names if a.name not in ok]
            elif n.module.startswith("PIL."):
                names = [a.name for a in n.names if a.name in BANNED or a.name.startswith("_")]
        elif isinstance(n, ast.Name):
            names = [n.id] if n.id in BANNED or (n.id.startswith("__") and n.id != "__name__") else []
        elif isinstance(n, ast.Attribute):
            names = [n.attr] if n.attr in BANNED or n.attr.startswith("__") else []
        if names:
            raise Bad(f"line {getattr(n, 'lineno', '?')}: {names[0]} is not allowed in this script")


def from_python(src):
    screen(src)
    with tempfile.TemporaryDirectory() as tmp:
        try:
            p = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", CHILD], input=src, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=20, cwd=tmp)
        except subprocess.TimeoutExpired:
            raise Bad("the script took longer than 20 seconds") from None
    if p.returncode or "\n@@" not in p.stdout:
        err = [x for x in p.stderr.strip().split("\n") if x]
        where = [x for x in err if 'File "script.py"' in x]
        line = re.search(r"line \d+", where[-1])[0] + ": " if where else ""
        raise Bad(line + (err[-1] if err else "the script failed"))
    return json.loads(p.stdout.rpartition("\n@@")[2])


def from_sprita(src):
    try:
        return sprita.run(src).frames
    except sprita.SpritaError as e:
        raise Bad(str(e)) from None


def build(fmt, src):
    return {"sprita": from_sprita, "grid": from_grid, "python": from_python}[fmt](src)


def to_grid(frames):
    letters = iter("kabcdefghijlmnopqrstuvwxyz")
    names = {}
    for f in frames:
        for row in f:
            for c in row:
                if c and c not in names:
                    names[c] = next(letters)
    head = "\n".join(f"{v} = {k}" for k, v in names.items())
    body = "\n---\n".join("\n".join("".join(names.get(c, ".") for c in row) for row in f) for f in frames)
    return f"{head}\n\n{body}\n"
