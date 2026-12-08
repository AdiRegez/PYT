"""Das kleine Programmfenster.

Es zeigt, dass PYT läuft, und erlaubt das Stempeln ohne Browser. Solange dieses
Fenster offen ist, funktionieren die Seite im Browser, das Pedal und die
Erinnerungen an Bewegungspausen.

Von hier aus erscheinen auch die beiden Fenster, die sich über andere Programme legen:
die kurze Einblendung nach einem Druck aufs Pedal und die Erinnerung an eine
Bewegungspause oder einen Arbeitsanker.

Das Fenster sieht aus wie die Weboberfläche: ein rundes Feld mit dem Zählwerk, das orange
wird, sobald die Uhr läuft, und Tasten mit Rand und Sockel, die sich beim Drücken senken.
tkinter kann solche Formen nicht selbst zeichnen. Deshalb rechnet look.py sie als Bilder
aus; dieses Modul zeigt die Bilder an und setzt die Schrift darüber.

Sollte das auf einem Rechner einmal nicht gelingen, erscheint stattdessen ein schlichtes
Fenster aus gewöhnlichen Knöpfen (auch mit «--plain-window» wählbar). Bedienen lässt sich
PYT in beiden Fällen gleich.

Das Fenster benutzt tkinter, das zu Python gehört. Nur der Haupt-Thread darf
tkinter ansprechen; andere Threads schicken ihre Wünsche über post().
"""

from __future__ import annotations

import base64
import logging
import os
import queue
import sys
import time
import tkinter as tk
import tkinter.font as tkfont
from tkinter import messagebox

from . import APP_TITLE, look
from .health import SNOOZE_MINUTES
from .taskbar import TaskbarBadge, window_handle
from .timeutil import format_hm, parse_iso

log = logging.getLogger("pyt.window")

REFRESH_MS = 500  # so oft wird das Zählwerk neu gezeichnet
EVENT_MS = 100  # so oft wird nachgesehen, ob Pedal, Browser oder Tagesprogramm etwas melden
TOAST_MS = 2400
PRESS_MS = 90  # so lange bleibt eine Taste unten, wenn sie mit der Tastatur gedrückt wird

DISPLAY_FONT, COUNTER_FONT = look.DISPLAY_FONT, look.COUNTER_FONT

# Ersatz, falls sich eine der eigenen Schriften nicht laden lässt.
TEXT_FONTS = ("Segoe UI", "Helvetica Neue", "DejaVu Sans", "Arial")
STRONG_FONTS = ("Segoe UI Semibold",) + TEXT_FONTS
DISPLAY_FONTS = (DISPLAY_FONT, "Segoe UI Black", "Arial Black") + TEXT_FONTS
COUNTER_FONTS = (COUNTER_FONT, "Bahnschrift SemiBold Condensed", "Segoe UI Black", "Arial Black") + TEXT_FONTS
STRONG_BY_ITSELF = (DISPLAY_FONT, COUNTER_FONT, "Segoe UI Semibold", "Segoe UI Black", "Arial Black",
                    "Bahnschrift SemiBold Condensed")

CAP_HEIGHT = 0.70  # Höhe der Grossbuchstaben und Ziffern in den eigenen Schriften, als Anteil der Schriftgrösse
TEXT_CAP_HEIGHT = 0.7  # dasselbe für die Textschrift
ICON_SIZES = (32, 48, 64, 96, 128, 256)
BADGE_REFRESH_S = 30  # ein gesetztes Lämpchen so oft erneuern (nach einem Neustart des Explorers wäre es weg)
BADGE_RETRY_S = (1, 30)  # nach einem Fehlschlag: zuerst rasch wieder versuchen, nach fünf Fehlschlägen selten


def _clock_text(seconds: float) -> str:
    total = max(0, int(seconds))
    return f"{total // 3600:02d}:{total % 3600 // 60:02d}:{total % 60:02d}"


class Key:
    """Eine Taste auf einer Zeichenfläche: Sie sitzt auf einem Sockel und senkt sich beim Drücken.

    Das Bild der Taste (Rand, Fläche, Sockel, Lampe) kommt aus look.py; die Beschriftung
    liegt als Text darüber und wandert beim Drücken mit.
    """

    def __init__(self, images, canvas, x, y, width, height, command, depth, radius, line_width, margin=0):
        self._images = images
        self.canvas = canvas
        self.x, self.y, self.width, self.height = x, y, width, height
        self.depth, self.radius, self.line_width, self.margin = depth, radius, line_width, margin
        self.press = depth - max(1, round(depth / 3))  # so tief geht die Taste beim Drücken
        self.command = command
        self.on_press = None
        self.hover = self.pressed = self.focused = False
        self._style = None
        self._labels = []  # (Element, Abstand von links, Abstand von oben)
        self._image = canvas.create_image(x - margin, y - margin, anchor="nw")
        tag = f"key-{self._image}"
        canvas.itemconfigure(self._image, tags=(tag,))
        canvas.tag_bind(tag, "<Enter>", self._enter)
        canvas.tag_bind(tag, "<Leave>", self._leave)
        canvas.tag_bind(tag, "<ButtonPress-1>", self._press)
        canvas.tag_bind(tag, "<ButtonRelease-1>", self._release)

    def style(self, face, face_hover, line, slab, text, background, focus, latched=False,
              lamp=None, lamp_ring=False, lamp_x=0.0, lamp_size=0.0) -> None:
        """Farben der Taste. latched: Die Taste ist eingerastet und sitzt schon in Ruhe tief."""
        self._style = {
            "face": face, "face_hover": face_hover, "line": line, "slab": slab, "text": text,
            "background": background, "focus": focus, "latched": latched,
            "lamp": lamp, "lamp_ring": lamp_ring, "lamp_x": lamp_x, "lamp_size": lamp_size,
        }
        self.draw()

    def labels(self, lines) -> None:
        """Beschriftung: je Zeile (Text, Schrift, Abstand von links, Grundlinie ab Oberkante der Taste)."""
        for item, _left, _top in self._labels:
            self.canvas.delete(item)
        self._labels = []
        for text, font, left, baseline in lines:
            # «disabled»: Der Text fängt keine Mausklicks ab; sie gehen an die Taste darunter.
            item = self.canvas.create_text(0, 0, text=text, font=font, anchor="nw", state="disabled")
            self._labels.append((item, left, baseline - font.metrics("ascent")))
        self.draw()

    def draw(self) -> None:
        style = self._style
        if style is None:
            return
        if self.pressed:
            sink = self.depth if style["latched"] else self.press
        else:
            sink = self.press if style["latched"] else 0
        face = style["face_hover"] if self.hover and not self.pressed else style["face"]
        image = self._images.key(look.KeyLook(
            width=self.width, height=self.height, radius=self.radius, line_width=self.line_width,
            depth=self.depth, sink=sink, face=face, line=style["line"], slab=style["slab"],
            background=style["background"], focus=style["focus"] if self.focused else None,
            lamp=style["lamp"], lamp_ring=style["lamp_ring"], lamp_x=style["lamp_x"],
            lamp_size=style["lamp_size"], margin=self.margin,
        ))
        self.canvas.itemconfigure(self._image, image=image)
        for item, left, top in self._labels:
            self.canvas.coords(item, self.x + left, self.y + top + sink)
            self.canvas.itemconfigure(item, fill=style["text"], disabledfill=style["text"])

    def flash(self) -> None:
        """Mit der Tastatur gedrückt: Die Taste geht kurz nach unten, dann wirkt sie."""
        if self.pressed:
            return
        self.pressed = True
        self.draw()
        self.canvas.after(PRESS_MS, self._flash_done)

    def _flash_done(self) -> None:
        self.pressed = False
        try:
            self.draw()
        except tk.TclError:
            return  # Das Fenster wurde inzwischen geschlossen.
        self.command()

    def _enter(self, _event) -> None:
        self.hover = True
        self.canvas.configure(cursor="hand2")
        self.draw()

    def _leave(self, _event) -> None:
        self.hover = False
        self.canvas.configure(cursor="")
        self.draw()

    def _press(self, _event) -> None:
        self.pressed = True
        if self.on_press is not None:
            self.on_press()
        self.draw()

    def _release(self, event) -> None:
        if not self.pressed:
            return
        self.pressed = False
        self.draw()
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        if self.x <= x <= self.x + self.width and self.y <= y <= self.y + self.height + self.depth:
            self.command()


class Images:
    """Rechnet die Bilder der Tasten aus und behält sie, damit jedes nur einmal entsteht."""

    def __init__(self, root):
        self._root = root
        self._keys = {}

    def photo(self, data: bytes) -> tk.PhotoImage:
        return tk.PhotoImage(master=self._root, data=base64.b64encode(data))

    def key(self, key_look: look.KeyLook) -> tk.PhotoImage:
        image = self._keys.get(key_look)
        if image is None:
            image = self._keys[key_look] = self.photo(look.key_png(key_look))
        return image


class StatusWindow:
    def __init__(self, tracker, i18n, url, open_browser, get_config, icon_dir=None, health=None,
                 minimized=False, plain=False, scale=None):
        self.tracker = tracker
        self.health = health
        self.t = i18n.t
        self.url = url
        self.open_browser = open_browser
        self.get_config = get_config
        self._icon_dir = icon_dir
        self._events: queue.Queue = queue.Queue()
        self._toast = None
        self._toast_job = None
        self._reminder = None  # (Kennung, Fenster) der angezeigten Erinnerung
        self._names = (None, {})  # Projektnamen, solange sich an den Daten nichts ändert
        self._shown = {}  # was das Fenster gerade zeigt; neu gezeichnet wird nur, was sich ändert
        self._keyboard = False  # die letzte Eingabe kam von der Tastatur: Der Fokusring ist sichtbar
        self._focusable = []  # (Zeichenfläche, Taste) für Tab, Leertaste und Eingabetaste
        self._marks = {}
        self._jobs = {}  # was das Fenster sich für später vorgenommen hat
        self._icon = None  # Fenstersymbol (nur ausserhalb von Windows als Bild geladen)
        self._running_icon = None  # dasselbe mit grünem Handschuh
        self._icon_on = False  # zeigt das Fenstersymbol gerade «eingestempelt»?
        self._badge = TaskbarBadge(icon_dir / "taskbar-running.ico" if icon_dir else None,
                                   i18n.t("window.taskbar_running"))
        self._badge_on = False  # liegt das Lämpchen in der Taskleiste?
        self._badge_time = 0.0
        self._badge_retry_at = 0.0
        self._badge_failures = 0
        self._frame = None  # der Inhalt des Fensters; beim Wechsel der Sprache wird er neu aufgebaut
        self._input_watched = False

        _prepare_windows()
        if icon_dir is not None and not plain:
            _load_fonts(icon_dir.parent / "fonts")
        self.root = tk.Tk()
        self.root.title(APP_TITLE)
        self.root.resizable(False, False)
        self.root.report_callback_exception = self._on_error
        self.root.protocol("WM_DELETE_WINDOW", self.ask_quit)
        self.root.bind("<Destroy>", self._on_destroy, add="+")
        self._scale = scale or max(1.0, self.root.winfo_fpixels("1i") / 96.0)
        self.theme = look.DARK if _prefers_dark() else look.LIGHT
        self.root.configure(bg=self.theme.page)
        self._families = set(tkfont.families(self.root))
        self._images = Images(self.root)
        self._set_icon(icon_dir)
        self._plain = plain
        if not plain:
            try:
                self._build()
            except Exception:
                log.exception("Das Programmfenster liess sich nicht zeichnen; es erscheint in schlichter Form")
                for child in self.root.winfo_children():
                    child.destroy()
                self._plain = True
        if self._plain:
            self._build_plain()
        if self.theme.dark:
            self.root.update_idletasks()
            _dark_title_bar(self.root)
        if minimized:
            self.root.iconify()  # Start mit Windows: PYT wartet in der Taskleiste
        self._refresh()
        self._poll()

    # ------------------------------------------------------------------
    # Hilfen für den Aufbau
    # ------------------------------------------------------------------

    def _px(self, value: float) -> int:
        """Rechnet ein Mass auf die Bildschirmskalierung um (z. B. 150 % unter Windows)."""
        return int(round(value * self._scale))

    def _font(self, candidates, pixels, weight="normal"):
        """Die erste vorhandene Schrift aus der Liste, in der gewünschten Höhe in Bildpunkten."""
        family = next((name for name in candidates if name in self._families), None)
        if family is None:
            family = tkfont.nametofont("TkDefaultFont").actual("family")
        if family in STRONG_BY_ITSELF:
            weight = "normal"  # diese Schnitte sind von sich aus kräftig
        return tkfont.Font(root=self.root, family=family, size=-self._px(pixels), weight=weight)

    def _fit(self, text: str, font, width: int) -> str:
        """Kürzt einen Text mit «…», bis er in die Breite passt."""
        if font.measure(text) <= width:
            return text
        while text and font.measure(text + "…") > width:
            text = text[:-1]
        return text.rstrip() + "…"

    def _set_icon(self, icon_dir) -> None:
        """Setzt das PYT-Zeichen als Fenstersymbol (unter Windows auch in der Taskleiste)."""
        if not icon_dir:
            return
        try:
            if sys.platform == "win32":
                self.root.iconbitmap(default=str(icon_dir / "pyt.ico"))
            else:
                self._icon = tk.PhotoImage(master=self.root, file=str(icon_dir / "icon-64.png"))
                self.root.iconphoto(True, self._icon)
        except tk.TclError:
            log.warning("Fenstersymbol aus %s konnte nicht geladen werden", icon_dir)

    def _mark(self, size: int, name: str = "icon", sizes: tuple = ICON_SIZES):
        """Ein Bild der Uhrfigur in der Grösse, die am besten passt. None, wenn es sich nicht laden lässt.

        name: «icon» ist das Logo, «mascot-point» die Figur, die auf dich zeigt.
        """
        if not self._icon_dir:
            return None
        best = min(sizes, key=lambda candidate: abs(candidate - size))
        if (name, best) not in self._marks:
            try:
                self._marks[name, best] = tk.PhotoImage(
                    master=self.root, file=str(self._icon_dir / f"{name}-{best}.png"))
            except tk.TclError:
                log.warning("Bild %s-%s.png in %s nicht gefunden", name, best, self._icon_dir)
                self._marks[name, best] = None
        return self._marks[name, best]

    # ------------------------------------------------------------------
    # Aufbau
    # ------------------------------------------------------------------

    def _build(self) -> None:
        px = self._px
        theme = self.theme
        self._f_counter = self._font(COUNTER_FONTS, 58, "bold")
        self._f_figure = self._font(DISPLAY_FONTS, 25, "bold")
        self._f_key = self._font(DISPLAY_FONTS, 24, "bold")
        self._f_title = self._font(DISPLAY_FONTS, 23, "bold")
        self._f_toast = self._font(DISPLAY_FONTS, 20, "bold")
        self._f_text = self._font(TEXT_FONTS, 14)
        self._f_strong = self._font(STRONG_FONTS, 14, "bold")
        self._f_body = self._font(TEXT_FONTS, 16)
        self._f_small = self._font(TEXT_FONTS, 12)
        self._f_label = self._font(STRONG_FONTS, 12, "bold")

        # Rund um jede Taste bleibt Platz für den Fokusring. Der Rand des Fensters ist um so viel schmaler,
        # damit das Feld und die kleinen Tasten darunter links auf einer Linie stehen.
        key_margin = px(4)
        frame = tk.Frame(self.root, bg=theme.page, padx=px(16) - key_margin, pady=px(16))
        frame.pack(fill="both", expand=True)
        self._frame = frame

        # Das Feld mit Zählwerk, Zustand und Stempeltaste.
        # Ruhig, solange ausgestempelt ist; orange, sobald die Uhr läuft.
        width, pad = px(392), px(22)
        counter_cap = round(CAP_HEIGHT * px(58))
        base_counter = px(22) + counter_cap
        base_state = base_counter + px(31)
        key_top = base_state + px(17)
        key_height, key_depth = px(60), px(6)
        height = key_top + key_height + key_depth + px(20)
        lamp = px(12)
        self._hero_box = (width, height, pad)
        self._hero_lamp = (pad + lamp / 2 + px(1), base_state - round(0.36 * px(14)), lamp)
        # Der Lichtschein endet oberhalb der Taste, denn ihr Bild bringt den glatten gelben Grund mit.
        self._hero_glow = (width - px(34), px(4), key_top - key_margin - px(4) - 1)

        hero = tk.Canvas(frame, width=width, height=height, bg=theme.page, highlightthickness=0, bd=0, takefocus=1)
        hero.pack(padx=key_margin)
        self._hero = hero
        self._hero_images = {
            False: self._images.photo(self._hero_png(False)),
            True: self._images.photo(self._hero_png(True)),
        }
        self._hero_image = hero.create_image(0, 0, anchor="nw", image=self._hero_images[False])
        self._digits = hero.create_text(
            pad - px(2), base_counter - self._f_counter.metrics("ascent"),
            text="00:00:00", font=self._f_counter, anchor="nw", fill=theme.counter_dim,
        )
        figure_cap = round(CAP_HEIGHT * px(25))
        self._today_value = hero.create_text(
            width - pad, base_counter - self._f_figure.metrics("ascent"),
            text="", font=self._f_figure, anchor="ne", fill=theme.ink,
        )
        self._today_label = hero.create_text(
            width - pad, base_counter - figure_cap - px(7) - self._f_label.metrics("ascent"),
            text=self.t("punch.today"), font=self._f_label, anchor="ne", fill=theme.ink,
        )
        self._state_left = pad + lamp + px(10)
        self._state = hero.create_text(
            self._state_left, base_state - self._f_strong.metrics("ascent"),
            text="", font=self._f_strong, anchor="nw", fill=theme.ink,
        )
        self._punch = Key(
            self._images, hero, pad, key_top, width - 2 * pad, key_height, self.toggle,
            depth=key_depth, radius=px(19), line_width=2.5 * self._scale, margin=key_margin,
        )
        self._punch_lamp = (px(27), px(15))  # Mitte der Lampe ab linkem Rand der Taste, Grösse
        self._punch_text = px(49)  # hier beginnt die Beschriftung
        self._watch_focus(hero, self._punch)

        # Darunter: zwei kleine Tasten und die Adresse der Seite.
        row = tk.Frame(frame, bg=theme.page)
        row.pack(fill="x", pady=(px(10), 0))
        self._small_key(row, self.t("window.open"), self.open_browser).pack(side="left")
        self._small_key(row, self.t("window.quit"), self.ask_quit).pack(side="left", padx=(px(2), 0))
        tk.Label(
            frame, text=self._fit(self.t("window.address", url=self.url), self._f_small, width - px(8)),
            font=self._f_small, bg=theme.page, fg=theme.ink_soft, anchor="w",
        ).pack(fill="x", padx=(key_margin + px(2), 0), pady=(px(6), 0))

        if not self._input_watched:
            # Nur einmal: Beim Neuaufbau (Wechsel der Sprache) bleibt das Fenster selbst bestehen.
            self._input_watched = True
            self.root.bind("<KeyPress>", self._by_keyboard, add="+")
            self.root.bind("<ButtonPress>", self._by_mouse, add="+")
        hero.focus_set()

    def _hero_png(self, on: bool) -> bytes:
        """Das Bild des runden Feldes: ruhig oder gelb mit Lichtschein, dazu die Lampe vor der Zustandszeile."""
        theme, light = self.theme, look.LIGHT
        width, height, _pad = self._hero_box
        lamp_x, lamp_y, lamp_size = self._hero_lamp
        glow_x, glow_y, glow_reach = self._hero_glow
        if on:
            return look.hero_png(
                width, height, self._px(26), light.butter, theme.page,
                glow=(glow_x, glow_y, glow_reach, look.GLOW, 0.8),
                lamp=(lamp_x, lamp_y, lamp_size, light.lamp_on, True),
            )
        return look.hero_png(
            width, height, self._px(26), theme.track, theme.page,
            lamp=(lamp_x, lamp_y, lamp_size, theme.lamp_off, False),
        )

    def _small_key(self, parent, text: str, command) -> tk.Canvas:
        """Eine kleine helle Taste auf dem Fenstergrund."""
        px = self._px
        theme = self.theme
        margin, depth = px(4), px(3)
        width, height = self._f_strong.measure(text) + 2 * px(18), px(36)
        canvas = tk.Canvas(
            parent, width=width + 2 * margin, height=height + depth + 2 * margin,
            bg=theme.page, highlightthickness=0, bd=0, takefocus=1,
        )
        key = Key(
            self._images, canvas, margin, margin, width, height, command,
            depth=depth, radius=height / 2, line_width=1.5 * self._scale, margin=margin,
        )
        key.style(
            face=theme.card, face_hover=theme.butter_soft, line=theme.line, slab=theme.line,
            text=theme.ink, background=theme.page, focus=theme.focus,
        )
        cap = round(TEXT_CAP_HEIGHT * px(14))
        key.labels([(text, self._f_strong, px(18), (height + cap) // 2)])
        self._watch_focus(canvas, key)
        return canvas

    def _watch_focus(self, canvas, key) -> None:
        """Macht eine Taste mit Tab erreichbar und mit Leertaste oder Eingabetaste bedienbar."""
        self._focusable.append((canvas, key))
        key.on_press = canvas.focus_set
        canvas.bind("<Key-Return>", lambda _event: key.flash())
        canvas.bind("<Key-space>", lambda _event: key.flash())
        canvas.bind("<FocusIn>", lambda _event: self._show_focus(), add="+")
        canvas.bind("<FocusOut>", lambda _event: self._show_focus(), add="+")

    def _by_keyboard(self, _event) -> None:
        if not self._keyboard:
            self._keyboard = True
            self._show_focus()

    def _by_mouse(self, _event) -> None:
        if self._keyboard:
            self._keyboard = False
            self._show_focus()

    def _show_focus(self) -> None:
        """Zeigt den Fokusring an der Taste, die mit der Tastatur erreicht wurde – und nur dann."""
        try:
            current = self.root.focus_get()
        except (KeyError, tk.TclError):
            current = None  # der Fokus liegt gerade in einem Meldungsfenster
        for canvas, key in self._focusable:
            focused = self._keyboard and canvas is current
            if key.focused != focused:
                key.focused = focused
                key.draw()

    def _build_plain(self) -> None:
        """Das schlichte Fenster aus gewöhnlichen Knöpfen: der Ersatz, falls das gezeichnete nicht gelingt."""
        px = self._px
        theme = self.theme
        self._f_text = self._font(TEXT_FONTS, 14)
        self._f_strong = self._font(TEXT_FONTS, 14, "bold")
        self._f_body = self._font(TEXT_FONTS, 16)
        self._f_small = self._font(TEXT_FONTS, 12)
        digits = self._font(TEXT_FONTS, 34, "bold")

        frame = tk.Frame(self.root, bg=theme.page, padx=px(16), pady=px(14))
        frame.pack(fill="both", expand=True)
        self._frame = frame
        self._plain_digits = tk.Label(
            frame, text="00:00:00", font=digits, bg=theme.page, fg=theme.counter_dim, anchor="w",
        )
        self._plain_digits.pack(fill="x")
        self._plain_state = tk.Label(
            frame, text="", font=self._f_text, bg=theme.page, fg=theme.ink, anchor="w", justify="left",
            wraplength=px(380),
        )
        self._plain_state.pack(fill="x", pady=(px(4), px(10)))
        row = tk.Frame(frame, bg=theme.page)
        row.pack(fill="x")
        self._plain_punch = tk.Button(row, text=self.t("window.punch_in"), font=self._f_strong, command=self.toggle)
        self._plain_punch.pack(side="left")
        tk.Button(row, text=self.t("window.open"), font=self._f_text, command=self.open_browser).pack(
            side="left", padx=(px(8), 0))
        tk.Button(row, text=self.t("window.quit"), font=self._f_text, command=self.ask_quit).pack(
            side="left", padx=(px(8), 0))
        tk.Label(
            frame, text=self.t("window.address", url=self.url), font=self._f_small, bg=theme.page,
            fg=theme.ink_soft, anchor="w",
        ).pack(fill="x", pady=(px(12), 0))
        self._plain_punch.focus_set()

    # ------------------------------------------------------------------
    # Betrieb
    # ------------------------------------------------------------------

    @property
    def is_plain(self) -> bool:
        """Ob statt des gezeichneten Fensters das schlichte aus gewöhnlichen Knöpfen erscheint."""
        return self._plain

    def run(self) -> None:
        """Zeigt das Fenster und kehrt zurück, wenn es geschlossen wurde."""
        self.root.mainloop()

    def post(self, kind: str, payload=None) -> None:
        """Aus anderen Threads: bittet das Fenster um etwas (z. B. eine Einblendung)."""
        self._events.put((kind, payload))

    def toggle(self) -> None:
        try:
            self.tracker.toggle("window")
        except Exception:
            log.exception("Stempeln im Programmfenster fehlgeschlagen")
        self._update()

    def ask_quit(self) -> None:
        running = False
        try:
            running = self.tracker.status()["running"] is not None
        except Exception:
            log.exception("Stand konnte nicht gelesen werden")
        text = self.t("window.quit_running") if running else self.t("window.quit_plain")
        try:
            if messagebox.askokcancel(self.t("window.quit_title"), text, parent=self.root, icon="question"):
                self.root.destroy()
        except tk.TclError:
            pass  # Das Fenster wurde inzwischen auf anderem Weg geschlossen.

    def relabel(self) -> None:
        """Beschriftet das Fenster neu, nachdem die Sprache gewechselt hat.

        Der Inhalt wird neu aufgebaut, denn die Tasten sind so breit wie ihre Beschriftung.
        Einblendungen und eine offene Erinnerung bleiben, wie sie sind; die nächste kommt in der neuen Sprache.
        """
        old = self._frame
        before = (self._focusable, self._shown)
        self._focusable, self._shown = [], {}
        if old is not None:
            old.pack_forget()
        try:
            if self._plain:
                self._build_plain()
            else:
                self._build()
        except Exception:
            log.exception("Das Programmfenster liess sich nicht neu beschriften")
            if self._frame is not old and self._frame is not None:
                self._frame.destroy()
            self._frame = old
            self._focusable, self._shown = before
            if old is not None:
                old.pack(fill="both", expand=True)
            return
        if old is not None:
            old.destroy()
        self._badge.description = self.t("window.taskbar_running")
        self._badge_time = 0.0  # das Lämpchen bekommt seinen Text beim nächsten Takt in der neuen Sprache
        self._update()

    def _refresh(self) -> None:
        """Zeichnet Zählwerk und Zustand regelmässig neu."""
        try:
            self._update()
        except Exception:
            log.exception("Das Programmfenster liess sich nicht auffrischen")
        self._jobs["refresh"] = self.root.after(REFRESH_MS, self._refresh)

    def _poll(self) -> None:
        """Sieht in kurzen Abständen nach, ob ein anderer Thread etwas vom Fenster will."""
        if self._drain_events():
            return
        self._jobs["poll"] = self.root.after(EVENT_MS, self._poll)

    def _on_destroy(self, event) -> None:
        """Das Fenster wird geschlossen: Nichts soll danach noch von selbst loslaufen."""
        if event.widget is not self.root:
            return
        self._badge.close()
        jobs, self._jobs = self._jobs, {}
        if self._toast_job is not None:
            jobs["toast"] = self._toast_job
            self._toast_job = None
        for job in jobs.values():
            try:
                self.root.after_cancel(job)
            except tk.TclError:
                pass

    def _drain_events(self) -> bool:
        """Arbeitet die Wünsche anderer Threads ab. Gibt True zurück, wenn das Fenster geschlossen wurde."""
        while True:
            try:
                kind, payload = self._events.get_nowait()
            except queue.Empty:
                return False
            if kind == "quit":
                try:
                    self.root.destroy()
                except tk.TclError:
                    pass
                return True
            try:
                if kind == "toast":
                    self.show_toast(*payload)
                    self._update()  # das Fenster zeigt den neuen Stand sofort, nicht erst beim nächsten Takt
                elif kind == "reminder":
                    self.show_reminder(payload)
                elif kind == "reminder_cleared":
                    self._close_reminder(payload)
                elif kind == "language":
                    self.relabel()
            except Exception:
                # Ein Fehler bei einer Einblendung darf die übrigen Wünsche nicht aufhalten.
                log.exception("Wunsch «%s» an das Programmfenster ist fehlgeschlagen", kind)

    def _update(self) -> None:
        try:
            status = self.tracker.status()
        except Exception:
            log.exception("Stand konnte nicht gelesen werden")
            return
        running = status["running"]
        today = format_hm(status["today"]["seconds"])
        if running:
            try:
                clock = parse_iso(running["start"]).astimezone().strftime("%H:%M")
            except (KeyError, ValueError, TypeError):
                clock = ""
            name = self._project_name(running["project"], status)
            view = {
                "on": True, "digits": _clock_text(running["seconds"]), "today": today,
                "state": self.t("punch.state_on", project=name, time=clock), "hint": "",
            }
        else:
            name = self._project_name(status.get("last_project"), status)
            state = self.t("punch.state_off")
            pause = status.get("pause")
            if pause:
                # Seit dem Ausstempeln läuft eine Pause; das Fenster sagt, wofür und seit wann.
                try:
                    since = parse_iso(pause["start"]).astimezone().strftime("%H:%M")
                    state = self.t("punch.state_pause", kind=self.t(f"pause.kind_{pause['kind']}"), time=since)
                except (KeyError, ValueError, TypeError):
                    pass
            view = {
                "on": False, "digits": "00:00:00", "today": today,
                "state": state, "hint": self.t("punch.resume", project=name),
            }
        if self._plain:
            self._show_plain(view)
        else:
            self._show(view)
        self._show_running(view["on"])

    def _show_running(self, on: bool) -> None:
        """Fenstersymbol und Taskleiste zeigen, ob die Zeit läuft, so wie das Favicon im Browser.

        Das Fenstersymbol bekommt einen grünen Handschuh (Titelleiste, Alt+Tab und, wo Windows es übernimmt,
        die Taskleiste). Zusätzlich legt Windows ein grünes Lämpchen auf die Schaltfläche in der Taskleiste;
        das klappt auch dort, wo Windows ein geändertes Fenstersymbol nicht übernimmt.
        """
        if on != self._icon_on:
            self._icon_on = on
            self._apply_icon(on)
        if not self._badge.supported:
            return
        now = time.monotonic()
        due = on != self._badge_on or (on and now - self._badge_time >= BADGE_REFRESH_S)
        if not due or now < self._badge_retry_at:
            return
        if self._badge.show(window_handle(self.root), on):
            self._badge_on, self._badge_time, self._badge_failures = on, now, 0
            self._badge_retry_at = 0.0
        else:
            # Kurz nach dem Start gibt es die Schaltfläche in der Taskleiste noch nicht: später nochmals.
            self._badge_failures += 1
            self._badge_retry_at = now + BADGE_RETRY_S[self._badge_failures >= 5]

    def _apply_icon(self, on: bool) -> None:
        if not self._icon_dir:
            return
        try:
            if sys.platform == "win32":
                # Ohne «default»: nur dieses Fenster. Einblendungen und Erinnerungen behalten das Logo.
                self.root.iconbitmap(str(self._icon_dir / ("pyt-running.ico" if on else "pyt.ico")))
                return
            if on and self._running_icon is None:
                self._running_icon = tk.PhotoImage(master=self.root, file=str(self._icon_dir / "icon-running-64.png"))
            photo = self._running_icon if on else self._icon
            if photo is not None:
                self.root.iconphoto(False, photo)
        except tk.TclError:
            log.warning("Fenstersymbol für «%s» nicht gefunden", "eingestempelt" if on else "ausgestempelt")

    def _show(self, view: dict) -> None:
        """Überträgt den Stand ins gezeichnete Fenster. Angefasst wird nur, was sich geändert hat."""
        shown, hero, theme, light = self._shown, self._hero, self.theme, look.LIGHT
        width, _height, pad = self._hero_box
        on = view["on"]
        if shown.get("on") != on:
            ink = light.ink if on else theme.ink
            hero.itemconfigure(self._hero_image, image=self._hero_images[on])
            hero.itemconfigure(self._digits, fill=ink if on else theme.counter_dim)
            for item in (self._today_label, self._today_value, self._state):
                hero.itemconfigure(item, fill=ink)
            lamp_x, lamp_size = self._punch_lamp
            if on:
                self._punch.style(
                    face=light.latched, face_hover=look.mix(light.latched, "#808080", 0.14),
                    line=light.key_line, slab=light.slab, text=light.on_latched, background=light.butter,
                    focus=light.focus, latched=True,
                    lamp=light.lamp_on, lamp_ring=True, lamp_x=lamp_x, lamp_size=lamp_size,
                )
            else:
                self._punch.style(
                    face=theme.butter, face_hover=theme.butter_hover, line=theme.key_line, slab=theme.slab,
                    text=light.ink, background=theme.track, focus=theme.focus,
                    lamp=look.mix(theme.butter, light.ink, 0.32), lamp_x=lamp_x, lamp_size=lamp_size,
                )
        if shown.get("on") != on or shown.get("hint") != view["hint"]:
            height = self._punch.height
            cap = round(CAP_HEIGHT * self._px(24))
            if on or not view["hint"]:
                lines = [(self.t("window.punch_out" if on else "window.punch_in"), self._f_key,
                          self._punch_text, (height + cap) // 2)]
            else:
                room = self._punch.width - self._punch_text - self._px(18)
                lines = [
                    (self.t("window.punch_in"), self._f_key, self._punch_text, height // 2 + self._px(3)),
                    (self._fit(view["hint"], self._f_small, room), self._f_small,
                     self._punch_text + self._px(1), height // 2 + self._px(19)),
                ]
            self._punch.labels(lines)
        if shown.get("digits") != view["digits"]:
            hero.itemconfigure(self._digits, text=view["digits"])
        if shown.get("today") != view["today"] or shown.get("digits") != view["digits"]:
            # «Heute» weicht, falls das Zählwerk nach sehr vielen Stunden einmal so breit wird.
            room = width - 2 * pad - self._f_counter.measure(view["digits"]) - self._px(14)
            fits = self._f_figure.measure(view["today"]) <= room
            hero.itemconfigure(self._today_value, text=view["today"], state="normal" if fits else "hidden")
            hero.itemconfigure(self._today_label, state="normal" if fits else "hidden")
        if shown.get("state") != view["state"]:
            room = width - pad - self._state_left
            hero.itemconfigure(self._state, text=self._fit(view["state"], self._f_strong, room))
        self._shown = view

    def _show_plain(self, view: dict) -> None:
        theme = self.theme
        if self._shown == view:
            return
        self._plain_digits.configure(text=view["digits"], fg=theme.ink if view["on"] else theme.counter_dim)
        today = f'{self.t("punch.today")} {view["today"]}'
        self._plain_state.configure(text=f'{view["state"]}\n{today}')
        self._plain_punch.configure(text=self.t("window.punch_out" if view["on"] else "window.punch_in"))
        self._shown = view

    def _project_name(self, project_id, status=None) -> str:
        if project_id is None:
            return self.t("project.general")
        rev = status.get("rev") if status else None
        if rev is None or self._names[0] != rev:
            self._names = (rev, {project["id"]: project["name"] for project in self.tracker.list_projects()})
        return self._names[1].get(project_id) or self.t("project.unknown")

    def _on_error(self, kind, value, traceback) -> None:
        log.error("Fehler im Programmfenster", exc_info=(kind, value, traceback))

    # ------------------------------------------------------------------
    # Fenster, die sich über andere Programme legen
    # ------------------------------------------------------------------

    def _overlay(self) -> tuple:
        """Ein randloses Fenster, das über allen anderen Programmen liegt, mit einer Zeichenfläche darin.

        Unter Windows bekommt es runde Ecken: Alles in der Farbe look.CLEAR scheint durch.
        Anderswo steht die Karte in einem eckigen Rahmen in der Farbe ihres Randes.
        """
        window = self._bare_window()
        see_through = False
        if sys.platform == "win32":
            try:
                window.attributes("-transparentcolor", look.CLEAR)
                see_through = True
            except tk.TclError:
                log.debug("Durchsichtige Ecken nicht möglich", exc_info=True)
        background = look.CLEAR if see_through else look.LIGHT.key_line
        window.configure(bg=background)
        canvas = tk.Canvas(window, bg=background, highlightthickness=0, bd=0)
        canvas.pack()
        return window, canvas, see_through

    def _bare_window(self) -> tk.Toplevel:
        """Ein Fenster ohne Rahmen und Titelleiste, das über allen anderen liegt. Noch unsichtbar."""
        window = tk.Toplevel(self.root)
        window.withdraw()
        window.overrideredirect(True)
        try:
            window.attributes("-topmost", True)
        except tk.TclError:
            pass
        return window

    def _card(self, canvas, card: look.CardLook, see_through: bool, mark=None, mark_at=(0, 0)) -> None:
        """Legt das Bild der Karte unter alles, was schon auf der Zeichenfläche liegt."""
        image = self._images.photo(look.card_png(card, see_through))
        if mark is not None:
            # Das PYT-Zeichen wird fest ins Bild der Karte gesetzt.
            self.root.tk.call(str(image), "copy", str(mark), "-to", int(mark_at[0]), int(mark_at[1]))
        width, height = card.size
        canvas.configure(width=width, height=height)
        canvas.tag_lower(canvas.create_image(0, 0, anchor="nw", image=image))
        canvas.card_image = image  # tkinter zeigt ein Bild nur, solange jemand es festhält

    @staticmethod
    def _place(window: tk.Toplevel, x: int, y: int) -> None:
        window.geometry(f"+{x}+{y}")
        window.deiconify()
        window.update_idletasks()
        _keep_focus_elsewhere(window)

    # ------------------------------------------------------------------
    # Einblendung nach einem Druck auf Pedal oder Tastenkürzel
    # ------------------------------------------------------------------

    def feedback_text(self, event: str, payload: dict):
        """Titel und Zeile für die Einblendung zu einem Ereignis der Zeiterfassung."""
        if event == "started":
            title = self.t("toast.switched") if payload.get("switched") else self.t("toast.in")
            try:
                clock = parse_iso(payload["at"]).astimezone().strftime("%H:%M")
            except (KeyError, ValueError, TypeError):
                clock = ""
            detail = self.t("toast.in_detail", project=self._project_name(payload.get("project")), time=clock)
            return title, detail, True
        if payload.get("saved"):
            detail = self.t("toast.out_detail", duration=self._duration_words(payload.get("seconds", 0)))
        else:
            detail = self.t("toast.out_discarded")
        return self.t("toast.out"), detail, False

    def _duration_words(self, seconds: float) -> str:
        """Dauer in Worten, z. B. «1 Std. 13 Min.» oder «40 Sek.»."""
        total = max(0, int(seconds))
        hours, minutes = total // 3600, total % 3600 // 60
        if hours and minutes:
            return self.t("duration.hours_minutes", hours=hours, minutes=minutes)
        if hours:
            return self.t("duration.hours", hours=hours)
        if minutes:
            return self.t("duration.minutes", minutes=minutes)
        return self.t("duration.seconds", seconds=total)

    def show_toast(self, title: str, detail: str, lamp_on: bool) -> None:
        """Blendet unten rechts kurz eine Rückmeldung ein, ohne dem aktiven Programm den Fokus zu nehmen.

        Gelb heisst auch hier: Die Uhr läuft. Nach dem Ausstempeln ist die Karte weiss.
        """
        self._close_toast()
        toast = None
        if not self._plain:
            try:
                toast = self._toast_card(title, detail, lamp_on)
            except Exception:
                log.exception("Die Einblendung liess sich nicht zeichnen; sie erscheint in schlichter Form")
        if toast is None:
            toast = self._toast_plain(title, detail, lamp_on)
        toast.update_idletasks()
        width, height = toast.winfo_reqwidth(), toast.winfo_reqheight()
        x = toast.winfo_screenwidth() - width - self._px(24)
        y = toast.winfo_screenheight() - height - self._px(72)  # über der Taskleiste
        self._place(toast, x, y)
        self._toast = toast
        self._toast_job = self.root.after(TOAST_MS, self._close_toast)

    def _toast_card(self, title: str, detail: str, lamp_on: bool) -> tk.Toplevel:
        px = self._px
        light = look.LIGHT
        window, canvas, see_through = self._overlay()
        try:
            pad, lamp, gap = px(22), px(14), px(14)
            left = pad + lamp + gap
            title = self._fit(title, self._f_toast, px(420))
            detail = self._fit(detail, self._f_text, px(420))
            text_width = max(self._f_toast.measure(title), self._f_text.measure(detail))
            width, height = max(px(260), left + text_width + pad), px(74)
            card = look.CardLook(
                width=width, height=height, radius=px(22), line_width=2.5 * self._scale, depth=px(6),
                fill=light.butter if lamp_on else light.card, line=light.key_line, slab=light.slab,
                lamp=light.lamp_on if lamp_on else light.lamp_off, lamp_ring=lamp_on,
                lamp_x=pad + lamp / 2, lamp_y=height / 2, lamp_size=lamp,
            )
            canvas.create_text(
                left, height // 2 - px(4) - self._f_toast.metrics("ascent"),
                text=title, font=self._f_toast, anchor="nw", fill=light.ink,
            )
            canvas.create_text(
                left, height // 2 + px(17) - self._f_text.metrics("ascent"),
                text=detail, font=self._f_text, anchor="nw", fill=light.ink,
            )
            self._card(canvas, card, see_through)
        except Exception:
            window.destroy()
            raise
        return window

    def _toast_plain(self, title: str, detail: str, lamp_on: bool) -> tk.Toplevel:
        px = self._px
        light = look.LIGHT
        fill = light.butter if lamp_on else light.card
        window = self._bare_window()
        window.configure(bg=light.key_line)
        body = tk.Frame(window, bg=fill, padx=px(18), pady=px(12))
        body.pack(padx=px(3), pady=(px(3), px(8)))
        tk.Label(body, text=title, font=self._f_strong, bg=fill, fg=light.ink, anchor="w").pack(fill="x")
        tk.Label(body, text=detail, font=self._f_text, bg=fill, fg=light.ink, anchor="w").pack(fill="x")
        return window

    def _close_toast(self) -> None:
        if self._toast_job is not None:
            try:
                self.root.after_cancel(self._toast_job)
            except tk.TclError:
                pass
            self._toast_job = None
        if self._toast is not None:
            try:
                self._toast.destroy()
            except tk.TclError:
                pass
            self._toast = None

    # ------------------------------------------------------------------
    # Erinnerung an eine Bewegungspause oder einen Arbeitsanker
    # ------------------------------------------------------------------

    def show_reminder(self, item: dict) -> None:
        """Legt die Erinnerung auf den Bildschirm, über alle anderen Programme.

        Die Karte hat einen gelben Kopf, einen dunklen Rand und sitzt auf einem dunklen Sockel:
        So hebt sie sich von hellen wie von dunklen Fenstern ab.

        Das Fenster nimmt dem Programm, in dem gerade getippt wird, den Fokus nicht weg.
        So landet kein Tastendruck versehentlich auf einer der Tasten; beantwortet wird
        die Erinnerung mit der Maus (oder im Browser).
        """
        self._close_reminder()
        window = None
        if not self._plain:
            try:
                window = self._reminder_card(item)
            except Exception:
                log.exception("Die Erinnerung liess sich nicht zeichnen; sie erscheint in schlichter Form")
        if window is None:
            window = self._reminder_plain(item)
        window.update_idletasks()
        width, height = window.winfo_reqwidth(), window.winfo_reqheight()
        x = (window.winfo_screenwidth() - width) // 2
        y = max(self._px(40), (window.winfo_screenheight() - height) // 3)
        self._place(window, x, y)
        self._reminder = (item["id"], window)

    def _reminder_texts(self, item: dict) -> tuple:
        """Titel, Text, Hinweis und die drei Antworten einer Erinnerung."""
        anchor = item.get("kind") == "anchor"
        return (
            self.t("breaks.reminder_anchor" if anchor else "breaks.reminder_move"),
            item.get("text") or self.t("breaks.reminder_generic"),
            self.t("breaks.reminder_test") if item.get("test") else "",
            [
                (self.t("breaks.anchor_done" if anchor else "breaks.done"), "done"),
                (self.t("breaks.later", minutes=SNOOZE_MINUTES), "snooze"),
                (self.t("breaks.skip"), "skip"),
            ],
        )

    def _reminder_card(self, item: dict) -> tk.Toplevel:
        px = self._px
        light = look.LIGHT
        title, text, note, answers = self._reminder_texts(item)
        item_id = item["id"]
        window, canvas, see_through = self._overlay()
        try:
            pad, head, line = px(26), px(84), 3 * self._scale
            key_height, key_depth, key_gap, key_pad = px(44), px(4), px(10), px(20)
            key_widths = [self._f_strong.measure(label) + 2 * key_pad for label, _action in answers]
            keys_width = sum(key_widths) + key_gap * (len(answers) - 1)
            # Im roten Kopf zeigt die Uhrfigur auf dich, frei nach dem Werbeplakat mit Onkel Sam von 1917.
            mark = self._mark(px(68), "mascot-point", (64, 96, 128, 192))
            mark_size = mark.width() if mark is not None else 0
            title_left = pad + (mark_size + px(13) if mark is not None else 0)
            width = max(px(520), keys_width + 2 * pad)
            title = self._fit(title, self._f_title, width - title_left - pad)

            cap = round(CAP_HEIGHT * px(23))
            canvas.create_text(
                title_left, (head + cap) // 2 + px(1) - self._f_title.metrics("ascent"),
                text=title, font=self._f_title, anchor="nw", fill=light.card,
            )
            y = head + px(22)
            body = canvas.create_text(
                pad, y, text=text, font=self._f_body, anchor="nw", fill=light.ink, width=width - 2 * pad,
            )
            y = canvas.bbox(body)[3]
            if note:
                hint = canvas.create_text(
                    pad, y + px(6), text=note, font=self._f_text, anchor="nw", fill=light.ink_soft,
                    width=width - 2 * pad,
                )
                y = canvas.bbox(hint)[3]
            keys_top = y + px(22)
            height = keys_top + key_height + key_depth + px(24)

            cap = round(TEXT_CAP_HEIGHT * px(14))
            x = pad
            for index, ((label, action), key_width) in enumerate(zip(answers, key_widths)):
                key = Key(
                    self._images, canvas, x, keys_top, key_width, key_height,
                    lambda action=action: self._answer(item_id, action),
                    depth=key_depth, radius=key_height / 2, line_width=(2.5 if index == 0 else 1.5) * self._scale,
                )
                key.style(
                    face=light.butter if index == 0 else light.card,
                    face_hover=light.butter_hover if index == 0 else light.butter_soft,
                    line=light.key_line, slab=light.slab, text=light.ink, background=light.card, focus=None,
                )
                key.labels([(label, self._f_strong, key_pad, (key_height + cap) // 2)])
                x += key_width + key_gap

            card = look.CardLook(
                width=width, height=height, radius=px(24), line_width=line, depth=px(10),
                fill=light.card, line=light.key_line, slab=light.slab, head=head, head_fill=look.POSTER_RED,
            )
            self._card(canvas, card, see_through, mark, (pad, (head + round(line) - mark_size) // 2 + px(1)))
        except Exception:
            window.destroy()
            raise
        return window

    def _reminder_plain(self, item: dict) -> tk.Toplevel:
        px = self._px
        light = look.LIGHT
        title, text, note, answers = self._reminder_texts(item)
        item_id = item["id"]
        window = self._bare_window()
        window.configure(bg=light.key_line)
        inner = tk.Frame(window, bg=light.card)
        inner.pack(padx=px(4), pady=(px(4), px(10)))
        tk.Label(
            inner, text=title, font=self._f_strong, bg=light.butter, fg=light.ink, anchor="w",
            padx=px(22), pady=px(14),
        ).pack(fill="x")
        body = tk.Frame(inner, bg=light.card, padx=px(22), pady=px(18))
        body.pack(fill="both", expand=True)
        tk.Label(
            body, text=text, font=self._f_body, bg=light.card, fg=light.ink, anchor="w", justify="left",
            wraplength=px(440),
        ).pack(fill="x")
        if note:
            tk.Label(body, text=note, font=self._f_text, bg=light.card, fg=light.ink_soft, anchor="w").pack(
                fill="x", pady=(px(6), 0))
        buttons = tk.Frame(body, bg=light.card)
        buttons.pack(fill="x", pady=(px(18), 0))
        for index, (label, action) in enumerate(answers):
            tk.Button(
                buttons, text=label, font=self._f_strong if index == 0 else self._f_text, takefocus=0,
                command=lambda action=action: self._answer(item_id, action),
            ).pack(side="left", padx=(0 if index == 0 else px(8), 0))
        return window

    def _answer(self, item_id: str, action: str) -> None:
        """Eine Taste der Erinnerung wurde gedrückt."""
        if self.health is not None:
            try:
                self.health.answer(item_id, action)
            except Exception:
                # Schon im Browser beantwortet oder Programm inzwischen gewechselt: Das Fenster schliesst trotzdem.
                log.info("Erinnerung %s war nicht mehr offen", item_id)
        self._close_reminder(item_id)

    def _close_reminder(self, item_id=None) -> None:
        """Schliesst die angezeigte Erinnerung. Mit Kennung nur, wenn es noch dieselbe ist."""
        if self._reminder is None:
            return
        shown_id, window = self._reminder
        if item_id is not None and item_id != shown_id:
            return
        self._reminder = None
        try:
            window.destroy()
        except tk.TclError:
            pass


def show_fatal_error(title: str, text: str) -> None:
    """Zeigt einen Fehler, der den Start verhindert, als Meldungsfenster."""
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror(title, text, parent=root)
    root.destroy()


def _prepare_windows() -> None:
    """Windows: scharfe Darstellung bei Bildschirmskalierung und eigenes Symbol in der Taskleiste."""
    if sys.platform != "win32":
        return
    import ctypes

    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        log.debug("DPI-Einstellung nicht möglich", exc_info=True)
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("PYT.PunchYourTime")
    except Exception:
        log.debug("Taskleisten-Kennung nicht möglich", exc_info=True)


def _load_fonts(font_dir) -> None:
    """Macht die mitgelieferten Schriften für dieses Programm benutzbar, ohne sie zu installieren.

    Gelingt das nicht, nimmt das Fenster Schriften, die der Rechner schon hat.
    """
    files = [font_dir / name for name in look.FONT_FILES]
    files = [path for path in files if path.is_file()]
    if not files:
        return
    try:
        import ctypes

        if sys.platform == "win32":
            add = ctypes.windll.gdi32.AddFontResourceExW
            add.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_void_p]
            add.restype = ctypes.c_int
            private = 0x10  # FR_PRIVATE: nur für dieses Programm, bis es endet
            for path in files:
                if not add(str(path), private, None):
                    log.warning("Schrift %s liess sich nicht laden", path.name)
        elif sys.platform.startswith("linux"):
            fontconfig = ctypes.CDLL("libfontconfig.so.1")
            fontconfig.FcConfigAppFontAddFile.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
            fontconfig.FcConfigAppFontAddFile.restype = ctypes.c_int
            for path in files:
                if not fontconfig.FcConfigAppFontAddFile(None, os.fsencode(path)):
                    log.warning("Schrift %s liess sich nicht laden", path.name)
    except Exception:
        log.debug("Eigene Schriften nicht ladbar", exc_info=True)


def _prefers_dark() -> bool:
    """Ob Windows auf dunkle Darstellung für Apps gestellt ist. PYT_THEME=hell oder dunkel legt es fest."""
    wanted = os.environ.get("PYT_THEME", "").strip().lower()
    if wanted in ("dunkel", "dark"):
        return True
    if wanted in ("hell", "light") or sys.platform != "win32":
        return False
    try:
        import winreg

        path = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
            value, _kind = winreg.QueryValueEx(key, "AppsUseLightTheme")
        return value == 0
    except OSError:
        return False


def _window_handle(toplevel) -> int:
    """Windows: die Kennung des äusseren Fensters, das Windows als eigenständiges Fenster führt."""
    return int(toplevel.wm_frame(), 0)


def _dark_title_bar(toplevel) -> None:
    """Windows: Zur dunklen Darstellung gehört auch eine dunkle Titelleiste."""
    if sys.platform != "win32":
        return
    import ctypes

    try:
        handle = _window_handle(toplevel)
        set_attribute = ctypes.windll.dwmapi.DwmSetWindowAttribute
        set_attribute.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32]
        set_attribute.restype = ctypes.c_long
        value = ctypes.c_int(1)
        # 20 heisst die Einstellung seit Windows 10 (Ausgabe 2004), 19 in den Ausgaben davor.
        if set_attribute(handle, 20, ctypes.byref(value), ctypes.sizeof(value)) != 0:
            set_attribute(handle, 19, ctypes.byref(value), ctypes.sizeof(value))
        # Den Rahmen neu zeichnen lassen, ohne Lage oder Grösse zu ändern.
        set_position = ctypes.windll.user32.SetWindowPos
        set_position.argtypes = [ctypes.c_void_p] * 2 + [ctypes.c_int] * 4 + [ctypes.c_uint32]
        set_position.restype = ctypes.c_int
        set_position(handle, None, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0004 | 0x0010 | 0x0020)
    except Exception:
        log.debug("Dunkle Titelleiste nicht möglich", exc_info=True)


def _keep_focus_elsewhere(toplevel) -> None:
    """Windows: Ein eingeblendetes Fenster soll dem Programm, in dem gerade getippt wird, den Fokus nicht nehmen."""
    if sys.platform != "win32":
        return
    import ctypes

    try:
        user32 = ctypes.windll.user32
        handle = _window_handle(toplevel)
        get_style = getattr(user32, "GetWindowLongPtrW", user32.GetWindowLongW)
        set_style = getattr(user32, "SetWindowLongPtrW", user32.SetWindowLongW)
        get_style.restype = ctypes.c_ssize_t
        get_style.argtypes = [ctypes.c_void_p, ctypes.c_int]
        set_style.restype = ctypes.c_ssize_t
        set_style.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]
        gwl_exstyle = -20
        ws_ex_noactivate = 0x08000000
        ws_ex_toolwindow = 0x00000080
        style = get_style(handle, gwl_exstyle)
        set_style(handle, gwl_exstyle, style | ws_ex_noactivate | ws_ex_toolwindow)
    except Exception:
        log.debug("Fensterstil der Einblendung nicht änderbar", exc_info=True)
