"""Run: python prototype/test_sprita2.py. Covers what version 2 changed."""
import unittest

from sprita2 import SpritaError, run

PAL = 'canvas(6, 5)\npalette(ink="#000000", red=["#110000", "#220000", "#330000"])\nkeys(k=ink, r=red.mid)\n'
NAMES = {"#110000": "d", "#220000": "m", "#330000": "l", "#000000": "k", None: "."}
BASE = """body = rect(4, 2, ink, at=(1, 3)) | joint(n=top, hand=(3, 3))
hat = rect(2, 1, red.dark) | joint(n=bottom)
rod = rect(1, 2, red.mid) | joint(g=(0, 1))
man = body | attach(hat, n) | attach(rod, g, to=hand)
"""


class Tests(unittest.TestCase):
    def art(self, body, *frames, pal=PAL):
        got = [["".join(NAMES[c] for c in r) for r in f] for f in run(pal + body).frames]
        self.assertEqual(got, [f.split() for f in frames])

    def err(self, body, text, pal=PAL):
        with self.assertRaises(SpritaError) as e:
            run(pal + body)
        self.assertIn(text, str(e.exception))

    def test_canvas(self):
        self.art("a = rect(1, 1, ink, at=(1, 2))", "...... ...... .k.... ...... ......")
        self.art("a = rect(2, 1, ink)", "...... ...... ...... ...... ..kk..", pal=PAL.replace("6, 5)", "6, 5, align=bottom)"))
        self.err("a = rect(1, 1, ink)", "canvas size is missing", pal=PAL[13:])
        self.err("a = rect(1, 1, ink) | canvas(4, 4)", "line of its own")
        self.err("a = rect(3, 1, ink) | outline(ink)", "Move the first part")
        self.art("a = rect(1, 1, ink)\nassert size(a) == (1, 1)", "k..... ...... ...... ...... ......")

    def test_uneven_rows(self):
        self.art('a = rows("""\n..k\nkr\n...k.r""")', "..k... km.... ...k.m ...... ......")

    def test_keys_hex(self):
        self.art('keys(z="#110000")\na = rows("z")', "d..... ...... ...... ...... ......")

    def test_attach_variants(self):
        man = "...... ...... ..dm.. .kkmk. .kkkk."
        self.art(BASE, man)
        self.art(BASE + "b = man | remove(hat)", man.replace("..dm..", "...m.."))
        self.art(BASE + "big = rect(4, 2, red.dark) | joint(n=bottom)\nb = man | replace(hat=big)",
                 "...... .dddd. .ddmd. .kkmk. .kkkk.")
        self.art(BASE + "big = rect(4, 1, red.dark) | joint(n=bottom)\nb = man | replace(hat=big) | animate(hat=[0, -1])",
                 "...... ...... .ddmd. .kkmk. .kkkk.", "...... .dddd. ...m.. .kkmk. .kkkk.")
        self.err(BASE + "odd = rect(3, 1, ink) | joint(n=bottom)\nb = man | replace(hat=odd)", "half a pixel")
        self.err(BASE + "b = man | remove(hut)", 'did you mean "hat"')

    def test_half_pixel_in_both_directions(self):
        self.err("a = rect(4, 4, ink) | joint(p=center)\nb = rect(1, 1, ink) | joint(p=center)\nc = a | attach(b, p, snap=up)",
                 "in both directions")

    def test_behind(self):
        self.art("a = rect(2, 1, ink, at=(1, 1)) | joint(p=(1, 1))\nb = rect(3, 1, red.mid) | joint(p=(0, 0))\n"
                 "c = a | attach(b, p, behind=true)", "...... .kkm.. ...... ...... ......")

    def test_frames_join_animations(self):
        a = "...... ...... ..dm.. .kkmk. .kkkk."
        self.art(BASE + "i = man | animate(hat=[0, -1])\nf = frames(i, man)", a, "...... ..dd.. ...m.. .kkmk. .kkkk.", a)


if __name__ == "__main__":
    unittest.main()
