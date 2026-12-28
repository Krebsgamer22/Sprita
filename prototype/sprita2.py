"""Sprita prototype, version 2, for round 2 of the step 0 benchmark.

Changes from sprita.py (version 1, kept so that round 1 can be repeated):
- canvas(w, h) is a line of its own, required, and written once. Without align=,
  script coordinates are canvas coordinates, so margins are kept.
- rows may have different lengths; short rows are transparent on the right.
- replace(old=new) and remove(name) exchange or drop attached parts.
- attach(..., behind=true) draws a part behind everything joined so far.
- frames(...) also takes animated sprites and strings their frames together.
- keys accepts "#rrggbb" directly.

Rebuilt from plan.md on 2026-12-28; the first prototype was lost. The real engine
will be written in Rust. Choices made here that plan.md leaves open:

- "." in rows keeps the pixel below (use cut to erase).
- A part name in animate moves every part with that name.
- Edge anchors (top, bottom, ...) sit on the edge between pixels, so bottom-to-top
  joints touch without overlap. An (x, y) joint is a pixel.
- Shading: a pixel gets one step lighter per open side at the top/left and one step
  darker per open side at the bottom/right. Enclosed details do not count as open.
- canvas align= rounds towards the top left instead of raising an error.
- The last sprite assigned in the script is the result.

Usage: python sprita.py script.sprita [out.png]
"""
import difflib
import re
import sys
from dataclasses import dataclass, field, replace

MAX_SIZE = 64
MAX_PARTS = 500


class SpritaError(Exception):
    def __init__(self, line, msg):
        super().__init__(f"line {line}: {msg}")


def suggest(name, options):
    options = sorted(options)
    hit = difflib.get_close_matches(name, options, 1, 0.6)
    if hit:
        return f', did you mean "{hit[0]}"?'
    return f". Available: {', '.join(options)}" if options else ""


# ---------------------------------------------------------------- parser

TOKEN = re.compile(r'''
    (?P<ws>[ \t\r]+|\#[^\n]*) | (?P<nl>\n) | (?P<str>"""[\s\S]*?"""|"[^"\n]*")
  | (?P<num>\d+(?:\.\d+)?) | (?P<name>[A-Za-z_]\w*)
  | (?P<op>==|!=|<=|>=|//|[-+*/<>=|(),.\[\]])''', re.X)


@dataclass
class Tok:
    kind: str
    text: str
    line: int


def tokenize(src):
    out, pos, line, depth = [], 0, 1, 0
    while pos < len(src):
        m = TOKEN.match(src, pos)
        if not m:
            raise SpritaError(line, f"unexpected character {src[pos]!r}")
        kind, text = m.lastgroup, m.group()
        if kind == "nl":
            if depth == 0:
                out.append(Tok("nl", "\n", line))
        elif kind != "ws":
            if text in ("(", "["):
                depth += 1
            elif text in (")", "]"):
                depth = max(0, depth - 1)
            out.append(Tok(kind, text, line))
        line += text.count("\n")
        pos = m.end()
    # a newline before "|" continues the statement
    res = []
    for t in out:
        if t.text == "|" and t.kind == "op":
            while res and res[-1].kind == "nl":
                res.pop()
        res.append(t)
    res.append(Tok("nl", "\n", line))
    res.append(Tok("end", "end of script", line))
    return res


@dataclass
class N:
    """Syntax node: kind is num, str, list, name, attr, call, pipe, bin."""
    kind: str
    line: int
    a: object = None
    b: object = None
    c: object = None


class Parser:
    def __init__(self, src):
        self.t, self.i = tokenize(src), 0

    @property
    def cur(self):
        return self.t[self.i]

    def take(self, text=None):
        t = self.cur
        if text is not None and (t.text != text or t.kind == "str"):
            shown = "end of line" if t.kind == "nl" else t.text
            raise SpritaError(t.line, f'expected "{text}" but found "{shown}"')
        self.i += 1
        return t

    def at(self, *texts):
        return self.cur.kind == "op" and self.cur.text in texts

    def program(self):
        out = []
        while self.cur.kind != "end":
            if self.cur.kind == "nl":
                self.i += 1
                continue
            t, nxt = self.cur, self.t[self.i + 1]
            if t.kind == "name" and t.text == "assert":
                self.i += 1
                cond, msg = self.expr(), None
                if self.at(","):
                    self.i += 1
                    msg = self.expr()
                out.append(("assert", t.line, cond, msg))
            elif t.kind == "name" and nxt.kind == "op" and nxt.text == "=":
                self.i += 2
                out.append(("set", t.line, t.text, self.expr()))
            else:
                out.append(("do", t.line, None, self.expr()))
            if self.cur.kind != "nl":
                raise SpritaError(self.cur.line, f'unexpected "{self.cur.text}"')
        return out

    def expr(self):
        left = self.pipe()
        while self.at("==", "!=", "<=", ">=", "<", ">"):
            op = self.take()
            left = N("bin", op.line, op.text, left, self.pipe())
        return left

    def pipe(self):
        left = self.sum()
        while self.at("|"):
            self.i += 1
            right = self.postfix()
            if right.kind != "call":
                raise SpritaError(right.line, 'after "|" there must be an operation such as add(...)')
            left = N("pipe", right.line, left, right)
        return left

    def sum(self):
        left = self.term()
        while self.at("+", "-"):
            op = self.take()
            left = N("bin", op.line, op.text, left, self.term())
        return left

    def term(self):
        left = self.unary()
        while self.at("*", "/", "//"):
            op = self.take()
            left = N("bin", op.line, op.text, left, self.unary())
        return left

    def unary(self):
        if self.at("-"):
            t = self.take()
            return N("bin", t.line, "-", N("num", t.line, 0), self.unary())
        return self.postfix()

    def postfix(self):
        left = self.primary()
        while self.at("."):
            self.i += 1
            t = self.take()
            left = N("attr", t.line, left, t.text)
        return left

    def items(self, close):
        out = []
        while not self.at(close):
            out.append(self.expr())
            if not self.at(close):
                self.take(",")
        self.take(close)
        return out

    def primary(self):
        t = self.take()
        if t.kind == "num":
            return N("num", t.line, float(t.text) if "." in t.text else int(t.text))
        if t.kind == "str":
            return N("str", t.line, t.text[3:-3] if t.text.startswith('"""') else t.text[1:-1])
        if t.kind == "op" and t.text == "[":
            return N("list", t.line, self.items("]"))
        if t.kind == "op" and t.text == "(":
            first = self.expr()
            if self.at(")"):
                self.i += 1
                return first
            self.take(",")
            return N("list", t.line, [first] + self.items(")"))
        if t.kind == "name":
            if not self.at("("):
                return N("name", t.line, t.text)
            self.i += 1
            args, kw = [], {}
            while not self.at(")"):
                nxt = self.t[self.i + 1]
                if self.cur.kind == "name" and nxt.kind == "op" and nxt.text == "=":
                    key = self.take()
                    self.i += 1
                    if key.text in kw:
                        raise SpritaError(key.line, f'"{key.text}" is given twice')
                    kw[key.text] = self.expr()
                elif kw:
                    raise SpritaError(self.cur.line, "put values without a name before name=value")
                else:
                    args.append(self.expr())
                if not self.at(")"):
                    self.take(",")
            self.take(")")
            return N("call", t.line, t.text, args, kw)
        raise SpritaError(t.line, f'unexpected "{"end of line" if t.kind == "nl" else t.text}"')


# ---------------------------------------------------------------- model

@dataclass(frozen=True)
class Color:
    ramp: str
    tone: object = None  # None = automatic, else "dark", "mid" or "light"


@dataclass(frozen=True)
class Part:
    px: dict = field(default_factory=dict)          # (x, y) -> Color
    joints: dict = field(default_factory=dict)      # name -> ("pixel"|"edge", x2, y2, inner_y2, inner_x2)
    kids: tuple = ()                                # (Part, dx, dy, joint used, names of the parts that carry it, behind)
    names: tuple = ()
    outline: object = None
    anim: dict = field(default_factory=dict)
    fps: int = 6


@dataclass(frozen=True)
class Frames:
    parts: tuple
    fps: int = 6


@dataclass
class Result:
    name: str
    frames: list    # each a list of rows of "#rrggbb" or None
    fps: int


def bbox(points):
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), min(ys), max(xs) + 1, max(ys) + 1


def walk(part, dx=0, dy=0):
    yield part, dx, dy
    for kid, kx, ky, *_ in part.kids:
        yield from walk(kid, dx + kx, dy + ky)


def all_points(part):
    return {(x + dx, y + dy) for p, dx, dy in walk(part) for x, y in p.px}


def components(points, diagonal=True):
    left, out = set(points), []
    steps = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    if diagonal:
        steps += [(1, 1), (-1, -1), (1, -1), (-1, 1)]
    while left:
        stack, comp = [left.pop()], set()
        while stack:
            x, y = stack.pop()
            comp.add((x, y))
            for sx, sy in steps:
                q = (x + sx, y + sy)
                if q in left:
                    left.remove(q)
                    stack.append(q)
        out.append(comp)
    return out


def fill_holes(comp):
    x0, y0, x1, y1 = bbox(comp)
    around = {(x, y) for x in range(x0 - 1, x1 + 1) for y in range(y0 - 1, y1 + 1)} - comp
    for area in components(around, diagonal=False):
        if (x0 - 1, y0 - 1) not in area:
            comp = comp | area
    return comp


def shade(px, palette):
    """Turn (ramp, tone) pixels into hex colours."""
    out, by_ramp = {}, {}
    for p, c in px.items():
        by_ramp.setdefault(c.ramp, set()).add(p)
    for ramp, points in by_ramp.items():
        tones = palette[ramp]
        last, mid = len(tones) - 1, len(tones) // 2
        for comp in components(points, diagonal=False):
            solid = fill_holes(comp)
            for x, y in comp:
                tone = px[x, y].tone
                if tone is None:
                    step = ((x - 1, y) not in solid) + ((x, y - 1) not in solid) \
                        - ((x + 1, y) not in solid) - ((x, y + 1) not in solid)
                    i = max(0, min(last, mid + step))
                else:
                    i = {"dark": 0, "mid": mid, "light": last}[tone]
                out[x, y] = tones[i]
    return out


# ---------------------------------------------------------------- operations

ANCHORS = ("top", "bottom", "left", "right", "center",
           "top_left", "top_right", "bottom_left", "bottom_right")
SHAPES = ("rect", "ellipse", "line", "poly", "rows")
PIPE_OPS = SHAPES + ("add", "cut", "mirror", "flip", "joint", "attach", "swap", "outline", "animate", "replace", "remove")
FACTS = ("pieces", "colors", "size", "symmetric")
OPS = tuple(dict.fromkeys(PIPE_OPS + FACTS + ("palette", "keys", "frames", "canvas")))
REQUIRED = object()


class Engine:
    def __init__(self, src):
        self.src = src
        self.vars, self.palette, self.keys = {}, {}, {}
        self.result = None
        self.canvas = None

    def run(self):
        for kind, line, a, b in Parser(self.src).program():
            if kind == "assert":
                if not self.value(a):
                    msg = self.value(b) if b else "condition is false"
                    raise SpritaError(line, f"assert failed: {msg}{self.explain(a)}")
                continue
            val = self.value(b)
            if kind == "set":
                if a in self.palette or a in OPS:
                    raise SpritaError(line, f'"{a}" is already the name of a colour or operation')
                if isinstance(val, Part):
                    val = replace(val, names=(a,) + tuple(n for n in val.names if n != a))
                self.vars[a] = val
            if isinstance(val, (Part, Frames)):
                self.result = (a or "sprite", val, line)
        if not self.result:
            raise SpritaError(1, "the script does not create a sprite")
        name, val, line = self.result
        if not self.canvas:
            raise SpritaError(1, "the canvas size is missing, start the script with canvas(width, height)")
        return Result(name, self.render(val, line, self.canvas), val.fps)

    def explain(self, node):
        if node.kind == "bin" and node.a in ("==", "!=", "<=", ">=", "<", ">"):
            return f" (left side is {self.value(node.b)})"
        return ""

    # ---- values

    def value(self, n):
        if n.kind in ("num", "str"):
            return n.a
        if n.kind == "list":
            return [self.value(x) for x in n.a]
        if n.kind == "name":
            if n.a in self.vars:
                return self.vars[n.a]
            if n.a in self.palette:
                return Color(n.a)
            if n.a in ("true", "True"):
                return True
            if n.a in ("false", "False"):
                return False
            raise SpritaError(n.line, f'unknown name "{n.a}"' + suggest(n.a, [*self.vars, *self.palette]))
        if n.kind == "attr":
            base = self.value(n.a)
            if isinstance(base, Color) and n.b in ("dark", "mid", "light"):
                return Color(base.ramp, n.b)
            raise SpritaError(n.line, f'".{n.b}" is not possible here. Colours have .dark, .mid and .light')
        if n.kind == "bin":
            x, y = self.value(n.b), self.value(n.c)
            if n.a in ("==", "!="):
                return (x == y) == (n.a == "==")
            if not all(isinstance(v, (int, float)) for v in (x, y)):
                raise SpritaError(n.line, f'"{n.a}" needs two numbers')
            if n.a in ("/", "//") and y == 0:
                raise SpritaError(n.line, "division by zero")
            r = {"+": lambda: x + y, "-": lambda: x - y, "*": lambda: x * y, "/": lambda: x / y,
                 "//": lambda: x // y, "<": lambda: x < y, ">": lambda: x > y,
                 "<=": lambda: x <= y, ">=": lambda: x >= y}[n.a]()
            return int(r) if isinstance(r, float) and r == int(r) else r
        if n.kind == "pipe":
            return self.call(n.b, self.value(n.a))
        return self.call(n, None)

    def call(self, n, target):
        op = n.a
        if op not in OPS:
            raise SpritaError(n.line, f'unknown operation "{op}"' + suggest(op, OPS))
        if target is not None:
            if op == "canvas":
                raise SpritaError(n.line, "canvas(width, height) is a line of its own at the start of the script")
            if op not in PIPE_OPS:
                raise SpritaError(n.line, f'"{op}" cannot be used after "|"')
            if not isinstance(target, Part):
                raise SpritaError(n.line, f'"| {op}" needs a sprite on its left side')
        elif op in PIPE_OPS and op not in SHAPES:
            raise SpritaError(n.line, f'"{op}" must come after a sprite, as in: part | {op}(...)')
        if op in SHAPES:
            return self.shape(n, target)
        if op in FACTS:
            return self.fact(n)
        return getattr(self, "op_" + op)(n, target)

    def bind(self, n, **spec):
        """Match call arguments to parameters. spec: name=(type, default)."""
        names, out = list(spec), {}
        if len(n.b) > len(names):
            raise SpritaError(n.line, f"{n.a} takes {len(names)} values: {', '.join(names)}")
        given = dict(zip(names, n.b))
        for k, v in n.c.items():
            if k not in spec:
                raise SpritaError(v.line, f'{n.a} has no option "{k}"' + suggest(k, names))
            if k in given:
                raise SpritaError(v.line, f'{n.a} got "{k}" twice')
            given[k] = v
        for k, (typ, default) in spec.items():
            if k in given:
                out[k] = self.cast(n.a, k, typ, given[k])
            elif default is REQUIRED:
                raise SpritaError(n.line, f'{n.a} is missing "{k}". It takes: {", ".join(names)}')
            else:
                out[k] = default
        return out

    def cast(self, op, key, typ, node):
        def bad(what):
            return SpritaError(node.line, f'{op}: "{key}" must be {what}')
        if isinstance(typ, tuple):      # one of these bare words
            word = node.a if node.kind in ("name", "str") else None
            if word not in typ:
                raise bad("one of " + ", ".join(typ))
            return word
        if typ == "word":
            if node.kind == "attr" and node.a.kind == "name":
                return f"{node.a.a}.{node.b}"
            if node.kind not in ("name", "str"):
                raise bad("a joint name")
            return node.a
        v = self.value(node)
        if typ == "size":
            if type(v) is not int or not 1 <= v <= MAX_SIZE:
                raise bad(f"a whole number from 1 to {MAX_SIZE}")
        elif typ == "point":
            if not (isinstance(v, list) and len(v) == 2 and all(type(c) is int for c in v)):
                raise bad("a point of whole numbers such as (3, 4)")
            if max(map(abs, v)) > 4 * MAX_SIZE:
                raise bad("closer to the sprite")
            return tuple(v)
        elif typ == "points":
            if not (isinstance(v, list) and len(v) >= 3 and all(
                    isinstance(p, list) and len(p) == 2 and all(type(c) is int and abs(c) <= 4 * MAX_SIZE for c in p)
                    for p in v)):
                raise bad("a list of at least 3 points such as [(0, 0), (4, 0), (2, 3)]")
            return [tuple(p) for p in v]
        elif typ == "color":
            if not isinstance(v, Color):
                raise bad("a colour name from the palette")
        elif typ == "part":
            if not isinstance(v, Part):
                raise bad("a sprite")
        elif typ == "flag":
            if not isinstance(v, bool):
                raise bad("true or false")
        elif typ == "text":
            if not isinstance(v, str):
                raise bad("text")
        return v

    # ---- colours

    def op_palette(self, n, _):
        for name, node in n.c.items():
            v = self.value(node)
            tones = v if isinstance(v, list) else [v]
            if not tones or not all(isinstance(t, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", t) for t in tones):
                raise SpritaError(node.line, f'colour "{name}" must be "#rrggbb" or a list of them, dark to light')
            if name in OPS:
                raise SpritaError(node.line, f'"{name}" is an operation, choose another colour name')
            self.palette[name] = [t.lower() for t in tones]

    def op_keys(self, n, _):
        for name, node in n.c.items():
            if len(name) != 1:
                raise SpritaError(node.line, f'key "{name}" must be a single letter')
            if node.kind == "str" and re.fullmatch(r"#[0-9a-fA-F]{6}", node.a):
                self.palette[node.a] = [node.a.lower()]
                self.keys[name] = Color(node.a)
            else:
                self.keys[name] = self.cast("keys", name, "color", node)

    def op_swap(self, n, target):
        ramps = {}
        for old, node in n.c.items():
            if old not in self.palette:
                raise SpritaError(node.line, f'unknown colour "{old}"' + suggest(old, self.palette))
            ramps[old] = self.cast("swap", old, "color", node)

        def recolor(c):
            new = ramps.get(c.ramp) if c else None
            return Color(new.ramp, c.tone if new.tone is None else new.tone) if new else c

        def go(p):
            return replace(p, px={k: recolor(c) for k, c in p.px.items()}, outline=recolor(p.outline),
                           kids=tuple((go(k), *rest) for k, *rest in p.kids))
        return go(target)

    # ---- shapes

    def shape(self, n, target):
        op, at = n.a, ("point", (0, 0))
        if op in ("rect", "ellipse"):
            a = self.bind(n, w=("size", REQUIRED), h=("size", REQUIRED), color=("color", REQUIRED), at=at)
            w, h = a["w"], a["h"]
            pts = [(x, y) for x in range(w) for y in range(h) if op == "rect"
                   or (2 * x + 1 - w) ** 2 * h * h + (2 * y + 1 - h) ** 2 * w * w <= w * w * h * h]
            px = dict.fromkeys(pts, a["color"])
        elif op == "line":
            a = self.bind(n, start=("point", REQUIRED), end=("point", REQUIRED), color=("color", REQUIRED),
                          width=("size", 1), at=at)
            px = {(x + i, y + j): a["color"] for x, y in line_points(a["start"], a["end"])
                  for i in range(a["width"]) for j in range(a["width"])}
        elif op == "poly":
            a = self.bind(n, points=("points", REQUIRED), color=("color", REQUIRED), at=at)
            px = dict.fromkeys(poly_points(a["points"]), a["color"])
        else:
            a = self.bind(n, grid=("text", REQUIRED), at=at)
            node = n.b[0] if n.b else n.c["grid"]
            px = self.grid(a["grid"], node.line)
        dx, dy = a["at"]
        px = {(x + dx, y + dy): c for (x, y), c in px.items()}
        if target is None:
            return Part(px=px)
        if target.kids:     # drawn on top of a joined sprite
            return replace(target, kids=target.kids + ((Part(px=px), 0, 0, None, (), False),))
        return replace(target, px={**target.px, **px})

    def grid(self, text, line):
        rows = [(line + i, r.strip()) for i, r in enumerate(text.split("\n"))]
        rows = [r for r in rows if r[1]]
        if not rows:
            raise SpritaError(line, "rows is empty")
        px = {}
        for y, (ln, row) in enumerate(rows):
            for x, ch in enumerate(row):
                if ch == ".":
                    continue
                if ch not in self.keys:
                    raise SpritaError(ln, f'"{ch}" is not defined in keys(...)')
                px[x, y] = self.keys[ch]
        return px

    # ---- combining

    def op_add(self, n, target):
        a = self.bind(n, part=("part", REQUIRED), at=("point", (0, 0)))
        kid, (dx, dy) = a["part"], a["at"]
        self.no_finish(n, kid)
        if target.kids or kid.kids:
            return self.limit(n, replace(target, kids=target.kids + ((kid, dx, dy, None, (), False),)))
        px = {(x + dx, y + dy): c for (x, y), c in kid.px.items()}
        joints = {k: move(j, dx, dy) for k, j in kid.joints.items()}
        return replace(target, px={**target.px, **px}, joints={**joints, **target.joints})

    def op_cut(self, n, target):
        a = self.bind(n, part=("part", REQUIRED), at=("point", (0, 0)))
        if target.kids:
            raise SpritaError(n.line, "cut works on a single part, use it before attach")
        dx, dy = a["at"]
        gone = {(x + dx, y + dy) for x, y in all_points(a["part"])}
        return replace(target, px={p: c for p, c in target.px.items() if p not in gone})

    def op_mirror(self, n, target):
        self.bind(n)
        if target.kids:
            raise SpritaError(n.line, "mirror works on a single part, use it before attach")
        x0, _, x1, _ = bbox(target.px)
        px = {p: c for p, c in target.px.items() if 2 * p[0] + 1 <= x0 + x1}
        px.update({(x0 + x1 - 1 - x, y): c for (x, y), c in px.items()})
        return replace(target, px=px)

    def op_flip(self, n, target):
        a = self.bind(n, axis=(("x", "y"), "x"))
        i = 0 if a["axis"] == "x" else 1

        def go(p):      # returns flipped part and s, where new = s - old
            own = all_points(p)
            s = bbox(own)[i] + bbox(own)[i + 2] - 1 if own else 0
            kids = []
            for kid, dx, dy, *rest in p.kids:
                k, ks = go(kid)
                off = [dx, dy]
                off[i] = s - off[i] - ks
                kids.append((k, *off, *rest))
            fl = lambda q: tuple(s - v if j == i else v for j, v in enumerate(q))
            joints = {k: flip_joint(j, i, s) for k, j in p.joints.items()}
            return replace(p, px={fl(q): c for q, c in p.px.items()}, joints=joints, kids=tuple(kids)), s
        return go(target)[0]

    # ---- joints

    def op_joint(self, n, target):
        if n.b or not n.c:
            raise SpritaError(n.line, "joint needs names, as in: joint(neck=top, hand=(9, 4))")
        joints = dict(target.joints)
        pts = all_points(target)
        for name, node in n.c.items():
            if node.kind == "name" and node.a in ANCHORS:
                x0, y0, x1, y1 = bbox(pts)
                w = node.a
                # doubled coordinates: edge position, and the pixel centre just inside
                x2, ix = (2 * x0, 2 * x0 + 1) if "left" in w else (2 * x1, 2 * x1 - 1) if "right" in w else (x0 + x1,) * 2
                y2, iy = (2 * y0, 2 * y0 + 1) if "top" in w else (2 * y1, 2 * y1 - 1) if "bottom" in w else (y0 + y1,) * 2
                joints[name] = ("edge", x2, y2, ix, iy)
            elif node.kind == "name":
                raise SpritaError(node.line, f'joint "{name}": unknown position "{node.a}"' + suggest(node.a, ANCHORS))
            else:
                x, y = self.cast("joint", name, "point", node)
                joints[name] = ("pixel", 2 * x + 1, 2 * y + 1, 2 * x + 1, 2 * y + 1)
        return replace(target, joints=joints)

    def op_attach(self, n, target):
        a = self.bind(n, part=("part", REQUIRED), joint=("word", REQUIRED), to=("word", None),
                      snap=(("left", "right", "up", "down"), None), behind=("flag", False))
        kid, jname, to = a["part"], a["joint"], a["to"] or a["joint"]
        self.no_finish(n, kid)
        node = n.b[0] if n.b else n.c["part"]
        kname = node.a if node.kind == "name" else (kid.names or ("part",))[0]
        mine, _ = self.find_joint(n, kid, kname, jname)
        base, carriers = self.find_joint(n, target, (target.names or ("sprite",))[0], to)
        if mine[0] == base[0]:
            d = [base[1] - mine[1], base[2] - mine[2]]
        else:
            d = [base[3] - mine[3], base[4] - mine[4]]
        if d[0] % 2 and d[1] % 2:
            raise SpritaError(n.line, f'"{kname}" would sit on half a pixel in both directions. Use a joint at a pixel such as (3, 4) '
                                      "on both parts, or change its width and height by 1")
        for i, (lo, hi) in enumerate((("left", "right"), ("up", "down"))):
            if d[i] % 2:
                if a["snap"] not in (lo, hi):
                    raise SpritaError(n.line, f'"{kname}" would sit on half a pixel ({"horizontally" if i == 0 else "vertically"}). '
                                              f"Add snap={lo} or snap={hi}, or change a size by 1")
                d[i] += -1 if a["snap"] == lo else 1
        out = replace(target, kids=target.kids + ((kid, d[0] // 2, d[1] // 2, jname, carriers, a["behind"]),))
        return self.limit(n, out)

    def find_joint(self, n, part, label, name):
        owner, _, jname = name.rpartition(".")
        hits, seen = [], []

        def go(p, dx, dy, used, path):
            for k, j in p.joints.items():
                if k != used:
                    seen.append(k)
                    if k == jname and (not owner or owner in p.names):
                        hits.append((move(j, dx, dy), path))
            for kid, kx, ky, u, carriers, _ in p.kids:
                go(kid, dx + kx, dy + ky, u, path + carriers + (kid.names,))
        go(part, 0, 0, None, ())
        if not hits:
            has = ", ".join(dict.fromkeys(seen)) or "no joints"
            raise SpritaError(n.line, f'"{label}" has no joint "{name}". It has: {has}')
        if len({h[0] for h in hits}) > 1:
            raise SpritaError(n.line, f'"{label}" has several joints called "{name}". Write to=part.{jname}')
        return hits[0]

    def no_finish(self, n, kid):
        for what in ("outline", "anim"):
            if getattr(kid, what):
                what = "animate" if what == "anim" else what
                raise SpritaError(n.line, f"{n.a}: the added part already has {what}. Use {what} once, on the finished sprite")

    def limit(self, n, part):
        if sum(1 for _ in walk(part)) > MAX_PARTS:
            raise SpritaError(n.line, f"more than {MAX_PARTS} parts")
        return part

    # ---- finishing

    def op_outline(self, n, target):
        return replace(target, outline=self.bind(n, color=("color", REQUIRED))["color"])

    def op_canvas(self, n, _):
        a = self.bind(n, w=("size", REQUIRED), h=("size", REQUIRED), align=(ANCHORS, None))
        if self.canvas:
            raise SpritaError(n.line, "canvas is already set, use it once")
        self.canvas = (a["w"], a["h"], a["align"])

    def known_part(self, n, target, name):
        names = {x for p, _, _ in walk(target) if p is not target for x in p.names}
        if name not in names:
            raise SpritaError(n.line, f'no attached part is called "{name}"' + suggest(name, names))

    def edit_kids(self, part, name, change):
        kids = []
        for kid, *rest in part.kids:
            if name in kid.names:
                kids += change(kid, rest)
            else:
                kids.append((self.edit_kids(kid, name, change), *rest))
        return replace(part, kids=tuple(kids))

    def op_remove(self, n, target):
        for node in n.b:
            name = self.cast("remove", "part", "word", node)
            self.known_part(n, target, name)
            target = self.edit_kids(target, name, lambda kid, rest: [])
        return target

    def op_replace(self, n, target):
        """Put a new part on the same joint. It keeps the old name, so animate still finds it."""
        for name, node in n.c.items():
            new = self.cast("replace", name, "part", node)
            self.no_finish(n, new)
            self.known_part(n, target, name)

            def change(kid, rest):
                dx, dy, used, carriers, behind = rest
                if used:
                    a, b = kid.joints[used.rpartition(".")[2]], self.find_joint(n, new, name, used)[0]
                    i = 1 if a[0] == b[0] else 3
                    d = (a[i] - b[i], a[i + 1] - b[i + 1])
                    if d[0] % 2 or d[1] % 2:
                        raise SpritaError(n.line, f'the new "{name}" would sit on half a pixel, change its size by 1 or its joint')
                    dx, dy = dx + d[0] // 2, dy + d[1] // 2
                return [(replace(new, names=new.names + kid.names), dx, dy, used, carriers, behind)]
            target = self.edit_kids(target, name, change)
        return target

    def moves(self, n, kwargs):
        out, fps, length = {}, 6, None
        for name, node in kwargs.items():
            v = self.value(node)
            if name == "fps":
                if type(v) is not int or not 1 <= v <= 60:
                    raise SpritaError(node.line, "fps must be a whole number from 1 to 60")
                fps = v
                continue
            steps = [tuple(s) if isinstance(s, list) else (0, s) for s in v] if isinstance(v, list) else []
            if not steps or not all(len(s) == 2 and all(type(c) is int for c in s) for s in steps):
                raise SpritaError(node.line, f'"{name}" needs one step per frame: pixels down such as [0, 1, 1, 0], or (x, y) pairs')
            if length not in (None, len(steps)):
                raise SpritaError(node.line, f'"{name}" has {len(steps)} frames, the others have {length}')
            length = len(steps)
            out[name] = steps
        return out, fps

    def op_animate(self, n, target):
        if n.b:
            raise SpritaError(n.line, "animate needs part names, as in: animate(head=[0, 1, 1, 0], fps=6)")
        moves, fps = self.moves(n, n.c)
        names = {x for p, _, _ in walk(target) for x in p.names}
        for name in moves:
            if name not in names:
                raise SpritaError(n.line, f'no attached part is called "{name}"' + suggest(name, names))
        anim = {**target.anim, **moves}
        if len({len(v) for v in anim.values()}) > 1:
            raise SpritaError(n.line, "all animate lists need the same number of frames")
        return replace(target, anim=anim, fps=fps)

    def op_frames(self, n, _):
        parts = [self.cast("frames", "sprite", "part", a) for a in n.b]
        if not parts or set(n.c) - {"fps"}:
            raise SpritaError(n.line, "write frames as: frames(a, b, c, fps=6)")
        return Frames(tuple(parts), self.moves(n, n.c)[1])

    # ---- facts

    def fact(self, n):
        part = self.bind(n, sprite=("part", REQUIRED))["sprite"]
        frame = self.render(part, n.line)[0]
        pts = {(x, y) for y, row in enumerate(frame) for x, c in enumerate(row) if c}
        if n.a == "pieces":
            return len(components(pts))
        if n.a == "colors":
            return len({c for row in frame for c in row if c})
        if n.a == "size":
            return [len(frame[0]), len(frame)]
        x0, _, x1, _ = bbox(pts)
        return all((x0 + x1 - 1 - x, y) in pts for x, y in pts)

    # ---- drawing

    def draw(self, part, anim, step):
        out = {}

        def shift(names, dx, dy):
            for name in names:
                if step is not None and name in anim:
                    dx, dy = dx + anim[name][step][0], dy + anim[name][step][1]
            return dx, dy

        def go(p, dx, dy):
            dx, dy = shift(p.names, dx, dy)
            def draw_kids(which):
                for kid, kx, ky, _, carriers, behind in which:
                    cx, cy = dx, dy
                    for names in carriers:
                        cx, cy = shift(names, cx, cy)
                    go(kid, cx + kx, cy + ky)
            draw_kids([k for k in reversed(p.kids) if k[5]])
            for (x, y), c in shade(p.px, self.palette).items():
                out[x + dx, y + dy] = c
            draw_kids([k for k in p.kids if not k[5]])
        go(part, 0, 0)
        if part.outline:
            ink = shade({(0, 0): part.outline}, self.palette)[0, 0]
            for x, y in list(out):
                for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    out.setdefault(q, ink)
        return out

    def render(self, val, line, canvas=None):
        if isinstance(val, Frames):
            frames = [f for p in val.parts for f in self.render(p, line, canvas)]
            if len({(len(f), len(f[0])) for f in frames}) > 1:
                raise SpritaError(line, "all frames must have the same size")
            return frames
        still = self.draw(val, {}, None)
        if not still:
            raise SpritaError(line, "the sprite is empty")
        count = len(next(iter(val.anim.values()))) if val.anim else 0
        drawn = [self.draw(val, val.anim, i) for i in range(count)] or [still]
        if canvas:
            w, h, align = canvas
            x0, y0, x1, y1 = bbox(still)
            ox = oy = 0
            if align:
                ox = -x0 if "left" in align else w - x1 if "right" in align else (w - (x1 - x0)) // 2 - x0
                oy = -y0 if "top" in align else h - y1 if "bottom" in align else (h - (y1 - y0)) // 2 - y0
        else:
            x0, y0, x1, y1 = bbox([p for d in drawn for p in d])
            w, h, ox, oy = x1 - x0, y1 - y0, -x0, -y0
            if max(w, h) > MAX_SIZE:
                raise SpritaError(line, f"the sprite is {w}x{h}, the limit is {MAX_SIZE}x{MAX_SIZE}")
        frames = []
        for i, d in enumerate(drawn):
            x0, y0, x1, y1 = bbox(d)
            over = {"left": -(x0 + ox), "top": -(y0 + oy), "right": x1 + ox - w, "bottom": y1 + oy - h}
            over = [f"{v} px at the {k}" for k, v in over.items() if v > 0]
            if over:
                where = f"frame {i + 1}" if count else "the sprite"
                raise SpritaError(line, f"{where} is {x1 - x0}x{y1 - y0} with outline and does not fit the "
                                        f"{w}x{h} canvas: {', '.join(over)}" + ("" if align else
                                        ". Move the first part with at=(x, y), or use canvas(w, h, align=bottom)"))
            frames.append([[d.get((x - ox, y - oy)) for x in range(w)] for y in range(h)])
        return frames


def move(j, dx, dy):
    return (j[0], j[1] + 2 * dx, j[2] + 2 * dy, j[3] + 2 * dx, j[4] + 2 * dy)


def flip_joint(j, i, s):
    j = list(j)
    for k in (1 + i, 3 + i):
        j[k] = 2 * (s + 1) - j[k]
    return tuple(j)


def line_points(a, b):
    (x, y), (x1, y1) = a, b
    dx, dy = abs(x1 - x), -abs(y1 - y)
    sx, sy, err, out = 1 if x < x1 else -1, 1 if y < y1 else -1, dx + dy, []
    while True:
        out.append((x, y))
        if (x, y) == (x1, y1):
            return out
        e2 = 2 * err
        if e2 >= dy:
            err, x = err + dy, x + sx
        if e2 <= dx:
            err, y = err + dx, y + sy


def poly_points(pts):
    edges = list(zip(pts, pts[1:] + pts[:1]))
    out = {p for a, b in edges for p in line_points(a, b)}
    x0, y0, x1, y1 = bbox(pts)
    for y in range(y0, y1):
        for x in range(x0, x1):
            inside = False
            for (ax, ay), (bx, by) in edges:
                if (ay > y) != (by > y):
                    # x < ax + (y - ay) * (bx - ax) / (by - ay), without fractions
                    lhs, rhs = (x - ax) * (by - ay), (y - ay) * (bx - ax)
                    inside ^= lhs < rhs if by > ay else lhs > rhs
            if inside:
                out.add((x, y))
    return out


def run(src):
    try:
        return Engine(src).run()
    except RecursionError:
        raise SpritaError(1, "the script is nested too deeply") from None


def summary(res):
    f = res.frames[0]
    pts = {(x, y) for y, row in enumerate(f) for x, c in enumerate(row) if c}
    colors = {c for fr in res.frames for row in fr for c in row if c}
    extra = f" frames={len(res.frames)}" if len(res.frames) > 1 else ""
    return f"OK {res.name} {len(f[0])}x{len(f)} colors={len(colors)} pieces={len(components(pts))}{extra}"


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as fh:
        source = fh.read()
    try:
        result = run(source)
    except SpritaError as e:
        sys.exit(str(e))
    print(summary(result))
    if len(sys.argv) > 2:
        from PIL import Image
        size = (len(result.frames[0][0]), len(result.frames[0]))
        images = []
        for fr in result.frames:
            im = Image.new("RGBA", size)
            im.putdata([(*bytes.fromhex(c[1:]), 255) if c else (0, 0, 0, 0) for row in fr for c in row])
            images.append(im)
        more = {"save_all": True, "append_images": images[1:], "duration": 1000 // result.fps, "loop": 0,
                "disposal": 2} if len(images) > 1 else {}
        images[0].save(sys.argv[2], **more)
