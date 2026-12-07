"""Prüfungen für Farben und Formen des Programmfensters (pyt/look.py)."""

from __future__ import annotations

import dataclasses
import re
import struct
import unittest

from .helpers import ROOT

from pyt import look, paint

CSS = ROOT / "web" / "css" / "pyt.css"


def css_variables() -> tuple:
    """Die Farben der Weboberfläche: (hell, dunkel). Dunkel enthält nur, was dort anders ist."""
    text = CSS.read_text(encoding="utf-8")
    light_block = text[text.index(":root {"):text.index("@media (prefers-color-scheme: dark)")]
    dark_start = text.index("@media (prefers-color-scheme: dark)")
    dark_block = text[dark_start:text.index("}", text.index(":root {", dark_start))]
    pattern = re.compile(r"--([a-z-]+):\s*(#[0-9a-f]{6});")
    return dict(pattern.findall(light_block)), dict(pattern.findall(dark_block))


def image_size(data: bytes) -> tuple:
    return struct.unpack(">II", data[16:24])


class ThemeTests(unittest.TestCase):
    def test_window_uses_the_colors_of_the_web_interface(self):
        light, dark = css_variables()
        for field in dataclasses.fields(look.Theme):
            if field.name == "dark":
                continue
            name = field.name.replace("_", "-")
            self.assertEqual(getattr(look.LIGHT, field.name), light[name], f"hell: --{name}")
            self.assertEqual(getattr(look.DARK, field.name), dark.get(name, light[name]), f"dunkel: --{name}")

    def test_mix(self):
        self.assertEqual(look.mix("#000000", "#ffffff", 0.0), "#000000")
        self.assertEqual(look.mix("#000000", "#ffffff", 1.0), "#ffffff")
        self.assertEqual(look.mix("#000000", "#ffffff", 0.5), "#808080")

    def test_clear_color_is_not_part_of_any_theme(self):
        used = {value for theme in (look.LIGHT, look.DARK) for value in dataclasses.astuple(theme) if isinstance(value, str)}
        self.assertNotIn(look.CLEAR, used | {look.GLOW})


def font_family(path) -> str:
    """Liest den Namen der Schriftfamilie aus einer TrueType-Datei."""
    data = path.read_bytes()
    tables = struct.unpack(">H", data[4:6])[0]
    for index in range(tables):
        tag, _checksum, offset, _length = struct.unpack(">4sIII", data[12 + index * 16:28 + index * 16])
        if tag != b"name":
            continue
        count, strings = struct.unpack(">HH", data[offset + 2:offset + 6])
        for record in range(count):
            platform, _encoding, _language, name_id, length, start = struct.unpack(
                ">HHHHHH", data[offset + 6 + record * 12:offset + 18 + record * 12])
            if platform == 3 and name_id == 1:
                return data[offset + strings + start:offset + strings + start + length].decode("utf-16-be")
    return ""


class FontTests(unittest.TestCase):
    def test_window_fonts_are_shipped_under_the_names_the_window_asks_for(self):
        fonts = ROOT / "web" / "fonts"
        for filename, family in look.FONT_FILES.items():
            self.assertTrue((fonts / filename).is_file(), filename)
            self.assertEqual(font_family(fonts / filename), family)
        # Beide sind umgewandelte Fassungen der Lilita One; ihr Lizenztext liegt bei.
        self.assertIn("SIL OPEN FONT LICENSE", (fonts / "Lilita-OFL.txt").read_text(encoding="utf-8"))


class KeyTests(unittest.TestCase):
    def key(self, **changes) -> look.KeyLook:
        base = look.KeyLook(
            width=120, height=40, radius=20, line_width=2.5, depth=6, sink=0,
            face=look.LIGHT.butter, line=look.LIGHT.key_line, slab=look.LIGHT.slab, background=look.LIGHT.page,
            margin=4,
        )
        return dataclasses.replace(base, **changes)

    def pixel(self, key: look.KeyLook, x: int, y: int) -> tuple:
        width, height = key.size
        rows = paint.pixels(width, height, look.key_shapes(key), paint.color(key.background))
        return tuple(rows[y][x * 4:x * 4 + 3])

    def test_image_has_room_for_base_and_focus_ring(self):
        key = self.key()
        self.assertEqual(key.size, (128, 54))
        self.assertEqual(image_size(look.key_png(key)), (128, 54))

    def test_key_sits_on_its_base(self):
        key = self.key()
        self.assertEqual(self.pixel(key, 64, 24), (247, 162, 51))  # die orange Fläche
        self.assertEqual(self.pixel(key, 64, 4), (31, 42, 74))  # der Rand oben
        self.assertEqual(self.pixel(key, 64, 47), (31, 42, 74))  # der Sockel darunter
        self.assertEqual(self.pixel(key, 1, 1), (244, 231, 197))  # der Grund in der Ecke

    def test_pressed_key_sinks_into_the_base(self):
        key = self.key(sink=6)
        self.assertEqual(self.pixel(key, 64, 6), (244, 231, 197))  # oben ist jetzt frei
        self.assertEqual(self.pixel(key, 64, 30), (247, 162, 51))
        self.assertEqual(self.pixel(key, 64, 46), (247, 162, 51))  # die Fläche sitzt jetzt ganz unten
        self.assertEqual(self.pixel(key, 64, 49), (31, 42, 74))  # ihr Rand deckt den Sockel

    def test_focus_ring_surrounds_the_key(self):
        key = self.key(focus=look.LIGHT.focus)
        self.assertEqual(self.pixel(key, 64, 0), (31, 42, 74))  # der Ring
        self.assertEqual(self.pixel(key, 64, 3), (244, 231, 197))  # der Abstand zwischen Ring und Taste
        self.assertEqual(self.pixel(self.key(), 64, 0), (244, 231, 197))  # ohne Fokus: kein Ring

    def test_lamp_is_drawn_on_the_key(self):
        key = self.key(lamp=look.LIGHT.lamp_on, lamp_ring=True, lamp_x=24, lamp_size=12)
        self.assertEqual(self.pixel(key, 28, 24), (30, 158, 98))
        self.assertNotEqual(self.pixel(key, 28 + 8, 24), (247, 162, 51))  # der Hof um die Lampe


class CardTests(unittest.TestCase):
    CARD = look.CardLook(
        width=200, height=120, radius=20, line_width=3, depth=10,
        fill=look.LIGHT.card, line=look.LIGHT.key_line, slab=look.LIGHT.slab,
        head=40, head_fill=look.LIGHT.butter,
    )

    def rows(self, see_through: bool) -> list:
        width, height = self.CARD.size
        shapes = look.card_shapes(self.CARD)
        if see_through:
            return paint.keyed(paint.pixels(width, height, shapes), paint.color(look.CLEAR))
        return paint.pixels(width, height, shapes, paint.color(self.CARD.line))

    def test_card_has_head_body_and_base(self):
        rows = self.rows(False)
        at = lambda x, y: tuple(rows[y][x * 4:x * 4 + 3])  # noqa: E731
        self.assertEqual(self.CARD.size, (200, 130))
        self.assertEqual(at(100, 20), (247, 162, 51))  # Kopf
        self.assertEqual(at(100, 41), (31, 42, 74))  # Linie unter dem Kopf
        self.assertEqual(at(100, 80), (255, 248, 230))  # Karte
        self.assertEqual(at(100, 125), (31, 42, 74))  # Sockel

    def test_see_through_corners_get_the_clear_color(self):
        rows = self.rows(True)
        clear = paint.color(look.CLEAR)[:3]
        self.assertEqual(tuple(rows[0][:3]), clear)
        self.assertEqual(tuple(rows[129][:3]), clear)
        self.assertEqual({row[offset + 3] for row in rows for offset in range(0, len(row), 4)}, {255})
        # Im Inneren der Karte kommt die durchsichtige Farbe nirgends vor.
        inside = {tuple(row[x * 4:x * 4 + 3]) for row in rows[25:100] for x in range(20, 180)}
        self.assertNotIn(clear, inside)

    def test_without_see_through_the_corners_take_the_line_color(self):
        self.assertEqual(tuple(self.rows(False)[0][:3]), (31, 42, 74))

    def test_png_has_the_size_of_the_card(self):
        self.assertEqual(image_size(look.card_png(self.CARD, True)), (200, 130))
        self.assertEqual(image_size(look.card_png(self.CARD, False)), (200, 130))


class HeroTests(unittest.TestCase):
    def test_glow_stays_inside_the_rounded_field(self):
        data = look.hero_png(120, 80, 20, look.LIGHT.butter, look.LIGHT.page, glow=(110, 4, 60, look.GLOW, 0.8))
        self.assertEqual(image_size(data), (120, 80))
        card = paint.Shape(0, 0, 120, 80, 20, paint.color(look.LIGHT.butter))
        glow = paint.Shape(98, -8, 122, 16, 12, paint.color(look.GLOW, 0.8), blur=96, clip=card)
        rows = paint.pixels(120, 80, [card, glow], paint.color(look.LIGHT.page))
        self.assertEqual(tuple(rows[0][119 * 4:119 * 4 + 3]), (244, 231, 197))  # die Ecke bleibt Fenstergrund
        self.assertNotEqual(tuple(rows[10][100 * 4:100 * 4 + 3]), (247, 162, 51))  # im Feld schimmert es


if __name__ == "__main__":
    unittest.main()
