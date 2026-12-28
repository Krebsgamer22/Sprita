"""Run: python prototype/test_sprita.py"""
import pathlib
import unittest

from sprita import SpritaError, run

PAL = 'palette(ink="#000000", red=["#110000", "#220000", "#330000"], blue=["#000011", "#000022", "#000033"])\nkeys(k=ink, r=red.mid, R=red)\n'
D, M, L, K = "#110000", "#220000", "#330000", "#000000"
KNIGHT = pathlib.Path(__file__).with_name("knight.sprita").read_text(encoding="utf-8")


def frames(body):
    return run(PAL + body).frames


def ascii_art(frame, table=None):
    table = table or {D: "d", M: "m", L: "l", K: "k", None: "."}
    return ["".join(table.get(c, "?") for c in row) for row in frame]


class Tests(unittest.TestCase):
    def art(self, body, *want):
        self.assertEqual(ascii_art(frames(body)[0]), list(want))

    def err(self, body, text):
        with self.assertRaises(SpritaError) as e:
            frames(body)
        self.assertIn(text, str(e.exception))

    def test_shading(self):
        self.art("a = rect(4, 3, red)", "lllm", "lmmd", "mddd")

    def test_enclosed_detail_does_not_change_shading(self):
        self.art("a = rect(5, 5, red) | rect(1, 1, ink, at=(2, 2))", "llllm", "lmmmd", "lmkmd", "lmmmd", "mdddd")

    def test_rows_dot_keeps(self):
        self.art('a = rect(3, 2, red.dark) | rows("""\n k.r\n .k.\n""")', "kdm", "dkd")

    def test_shapes(self):
        self.art("a = ellipse(4, 4, ink)", ".kk.", "kkkk", "kkkk", ".kk.")
        self.art("a = line((0, 0), (2, 2), ink)", "k..", ".k.", "..k")
        self.art("a = poly([(0, 0), (4, 0), (2, 2)], ink)", "kkkkk", ".kkk.", "..k..")

    def test_combine(self):
        self.art("a = rect(3, 3, ink) | cut(rect(1, 1, ink), at=(1, 1))", "kkk", "k.k", "kkk")
        self.art('a = rows("""\nkr..\n.k.k""") | mirror()', "kmmk", ".kk.")
        self.art('a = rows("""\nkr\n""") | flip()', "mk")

    def test_attach_edges_touch(self):
        self.art("b = rect(4, 1, ink) | joint(n=top)\nh = rect(2, 1, red.mid) | joint(n=bottom)\na = b | attach(h, n)",
                 ".mm.", "kkkk")

    def test_half_pixel_and_snap(self):
        s = "b = rect(12, 1, ink) | joint(n=top)\nh = rect(5, 1, red.mid) | joint(n=bottom)\n"
        self.err(s + "a = b | attach(h, n)", "half a pixel")
        self.err(s + "a = b | attach(h, n, snap=up)", "half a pixel")
        self.art(s + "a = b | attach(h, n, snap=left)", "...mmmmm....", "k" * 12)
        self.art(s + "a = b | attach(h, n, snap=right)", "....mmmmm...", "k" * 12)

    def test_nested_joint_and_flip(self):
        s = ("b = rect(3, 1, ink) | joint(n=(2, 0))\nh = rect(1, 2, red.mid) | joint(n=(0, 1), t=top)\n"
             "p = rect(1, 1, red.dark) | joint(t=bottom)\na = b | attach(h, n) | attach(p, t)")
        self.art(s, "..d", "..m", "kkm")
        self.art(s + " | flip()", "d..", "m..", "mkk")

    def test_outline_canvas_order(self):
        want = [".....", "..k..", ".kmk.", "..k.."]
        self.art("a = rect(1, 1, red.mid) | outline(ink) | canvas(5, 4, align=bottom)", *want)
        self.art("a = rect(1, 1, red.mid) | canvas(5, 4, align=bottom) | outline(ink)", *want)

    def test_swap_after_finish(self):
        f = frames("a = rect(2, 2, red) | outline(ink) | swap(red=blue)")[0]
        self.assertEqual({c for r in f for c in r if c}, {K, "#000022", "#000033", "#000011"})

    def test_animation_moves_children_and_canvas_is_stable(self):
        s = ("b = rect(2, 2, ink) | joint(n=top)\nh = rect(2, 1, red.mid) | joint(n=bottom, t=top)\n"
             "p = rect(2, 1, red.dark) | joint(t=bottom)\na = b | attach(h, n) | attach(p, t) | canvas(2, 5, align=bottom)")
        f = frames(s + " | animate(h=[0, 1])")
        self.assertEqual([ascii_art(x) for x in f], [["..", "dd", "mm", "kk", "kk"], ["..", "..", "dd", "mm", "kk"]])
        self.err(s + " | animate(h=[0, -2])", "frame 2")
        self.err(s + " | animate(hh=[0, 1])", 'did you mean "h"')

    def test_errors(self):
        self.err("a = rect(2, 2, rde)", 'line 3: unknown name "rde", did you mean "red"?')
        self.err('a = rows("""\nkkk\nkk\n""")', "line 5: row 2 is 2 wide, row 1 is 3")
        self.err("a = rect(9, 2, ink) | canvas(8, 8)", "does not fit")
        self.err("b = rect(2, 2, ink) | joint(neck=top)\na = b | attach(b, nek)", 'has no joint "nek". It has: neck')
        self.err('a = rect(1, 1, ink) | rect(1, 1, ink, at=(3, 0))\nassert pieces(a) == 1, "floats"', "floats (left side is 2)")
        self.err("a = rect(2, 2, ink", "expected")
        self.err("a = elipse(2, 2, ink)", 'did you mean "ellipse"')

    def test_facts(self):
        frames("a = rect(3, 2, red) | canvas(4, 4)\nassert size(a) == (4, 4)\nassert symmetric(a)\nassert colors(a) == 3")

    def test_knight(self):
        res = run(KNIGHT)
        self.assertEqual((len(res.frames), len(res.frames[0]), len(res.frames[0][0])), (4, 28, 28))
        self.assertEqual(res.frames[0], res.frames[3])
        self.assertNotEqual(res.frames[0], res.frames[1])
        self.assertEqual(run(KNIGHT).frames, res.frames)


if __name__ == "__main__":
    unittest.main()
