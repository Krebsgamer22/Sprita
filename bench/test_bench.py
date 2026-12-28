"""Checks the benchmark itself, without calling a model. Run: python bench/test_bench.py"""
import copy
import unittest

from formats import Bad, build, extract, from_python, to_grid
from references import REFS
from tasks import BASE, GUARD, TASKS, score


def as_python(frames):
    """The same pixels as a Pillow script."""
    return f"""from PIL import Image
frames = []
for rows in {frames!r}:
    im = Image.new("RGBA", (len(rows[0]), len(rows)), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c: im.putpixel((x, y), (int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16), 255))
    frames.append(im)
"""


class Tests(unittest.TestCase):
    def test_every_task_is_solvable_in_every_format(self):
        for t in TASKS:
            frames = build("sprita", REFS[t.id])
            for fmt, src in (("sprita", REFS[t.id]), ("grid", to_grid(frames)), ("python", as_python(frames))):
                with self.subTest(t.id, fmt=fmt):
                    self.assertEqual(score(t, build(fmt, src)), [])

    def test_edit_sources_are_identical_and_not_already_solved(self):
        for fmt, src in GUARD.items():
            self.assertEqual(build(fmt, src), [BASE], fmt)
        for t in TASKS:
            if t.source:
                self.assertTrue(score(t, [BASE]))

    def test_python_edits(self):
        by = {t.id: t for t in TASKS}
        src = GUARD["python"]
        tall = src.replace("block(7, 12, 10, 6, RED)", "block(7, 10, 10, 8, RED)").replace("(8, 6, 8, 2, HAIR)", "(8, 4, 8, 2, HAIR)") \
            .replace("block(8, 8, 8, 4", "block(8, 6, 8, 4").replace("(10, 9, 1, 2", "(10, 7, 1, 2").replace("(13, 9, 1, 2", "(13, 7, 1, 2")
        self.assertEqual(score(by["taller"], build("python", tall)), [])
        green = src.replace('["#7d2140", "#c73b50", "#f2776b"]', '["#24483a", "#4f8a4d", "#a5cf6b"]').replace("(13, 9, 1, 2", "(13, 10, 1, 1")
        self.assertEqual(score(by["recolor"], build("python", green)), [])

    def test_broken_images_fail(self):
        for t in TASKS:
            good = build("sprita", REFS[t.id])
            ink = "#1b1630"
            y = next(i for i, r in enumerate(good[0]) if any(r))
            x = next(i for i, c in enumerate(good[0][y]) if c)

            def change(fn):
                f = copy.deepcopy(good)
                for fr in f:
                    fn(fr)
                return score(t, f)
            with self.subTest(t.id):
                self.assertTrue(change(lambda f: f[y].__setitem__(x, "#123456")))
                self.assertTrue(change(lambda f: f[y].__setitem__(x, "partial")))
                self.assertTrue(change(lambda f: f.pop()))
                self.assertTrue(change(lambda f: [r.__setitem__(slice(None), [None] * len(r)) for r in f]))
                self.assertTrue(score(t, good * 2))
                self.assertTrue(change(lambda f: [r.__setitem__(i, t.colors[list(t.colors)[1]][0])
                                                  for r in f for i, c in enumerate(r) if c == ink]))

    def test_answers(self):
        self.assertEqual(extract("hi\n```\nabc\n```\n", None), "abc\n")
        self.assertEqual(extract("```\n<<<<\nb\n====\nx\n>>>>\n```", "a\nb\nc\n"), "a\nx\nc\n")
        self.assertEqual(extract("<<<<\nb\n====\n>>>>\n<<<<\nc\n====\nd\n>>>>", "a\nb\nc\n"), "a\nd\n")
        self.assertEqual(extract("<<<<\nx = 1,\n====\nx = 2,\n>>>>", "x = 1,  # note\n"), "x = 2,  # note\n")
        for bad, base in (("nothing", None), ("<<<<\nz\n====\nx\n>>>>", "a\n"), ("<<<<\na\n====\nx\n>>>>", "a\na\n")):
            with self.assertRaises(Bad):
                extract(bad, base)

    def test_unsafe_python_is_refused(self):
        for src in ("import os", "from PIL import ImageGrab", "open('x')", "().__class__", "import PIL.Image as I\nI.open('x')",
                    "__import__('os')", "from PIL.Image import open as o", "import subprocess", "getattr(1, 'x')"):
            with self.subTest(src), self.assertRaisesRegex(Bad, "not allowed"):
                from_python(src)
        with self.assertRaisesRegex(Bad, "line 2: ZeroDivisionError"):
            from_python("a = 1\n1/0")
        with self.assertRaisesRegex(Bad, "größe"):
            from_python("raise ValueError('größe → 3')")


if __name__ == "__main__":
    unittest.main()
