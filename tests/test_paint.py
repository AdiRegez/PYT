"""Prüfungen für das Zeichnen der runden Flächen (pyt/paint.py)."""

from __future__ import annotations

import random
import re
import struct
import unittest
import zlib

from .helpers import ROOT

from pyt import paint
from pyt.paint import Shape, color

INK = color("#17171c")
BUTTER = color("#fbe77e")
PAGE = color("#f6f5f0")


def point(rows: list, x: int, y: int) -> tuple:
    return tuple(rows[y][x * 4:x * 4 + 4])


def slow_pixels(width: int, height: int, shapes: list, background=None) -> list:
    """Dieselbe Rechnung wie paint.pixels, aber Punkt für Punkt und ohne Abkürzungen."""
    rows = []
    for y in range(height):
        out = bytearray()
        for x in range(width):
            px, py = x + 0.5, y + 0.5
            red, green, blue, alpha = (background[0], background[1], background[2], 1.0) if background else (0, 0, 0, 0.0)
            for shape in shapes:
                tint = shape.color_at(py)
                cover = shape.coverage(px, py) * (tint[3] if len(tint) > 3 else 1.0)
                if cover <= 0:
                    continue
                rest = alpha * (1 - cover)
                total = cover + rest
                red = (tint[0] * cover + red * rest) / total
                green = (tint[1] * cover + green * rest) / total
                blue = (tint[2] * cover + blue * rest) / total
                alpha = total
            out += bytes((int(red + 0.5), int(green + 0.5), int(blue + 0.5), int(alpha * 255 + 0.5)))
        rows.append(bytes(out))
    return rows


class ModuleTests(unittest.TestCase):
    def test_drawing_needs_nothing_but_the_standard_library(self):
        # Ohne tkinter und ohne Zusatzpakete: So lässt sich das Zeichnen überall prüfen, auch ohne Bildschirm.
        for name in ("paint.py", "look.py"):
            source = (ROOT / "pyt" / name).read_text(encoding="utf-8")
            imported = set(re.findall(r"^(?:from|import) ([a-z_.]+)", source, flags=re.MULTILINE))
            self.assertLessEqual(imported, {"__future__", "dataclasses", "math", "re", "struct", "zlib", ".paint"}, name)


class ColorTests(unittest.TestCase):
    def test_hex_colors_are_read(self):
        self.assertEqual(color("#fbe77e"), (251, 231, 126, 1.0))
        self.assertEqual(color("17171c", 0.5), (23, 23, 28, 0.5))


class ShapeTests(unittest.TestCase):
    def test_pill_is_solid_inside_and_empty_in_the_corners(self):
        rows = paint.pixels(60, 20, [Shape(0, 0, 60, 20, radius=10, fill=BUTTER)])
        self.assertEqual(point(rows, 30, 10), (251, 231, 126, 255))
        self.assertEqual(point(rows, 0, 0)[3], 0)
        self.assertEqual(point(rows, 59, 19)[3], 0)

    def test_edges_are_smoothed(self):
        rows = paint.pixels(40, 40, [Shape(0, 0, 40, 40, radius=20, fill=INK)])
        partly = {point(rows, x, y)[3] for y in range(40) for x in range(40)} - {0, 255}
        self.assertTrue(partly, "am Rand eines Kreises gibt es halb bedeckte Punkte")

    def test_background_makes_the_image_opaque(self):
        rows = paint.pixels(30, 30, [Shape(5, 5, 25, 25, radius=10, fill=INK)], background=PAGE)
        self.assertEqual({point(rows, x, y)[3] for y in range(30) for x in range(30)}, {255})
        self.assertEqual(point(rows, 0, 0), (246, 245, 240, 255))

    def test_later_shapes_cover_earlier_ones(self):
        rows = paint.pixels(40, 20, [
            Shape(0, 0, 40, 20, radius=6, fill=INK),
            Shape(3, 3, 37, 17, radius=3, fill=BUTTER),
        ])
        self.assertEqual(point(rows, 20, 1), (23, 23, 28, 255))  # Rand
        self.assertEqual(point(rows, 20, 10), (251, 231, 126, 255))  # Fläche

    def test_gradient_runs_from_top_to_bottom(self):
        rows = paint.pixels(10, 100, [Shape(0, 0, 10, 100, fill=color("#000000"), fill_bottom=color("#ffffff"))])
        self.assertLess(point(rows, 5, 2)[0], 10)
        self.assertGreater(point(rows, 5, 97)[0], 245)
        self.assertTrue(110 < point(rows, 5, 50)[0] < 145)

    def test_blur_fades_out_gradually(self):
        rows = paint.pixels(80, 20, [Shape(30, 0, 50, 20, fill=INK, blur=24)])
        fade = [point(rows, x, 10)[3] for x in range(50, 64)]
        self.assertEqual(fade, sorted(fade, reverse=True))
        self.assertGreater(fade[0], fade[-1])

    def test_clip_cuts_a_shape_to_the_outline_of_another(self):
        card = Shape(0, 0, 60, 40, radius=14, fill=color("#ffffff"))
        head = Shape(0, 0, 60, 15, fill=BUTTER, clip=card)
        rows = paint.pixels(60, 40, [card, head])
        self.assertEqual(point(rows, 30, 5), (251, 231, 126, 255))  # im Kopf
        self.assertEqual(point(rows, 30, 30), (255, 255, 255, 255))  # darunter
        self.assertEqual(point(rows, 0, 0)[3], 0)  # die runde Ecke bleibt frei, obwohl der Kopf eckig ist

    def test_fast_drawing_matches_the_plain_calculation(self):
        rng = random.Random(11)
        for _trial in range(40):
            width, height = rng.randint(8, 48), rng.randint(8, 40)
            shapes = []
            for _shape in range(rng.randint(1, 4)):
                x0, y0 = rng.uniform(-8, width - 4), rng.uniform(-8, height - 4)
                clip = None
                if rng.random() < 0.4:
                    cx0, cy0 = rng.uniform(-4, width - 6), rng.uniform(-4, height - 6)
                    clip = Shape(cx0, cy0, cx0 + rng.uniform(4, width), cy0 + rng.uniform(4, height),
                                 radius=rng.choice([0, 3, 9, 40]))
                shapes.append(Shape(
                    x0, y0, x0 + rng.uniform(2, width), y0 + rng.uniform(2, height),
                    radius=rng.choice([0, 2.5, 6, 20, 100]),
                    fill=(rng.randint(0, 255), rng.randint(0, 255), rng.randint(0, 255), rng.choice([1.0, 0.5, 0.2])),
                    fill_bottom=rng.choice([None, None, (10, 200, 30, 1.0)]),
                    blur=rng.choice([0, 0, 6, 14]), clip=clip,
                ))
            background = rng.choice([None, PAGE])
            self.assertEqual(
                paint.pixels(width, height, shapes, background), slow_pixels(width, height, shapes, background),
            )


class PngTests(unittest.TestCase):
    def test_png_can_be_read_back(self):
        rows = paint.pixels(12, 7, [Shape(0, 0, 12, 7, radius=3, fill=BUTTER)])
        data = paint.png(12, 7, rows)
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">II", data[16:24]), (12, 7))
        self.assertEqual(data[24:26], bytes((8, 6)))  # 8 Bit je Farbe, mit Deckkraft
        position, packed = 8, b""
        while position < len(data):
            length, kind = struct.unpack(">I4s", data[position:position + 8])
            body = data[position + 8:position + 8 + length]
            self.assertEqual(struct.unpack(">I", data[position + 8 + length:position + 12 + length])[0],
                             zlib.crc32(kind + body) & 0xFFFFFFFF)
            if kind == b"IDAT":
                packed += body
            position += 12 + length
        raw = zlib.decompress(packed)
        self.assertEqual(len(raw), 7 * (1 + 12 * 4))
        self.assertEqual(raw[1:1 + 12 * 4], rows[0])

    def test_render_is_pixels_plus_png(self):
        shapes = [Shape(0, 0, 9, 9, radius=4, fill=INK)]
        self.assertEqual(paint.render(9, 9, shapes, PAGE), paint.png(9, 9, paint.pixels(9, 9, shapes, PAGE)))


class KeyedTests(unittest.TestCase):
    KEY = (1, 254, 2)

    def test_everything_is_opaque_and_corners_get_the_key_color(self):
        rows = paint.pixels(60, 30, [
            Shape(0, 0, 60, 30, radius=12, fill=INK),
            Shape(3, 3, 57, 27, radius=9, fill=BUTTER),
        ])
        keyed = paint.keyed(rows, self.KEY)
        self.assertEqual({point(keyed, x, y)[3] for y in range(30) for x in range(60)}, {255})
        self.assertEqual(point(keyed, 0, 0), (1, 254, 2, 255))
        self.assertEqual(point(keyed, 30, 15), (251, 231, 126, 255))

    def test_outer_edge_has_no_mixed_colors(self):
        rows = paint.pixels(60, 30, [Shape(0, 0, 60, 30, radius=15, fill=INK)])
        colors = {point(row_set, x, y)[:3] for row_set in [paint.keyed(rows, self.KEY)] for y in range(30) for x in range(60)}
        self.assertEqual(colors, {(1, 254, 2), (23, 23, 28)})

    def test_key_color_inside_the_image_is_nudged(self):
        rows = paint.pixels(8, 8, [Shape(0, 0, 8, 8, fill=(1, 254, 2, 1.0))])
        keyed = paint.keyed(rows, self.KEY)
        self.assertNotEqual(point(keyed, 4, 4)[:3], (1, 254, 2))
        self.assertEqual(point(keyed, 4, 4)[:2], (1, 254))


if __name__ == "__main__":
    unittest.main()
