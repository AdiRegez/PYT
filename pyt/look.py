"""Farben und Formen von Programmfenster, Einblendung und Erinnerung.

Die Farben sind dieselben wie in der Weboberfläche (web/css/pyt.css); ein Test vergleicht sie.
Auch die Formensprache ist dieselbe: Tasten haben einen dunklen Rand und einen Sockel, auf dem
sie sitzen. Beim Drücken senken sie sich. Orange heisst: Die Uhr läuft.

Dieses Modul kennt tkinter nicht. Es beschreibt Bilder und lässt sie von paint.py ausrechnen;
das Fenster (window.py) zeigt die Bilder an und setzt die Schrift darüber.
"""

from __future__ import annotations

from dataclasses import dataclass

from .paint import Shape, color, keyed, pixels, png

# Diese Farbe kommt in keinem Bild vor. In den eingeblendeten Fenstern macht Windows sie durchsichtig,
# so bekommen diese Fenster runde Ecken. Reines Grün bleibt auch bei verminderter Farbtiefe
# (z. B. über Remotedesktop) genau dieselbe Farbe.
CLEAR = "#00ff00"

# Der Lichtschein auf dem orangen Feld (wie --glow-a in der Weboberfläche).
GLOW = "#f6c343"

# Das Rot der Plakate (wie --poster-red): Kopf der Erinnerung.
POSTER_RED = "#d8402a"

# Die beiden mitgelieferten Schriften (web/fonts): feste Schnitte der Schrift aus der Weboberfläche,
# die sich ohne Installation laden lassen. In beiden sind die Ziffern gleich breit.
DISPLAY_FONT = "PYT Display"  # Titel und Tastenbeschriftung
COUNTER_FONT = "PYT Counter"  # das Zählwerk, schmaler
FONT_FILES = {"pyt-display.ttf": DISPLAY_FONT, "pyt-counter.ttf": COUNTER_FONT}


@dataclass(frozen=True)
class Theme:
    """Die Farben einer Darstellung. Die Namen entsprechen den Variablen in web/css/pyt.css."""

    dark: bool
    page: str
    card: str
    track: str
    edge: str
    ink: str
    ink_soft: str
    counter_dim: str
    butter: str
    butter_hover: str
    butter_soft: str
    line: str
    key_line: str
    slab: str
    latched: str
    on_latched: str
    lamp_on: str
    lamp_off: str
    focus: str


LIGHT = Theme(
    dark=False,
    page="#f4e7c5", card="#fff8e6", track="#ecdcb2", edge="#8a7a55",
    ink="#1f2a4a", ink_soft="#4f5670", counter_dim="#86785a",
    butter="#f7a233", butter_hover="#f9b558", butter_soft="#fbe0b0",
    line="#1f2a4a", key_line="#1f2a4a", slab="#1f2a4a",
    latched="#1f2a4a", on_latched="#fff6dc",
    lamp_on="#1e9e62", lamp_off="#b9aa85", focus="#1f2a4a",
)

DARK = Theme(
    dark=True,
    page="#161b2c", card="#20273d", track="#2b3452", edge="#8f97b5",
    ink="#fff3d6", ink_soft="#c3c6d6", counter_dim="#8e96b4",
    butter="#f7a233", butter_hover="#f9b558", butter_soft="#4b3512",
    line="#fff3d6", key_line="#0a0e1a", slab="#0a0e1a",
    latched="#fff3d6", on_latched="#1f2a4a",
    lamp_on="#3ccb86", lamp_off="#5e6788", focus="#fff3d6",
)


def mix(first: str, second: str, part: float) -> str:
    """Mischt zwei Farben: part = 0 ergibt die erste, part = 1 die zweite."""
    a, b = color(first), color(second)
    return "#" + "".join(f"{int(a[index] + (b[index] - a[index]) * part + 0.5):02x}" for index in range(3))


# --------------------------------------------------------------------------- Tasten


@dataclass(frozen=True)
class KeyLook:
    """Wie eine Taste in einem Augenblick aussieht. Alle Masse in Bildpunkten.

    Die Taste sitzt auf einem Sockel der Höhe depth. sink sagt, wie weit sie gerade
    eingesunken ist: 0 in Ruhe, depth ganz unten. margin lässt rundum Platz für den Fokusring.
    """

    width: int
    height: int
    radius: float
    line_width: float
    depth: int
    sink: int
    face: str
    line: str
    slab: str
    background: str
    focus: str | None = None
    lamp: str | None = None
    lamp_ring: bool = False
    lamp_x: float = 0.0
    lamp_size: float = 0.0
    margin: int = 0

    @property
    def size(self) -> tuple:
        """Breite und Höhe des Bildes (mit Sockel und Rand für den Fokusring)."""
        return self.width + 2 * self.margin, self.height + self.depth + 2 * self.margin


def key_shapes(look: KeyLook) -> list:
    """Die Formen einer Taste, von unten nach oben."""
    left = top = look.margin
    right = left + look.width
    shapes = []
    if look.focus and look.margin:
        full_width, full_height = look.size
        ring = look.margin / 2
        shapes.append(Shape(0, 0, full_width, full_height, look.radius + look.margin, color(look.focus)))
        shapes.append(Shape(
            ring, ring, full_width - ring, full_height - ring, look.radius + look.margin - ring, color(look.background),
        ))
    # Der Sockel bleibt stehen, die Taste senkt sich in ihn hinein.
    shapes.append(Shape(left, top + look.depth, right, top + look.depth + look.height, look.radius, color(look.slab)))
    face_top = top + look.sink
    shapes.append(Shape(left, face_top, right, face_top + look.height, look.radius, color(look.line)))
    inset = look.line_width
    shapes.append(Shape(
        left + inset, face_top + inset, right - inset, face_top + look.height - inset,
        max(0.0, look.radius - inset), color(look.face),
    ))
    if look.lamp and look.lamp_size:
        shapes.extend(lamp_shapes(
            left + look.lamp_x, face_top + look.height / 2, look.lamp_size, look.lamp, look.lamp_ring,
        ))
    return shapes


def key_png(look: KeyLook) -> bytes:
    width, height = look.size
    return png(width, height, pixels(width, height, key_shapes(look), color(look.background)))


def lamp_shapes(center_x: float, center_y: float, size: float, tint: str, ring: bool) -> list:
    """Die Lampe: ein Punkt, leuchtend mit einem zarten Hof."""
    half = size / 2
    shapes = []
    if ring:
        halo = half + max(2.0, size * 0.24)
        shapes.append(Shape(
            center_x - halo, center_y - halo, center_x + halo, center_y + halo, halo, color(tint, 0.26),
        ))
    shapes.append(Shape(center_x - half, center_y - half, center_x + half, center_y + half, half, color(tint)))
    return shapes


# --------------------------------------------------------------------------- das Feld mit dem Zählwerk


def hero_png(
    width: int, height: int, radius: float, fill: str, background: str,
    glow: tuple | None = None, lamp: tuple | None = None,
) -> bytes:
    """Das runde Feld, in dem Zählwerk und Stempeltaste sitzen.

    glow = (Mitte x, Mitte y, Halbmesser, Farbe, Deckkraft) legt einen weichen Lichtschein hinein.
    lamp = (Mitte x, Mitte y, Grösse, Farbe, leuchtet) zeichnet die Lampe vor der Zustandszeile.
    """
    card = Shape(0, 0, width, height, radius, color(fill))
    shapes = [card]
    if glow is not None:
        center_x, center_y, reach, tint, strength = glow
        core = reach * 0.2
        shapes.append(Shape(
            center_x - core, center_y - core, center_x + core, center_y + core, core,
            color(tint, strength), blur=reach * 1.6, clip=card,
        ))
    if lamp is not None:
        center_x, center_y, size, tint, lit = lamp
        shapes.extend(lamp_shapes(center_x, center_y, size, tint, lit))
    return png(width, height, pixels(width, height, shapes, color(background)))


# --------------------------------------------------------------------------- eingeblendete Fenster


@dataclass(frozen=True)
class CardLook:
    """Eine Karte, die über anderen Programmen liegt: Erinnerung oder kurze Einblendung.

    head ist die Höhe des farbigen Kopfes (0 = kein Kopf). Die Karte sitzt wie eine Taste
    auf einem Sockel der Höhe depth; das hebt sie von jedem Hintergrund ab.
    """

    width: int
    height: int
    radius: float
    line_width: float
    depth: int
    fill: str
    line: str
    slab: str
    head: int = 0
    head_fill: str | None = None
    lamp: str | None = None
    lamp_ring: bool = False
    lamp_x: float = 0.0
    lamp_y: float = 0.0
    lamp_size: float = 0.0

    @property
    def size(self) -> tuple:
        return self.width, self.height + self.depth


def card_shapes(look: CardLook) -> list:
    inset = look.line_width
    face = Shape(
        inset, inset, look.width - inset, look.height - inset, max(0.0, look.radius - inset), color(look.fill),
    )
    shapes = [
        Shape(0, look.depth, look.width, look.height + look.depth, look.radius, color(look.slab)),
        Shape(0, 0, look.width, look.height, look.radius, color(look.line)),
        face,
    ]
    if look.head and look.head_fill:
        shapes.append(Shape(inset, inset, look.width - inset, look.head, 0, color(look.head_fill), clip=face))
        shapes.append(Shape(inset, look.head, look.width - inset, look.head + inset, 0, color(look.line), clip=face))
    if look.lamp and look.lamp_size:
        shapes.extend(lamp_shapes(look.lamp_x, look.lamp_y, look.lamp_size, look.lamp, look.lamp_ring))
    return shapes


def card_png(look: CardLook, see_through: bool) -> bytes:
    """Das Bild der Karte.

    see_through: Die Ecken ausserhalb der Rundung bekommen die Farbe CLEAR, die Windows durchsichtig macht.
    Sonst werden sie mit der Farbe des Randes gefüllt; die Karte steht dann in einem eckigen Rahmen.
    """
    width, height = look.size
    if see_through:
        rows = keyed(pixels(width, height, card_shapes(look)), color(CLEAR))
    else:
        rows = pixels(width, height, card_shapes(look), color(look.line))
    return png(width, height, rows)
