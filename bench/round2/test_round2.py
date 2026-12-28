"""Checks round 2 without calling a model. Run: python bench/round2/test_round2.py"""
import unittest

from tasks2 import SERIES, compare, expected
from run2 import build, formats, source_path


class Tests(unittest.TestCase):
    def test_every_state_draws_and_every_step_changes_the_image(self):
        for name, (char, steps) in SERIES.items():
            for skip in [None, *(s[0] for s in steps)]:     # also with one failed step
                on = set()
                for s in steps:
                    if s[0] == skip or any(n not in on for n in s[2:]):
                        continue
                    before = expected(char, on)
                    on.add(s[0])
                    self.assertTrue(compare(before, expected(char, on)), (name, s[0], skip))

    def test_outline_rule_and_grid_round_trip(self):
        ink = "#1b1630"
        for char, steps in SERIES.values():
            for f in expected(char, {s[0] for s in steps}):
                self.assertEqual(formats.from_grid(formats.to_grid([f])), [f])
                h, w = len(f), len(f[0])
                for y in range(h):
                    for x in range(w):
                        if f[y][x] not in (None, ink):
                            self.assertTrue(all(0 <= x + a < w and 0 <= y + b < h and f[y + b][x + a]
                                                for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))))

    def test_compare_finds_one_pixel(self):
        a, b = expected("crab", set()), expected("crab", set())
        self.assertEqual(compare(a, b), [])
        b[0][3][3] = "#000000"
        self.assertEqual(len(compare(b, a)), 1)

    def test_sources_match_the_reference(self):
        for char in ("knight", "crab"):
            for fmt in formats.FORMATS:
                for run in (1, 2, 3):
                    p = source_path(char, fmt, run)
                    if p.exists():
                        self.assertEqual(compare(build(fmt, p.read_text(encoding="utf-8")), expected(char, set())), [], p.name)


if __name__ == "__main__":
    unittest.main()
