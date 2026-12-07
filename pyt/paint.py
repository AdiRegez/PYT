"""Zeichnet runde Flächen, Knöpfe und Schatten als Bilder für das Programmfenster.

tkinter kann von sich aus nur eckige, kantige Formen. Damit Programmfenster und
Erinnerungen so weich aussehen wie die Weboberfläche, rechnet dieses Modul die
Flächen selbst aus, mit geglätteten Kanten, und gibt sie als PNG-Bild zurück.
tkinter zeigt dieses Bild dann an und setzt nur noch die Schrift darüber.

Das Modul braucht nichts ausser der Standardbibliothek und kennt tkinter nicht.
So lässt es sich ohne Bildschirm testen.

Ein Bild entsteht aus Formen, die von unten nach oben übereinandergelegt werden:

    png = render(200, 60, [
        Shape(4, 8, 196, 56, radius=24, fill=INK),               # Schatten, versetzt
        Shape(0, 0, 192, 48, radius=24, fill=INK),               # Rand
        Shape(2, 2, 190, 46, radius=22, fill=GELB),              # Fläche
    ], background=SEITE)
"""

from __future__ import annotations

import re
import struct
import zlib
from dataclasses import dataclass, replace
from math import sqrt

Color = tuple  # (rot, grün, blau) oder (rot, grün, blau, deckkraft), Werte 0–255 bzw. 0.0–1.0


def color(value: str, alpha: float = 1.0) -> tuple:
    """«#rrggbb» als Zahlen, auf Wunsch mit Deckkraft."""
    value = value.lstrip("#")
    red, green, blue = (int(value[index:index + 2], 16) for index in (0, 2, 4))
    return (red, green, blue, alpha)


@dataclass(frozen=True)
class Shape:
    """Ein Rechteck mit runden Ecken. Mit radius = halbe Höhe wird es eine Pille, quadratisch ein Kreis.

    fill ist die Farbe oben, fill_bottom (falls gesetzt) die Farbe unten: Dazwischen verläuft sie.
    blur macht die Kante weich; so entsteht ein Schatten oder ein Lichtschein.
    clip beschneidet die Form auf eine andere: Gezeichnet wird nur, was auch in clip liegt
    (von clip zählen nur Lage und Rundung).
    """

    x0: float
    y0: float
    x1: float
    y1: float
    radius: float = 0.0
    fill: tuple = (0, 0, 0, 1.0)
    fill_bottom: tuple | None = None
    blur: float = 0.0
    clip: Shape | None = None

    def distance(self, px: float, py: float) -> float:
        """Abstand des Punktes von der Kante: innen negativ, aussen positiv."""
        radius = min(self.radius, (self.x1 - self.x0) / 2, (self.y1 - self.y0) / 2)
        half_x = (self.x1 - self.x0) / 2 - radius
        half_y = (self.y1 - self.y0) / 2 - radius
        qx = abs(px - (self.x0 + self.x1) / 2) - half_x
        qy = abs(py - (self.y0 + self.y1) / 2) - half_y
        if qx > 0 and qy > 0:
            return sqrt(qx * qx + qy * qy) - radius
        return max(qx, qy) - radius

    def coverage(self, px: float, py: float) -> float:
        """Wie stark der Punkt von der Form bedeckt ist, 0.0 bis 1.0."""
        distance = self.distance(px, py)
        if self.blur > 0:
            position = 0.5 - distance / self.blur
            cover = 0.0 if position <= 0 else 1.0 if position >= 1 else position * position * (3 - 2 * position)
        else:
            cover = 1.0 if distance <= -0.5 else 0.0 if distance >= 0.5 else 0.5 - distance
        if self.clip is not None and cover > 0:
            inside = self.clip.distance(px, py)
            cover *= 1.0 if inside <= -0.5 else 0.0 if inside >= 0.5 else 0.5 - inside
        return cover

    def color_at(self, py: float) -> tuple:
        if self.fill_bottom is None:
            return self.fill
        span = self.y1 - self.y0
        part = 0.0 if span <= 0 else min(1.0, max(0.0, (py - self.y0) / span))
        top, bottom = self.fill, self.fill_bottom
        alpha_top = top[3] if len(top) > 3 else 1.0
        alpha_bottom = bottom[3] if len(bottom) > 3 else 1.0
        return (
            top[0] + (bottom[0] - top[0]) * part,
            top[1] + (bottom[1] - top[1]) * part,
            top[2] + (bottom[2] - top[2]) * part,
            alpha_top + (alpha_bottom - alpha_top) * part,
        )

    def varying(self, width: int) -> list:
        """Spalten, in denen sich die Bedeckung innerhalb einer Zeile ändert: die beiden Enden."""
        reach = self.blur / 2 + 1 if self.blur > 0 else 1
        radius = min(self.radius, (self.x1 - self.x0) / 2, (self.y1 - self.y0) / 2)
        spans = []
        for start, end in ((self.x0 - reach, self.x0 + radius + reach), (self.x1 - radius - reach, self.x1 + reach)):
            first, last = max(0, int(start)), min(width, int(end) + 1)
            if first < last:
                spans.append((first, last))
        if self.clip is not None:
            spans.extend(replace(self.clip, blur=0.0, clip=None).varying(width))
        return spans


def _merge(spans: list) -> list:
    merged = []
    for first, last in sorted(spans):
        if merged and first <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], last))
        else:
            merged.append((first, last))
    return merged


def _geometry(shape: Shape) -> tuple:
    """Mitte, halbe Ausdehnung ohne Rundung und Rundung einer Form."""
    radius = min(shape.radius, (shape.x1 - shape.x0) / 2, (shape.y1 - shape.y0) / 2)
    return (
        (shape.x0 + shape.x1) / 2, (shape.y0 + shape.y1) / 2,
        (shape.x1 - shape.x0) / 2 - radius, (shape.y1 - shape.y0) / 2 - radius,
        radius,
    )


def pixels(width: int, height: int, shapes: list, background: tuple | None = None) -> list:
    """Rechnet das Bild aus. Ergebnis: eine Zeile pro Bildzeile, je 4 Bytes (rot, grün, blau, Deckkraft) pro Punkt.

    Mit background ist das Bild überall deckend; ohne bleibt durchsichtig, was keine Form bedeckt.
    """
    varying = _merge([span for shape in shapes for span in shape.varying(width)])
    # Zwischen den Enden der Formen ist eine Zeile einfarbig: einmal rechnen, dann vervielfachen.
    runs = []
    cursor = 0
    for first, last in varying:
        if cursor < first:
            runs.append((cursor, first, False))
        runs.append((first, last, True))
        cursor = last
    if cursor < width:
        runs.append((cursor, width, False))

    base = (background[0], background[1], background[2], 1.0) if background is not None else (0.0, 0.0, 0.0, 0.0)

    # Je Form: ihre Masse, der Bereich der Zeilen, in dem sie überhaupt etwas beiträgt,
    # und der Bereich, in dem jede Zeile gleich aussieht wie die vorige.
    prepared = []
    for shape in shapes:
        radius = min(shape.radius, (shape.x1 - shape.x0) / 2, (shape.y1 - shape.y0) / 2)
        reach = shape.blur / 2 + 1 if shape.blur > 0 else 1
        first_row, last_row = shape.y0 - reach, shape.y1 + reach
        steady_from, steady_to = shape.y0 + radius + reach, shape.y1 - radius - reach
        clip = None
        if shape.clip is not None:
            clip = _geometry(shape.clip)
            first_row, last_row = max(first_row, shape.clip.y0 - 1), min(last_row, shape.clip.y1 + 1)
            steady_from = max(steady_from, shape.clip.y0 + clip[4] + 1)
            steady_to = min(steady_to, shape.clip.y1 - clip[4] - 1)
        prepared.append((_geometry(shape), shape.blur, clip, first_row, last_row, steady_from, steady_to))

    def row(y: int, active: list) -> bytes:
        py = y + 0.5
        parts = []
        for first, last, changing in runs:
            columns = range(first, last) if changing else (first,)
            for x in columns:
                px = x + 0.5
                red, green, blue, alpha = base
                for (center_x, center_y, half_x, half_y, radius), blur, clip, (tint_r, tint_g, tint_b, tint_a) in active:
                    qx = abs(px - center_x) - half_x
                    qy = abs(py - center_y) - half_y
                    if qx > 0 and qy > 0:
                        distance = sqrt(qx * qx + qy * qy) - radius
                    else:
                        distance = (qx if qx > qy else qy) - radius
                    if blur > 0:
                        cover = 0.5 - distance / blur
                        if cover <= 0:
                            continue
                        cover = 1.0 if cover >= 1 else cover * cover * (3 - 2 * cover)
                    elif distance >= 0.5:
                        continue
                    else:
                        cover = 1.0 if distance <= -0.5 else 0.5 - distance
                    if clip is not None:
                        qx = abs(px - clip[0]) - clip[2]
                        qy = abs(py - clip[1]) - clip[3]
                        if qx > 0 and qy > 0:
                            inside = sqrt(qx * qx + qy * qy) - clip[4]
                        else:
                            inside = (qx if qx > qy else qy) - clip[4]
                        if inside >= 0.5:
                            continue
                        if inside > -0.5:
                            cover *= 0.5 - inside
                    cover *= tint_a
                    if cover <= 0:
                        continue
                    rest = alpha * (1 - cover)
                    total = cover + rest
                    red = (tint_r * cover + red * rest) / total
                    green = (tint_g * cover + green * rest) / total
                    blue = (tint_b * cover + blue * rest) / total
                    alpha = total
                point = bytes((int(red + 0.5), int(green + 0.5), int(blue + 0.5), int(alpha * 255 + 0.5)))
                parts.append(point if changing else point * (last - first))
        return b"".join(parts)

    rows = []
    cache = {}
    for y in range(height):
        py = y + 0.5
        active = []
        signature = []
        for index, (shape, values) in enumerate(zip(shapes, prepared)):
            geometry, blur, clip, first_row, last_row, steady_from, steady_to = values
            if py < first_row or py > last_row:
                continue
            tint = shape.color_at(py)
            tint = (tint[0], tint[1], tint[2], tint[3] if len(tint) > 3 else 1.0)
            active.append((geometry, blur, clip, tint))
            steady = steady_from <= py <= steady_to and shape.fill_bottom is None
            signature.append((index, steady))
        key = tuple(signature)
        if all(steady for _index, steady in signature):
            if key not in cache:
                cache[key] = row(y, active)
            rows.append(cache[key])
        else:
            rows.append(row(y, active))
    return rows


def _chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def png(width: int, height: int, rows: list) -> bytes:
    """Verpackt die ausgerechneten Zeilen als PNG-Datei."""
    raw = b"".join(b"\x00" + row for row in rows)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + _chunk(b"IDAT", zlib.compress(raw, 6))
        + _chunk(b"IEND", b"")
    )


def render(width: int, height: int, shapes: list, background: tuple | None = None) -> bytes:
    """Zeichnet die Formen und gibt das Bild als PNG zurück."""
    return png(width, height, pixels(width, height, shapes, background))


_SOLID = bytes(255 if value >= 128 else 0 for value in range(256))
_GAP = re.compile(b"\x00+")


def keyed(rows: list, key: tuple) -> list:
    """Für Fenster mit einer «durchsichtigen Farbe» (Windows): Was die Formen nicht bedecken, bekommt diese Farbe.

    Windows kann bei einem tkinter-Fenster nur ganz oder gar nicht durchscheinen. Ein Punkt an der
    Aussenkante, der halb durchsichtig wäre, wird deshalb entweder ganz deckend (in seiner eigenen
    Farbe) oder ganz durchsichtig (Schlüsselfarbe). Im Inneren bleiben alle Kanten geglättet.
    Das Ergebnis ist überall deckend.
    """
    key_point = bytes((key[0], key[1], key[2], 255))
    done = {}
    result = []
    for row in rows:
        ready = done.get(row)
        if ready is None:
            count = len(row) // 4
            out = bytearray(row)
            mask = row[3::4].translate(_SOLID)
            position = out.find(key_point[:3])
            while position != -1:  # die Schlüsselfarbe darf im Bild selbst nicht vorkommen
                if position % 4 == 0:
                    out[position + 2] ^= 1
                position = out.find(key_point[:3], position + 1)
            out[3::4] = b"\xff" * count
            for gap in _GAP.finditer(mask):
                out[gap.start() * 4:gap.end() * 4] = key_point * (gap.end() - gap.start())
            ready = done[row] = bytes(out)
        result.append(ready)
    return result
