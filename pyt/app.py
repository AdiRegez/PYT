"""Start von PYT: fügt Datenspeicher, Zeiterfassung, Bewegungspausen, Webserver, Tastenkürzel und Programmfenster zusammen."""

from __future__ import annotations

import argparse
import json
import logging
import logging.handlers
import os
import signal
import sys
import threading
import webbrowser
from pathlib import Path

from . import APP_TITLE, __version__
from .core import Tracker
from .health import HealthService
from .hotkey import HotkeyManager
from .i18n import I18n, resolve_language, system_language
from .paths import WEB_DIR, default_data_dir
from .server import HOST, AlreadyRunning, AppContext, create_server, stop_running_instance
from .storage import DEFAULT_CONFIG, StorageError, Store
from .timeutil import Clock, format_hm

log = logging.getLogger("pyt.app")

HEARTBEAT_SECONDS = 20
HEALTH_TICK_SECONDS = 1.0
LOG_BYTES = 512_000


def _ensure_streams() -> None:
    """Ohne Konsole (pythonw) gibt es keine Ausgabekanäle. Dann schluckt eine Attrappe alle Ausgaben."""
    for name in ("stdout", "stderr"):
        if getattr(sys, name) is None:
            setattr(sys, name, open(os.devnull, "w", encoding="utf-8"))


def _has_console() -> bool:
    try:
        return sys.stderr is not None and sys.stderr.isatty()
    except (AttributeError, ValueError):
        return False


def _setup_logging(data_dir: Path, verbose: bool, console: bool) -> None:
    """Schreibt das Protokoll nach pyt.log im Datenordner (höchstens rund 1,5 MB)."""
    log_path = data_dir / "pyt.log"
    root = logging.getLogger()
    root.setLevel(logging.DEBUG if verbose else logging.INFO)
    formatter = logging.Formatter("%(asctime)s %(levelname)-7s %(name)s: %(message)s")
    handler = logging.handlers.RotatingFileHandler(log_path, maxBytes=LOG_BYTES, backupCount=2, encoding="utf-8")
    handler.setFormatter(formatter)
    root.addHandler(handler)
    if console:
        stream = logging.StreamHandler()
        stream.setFormatter(formatter)
        root.addHandler(stream)

    def log_uncaught(kind, value, traceback):
        log.critical("Unbehandelter Fehler", exc_info=(kind, value, traceback))

    sys.excepthook = log_uncaught
    threading.excepthook = lambda args: log.critical(
        "Unbehandelter Fehler im Thread %s", args.thread.name if args.thread else "?",
        exc_info=(args.exc_type, args.exc_value, args.exc_traceback),
    )


def _fatal(title: str, text: str) -> None:
    """Meldet einen Fehler, der den Start verhindert: als Fenster, sonst auf der Konsole."""
    log.error("%s: %s", title, text)
    try:
        from .window import show_fatal_error

        show_fatal_error(title, text)
    except Exception:
        print(f"{title}\n{text}", file=sys.stderr)


def _beep(started: bool) -> None:
    """Windows: kurzer Ton als Rückmeldung, hoch beim Einstempeln, tief beim Ausstempeln."""
    try:
        import winsound
    except ImportError:
        return

    def play():
        try:
            if started:
                winsound.Beep(784, 90)
                winsound.Beep(1175, 130)
            else:
                winsound.Beep(523, 180)
        except RuntimeError:
            pass  # kein Tonausgabegerät

    threading.Thread(target=play, name="pyt-ton", daemon=True).start()


def _chime() -> None:
    """Windows: drei kurze Töne, wenn eine Erinnerung erscheint."""
    try:
        import winsound
    except ImportError:
        return

    def play():
        try:
            for frequency in (587, 740, 880):
                winsound.Beep(frequency, 110)
        except RuntimeError:
            pass  # kein Tonausgabegerät

    threading.Thread(target=play, name="pyt-ton", daemon=True).start()


def _example_program(i18n) -> dict:
    """Ein Tagesprogramm als Beispiel. Es wird beim allerersten Start angelegt, läuft aber nicht von selbst."""
    t = i18n.t
    return {
        "name": t("breaks.example_name"),
        "interval_minutes": 50,
        "only_while_working": True,
        "activities": [line for line in t("breaks.example_activities").split("\n") if line.strip()],
        "quiet": [{"from": "12:00", "to": "13:00", "label": t("breaks.example_quiet")}],
        "anchors": [
            {"time": "11:00", "label": t("breaks.example_anchor")},
            {"time": "16:00", "label": t("breaks.example_anchor")},
        ],
    }


def _configured_port(data_dir: Path) -> int:
    """Der eingestellte Port, gelesen ohne den Datenordner anzulegen oder zu verändern."""
    default = DEFAULT_CONFIG["port"]
    try:
        port = int(json.loads((data_dir / "config.json").read_text(encoding="utf-8")).get("port", default))
    except (OSError, ValueError, TypeError, AttributeError):
        return default
    return port if 1024 <= port <= 65535 else default


def _open_in_browser(url: str) -> None:
    def run():
        try:
            webbrowser.open(url)
        except Exception:
            log.exception("Browser konnte nicht geöffnet werden")

    threading.Thread(target=run, name="pyt-browser", daemon=True).start()


def _parse_arguments(argv):
    parser = argparse.ArgumentParser(prog="PYT", description=APP_TITLE)
    parser.add_argument("--data", metavar="ORDNER", help="Datenordner (Vorgabe: lokaler Benutzerordner)")
    parser.add_argument("--port", type=int, metavar="NUMMER", help="Port des lokalen Webservers")
    parser.add_argument("--no-window", action="store_true", help="ohne Programmfenster starten (Beenden mit Ctrl+C)")
    parser.add_argument("--no-browser", action="store_true", help="den Browser beim Start nicht öffnen")
    parser.add_argument("--minimized", action="store_true", help="das Programmfenster verkleinert starten")
    parser.add_argument(
        "--plain-window", action="store_true",
        help="das Programmfenster schlicht anzeigen, aus gewöhnlichen Knöpfen (falls das gezeichnete nicht stimmt)",
    )
    parser.add_argument("--quit", action="store_true", help="ein laufendes PYT beenden (stempelt aus) und zurückkehren")
    parser.add_argument(
        "--self-check", nargs="?", const="-", metavar="DATEI",
        help="prüfen, ob das Programm vollständig ist, Bericht ausgeben (und in DATEI schreiben), dann beenden",
    )
    parser.add_argument("--verbose", action="store_true", help="ausführliches Protokoll")
    parser.add_argument("--version", action="version", version=f"PYT {__version__}")
    return parser.parse_args(argv)


def main(argv=None) -> int:
    _ensure_streams()
    args = _parse_arguments(argv)
    console = _has_console()

    if args.self_check:
        # Für das Bauskript: prüft die verpackte PYT.exe. Die echten Daten bleiben unberührt.
        from .selfcheck import run as self_check

        return self_check(args.self_check)

    data_dir = Path(args.data).expanduser() if args.data else default_data_dir()
    # Solange die Einstellungen noch nicht gelesen sind, gilt die Sprache des Computers.
    i18n = I18n(WEB_DIR / "lang", system_language())
    if args.quit:
        # Für den Installer: Ein laufendes PYT wird gebeten aufzuhören. Hier wird nichts angelegt oder geschrieben.
        return 0 if stop_running_instance(args.port or _configured_port(data_dir)) else 1

    try:
        data_dir.mkdir(parents=True, exist_ok=True)
        store = Store(data_dir)
        _setup_logging(data_dir, args.verbose, console)
        config = store.load_config()
    except (OSError, StorageError) as exc:
        _fatal(i18n.t("startup.error_title"), i18n.t("startup.error_data", path=str(data_dir), detail=str(exc)))
        return 2

    log.info("PYT %s startet, Datenordner %s", __version__, data_dir)
    i18n = I18n(WEB_DIR / "lang", resolve_language(config["language"]))
    tracker = Tracker(store, Clock())
    window_holder = {"window": None}

    def on_hotkey(_name: str) -> None:
        tracker.toggle("hotkey")

    hotkeys = HotkeyManager(on_hotkey)
    health = HealthService(store, tracker.clock, tracker.is_running, example=_example_program(i18n))
    ctx = AppContext(tracker, store, i18n, hotkeys, WEB_DIR, data_dir, health)

    # Zuerst den Port belegen. Erst danach steht fest, dass dies die einzige Instanz ist.
    try:
        server = create_server(ctx, args.port or config["port"])
    except AlreadyRunning as exc:
        log.info("PYT läuft bereits auf Port %s; öffne nur den Browser", exc.port)
        webbrowser.open(f"http://{HOST}:{exc.port}/")
        return 0
    except OSError as exc:
        _fatal(i18n.t("startup.error_title"), i18n.t("startup.error_port", detail=str(exc)))
        return 2
    url = f"http://{HOST}:{ctx.port}/"

    try:
        tracker.recover_on_start()
        tracker.heartbeat()
    except StorageError as exc:
        # Eine beschädigte Datei verhindert den Start nicht: Die Weboberfläche zeigt, welche es ist.
        log.error("Daten beim Start nicht lesbar: %s", exc)
    try:
        health.start()  # Das Standardprogramm für Bewegungspausen läuft los.
    except StorageError as exc:
        log.error("Tagesprogramme beim Start nicht lesbar: %s", exc)

    def apply_hotkeys(current: dict) -> None:
        hotkeys.configure({"primary": current["hotkey_primary"], "secondary": current["hotkey_secondary"]})

    shown_language = {"code": i18n.language}

    def apply_settings(current: dict) -> None:
        apply_hotkeys(current)
        # Die Texte hat der Server schon gewechselt. Das Programmfenster muss sich neu beschriften.
        if i18n.language != shown_language["code"]:
            shown_language["code"] = i18n.language
            window = window_holder["window"]
            if window is not None:
                window.post("language")

    ctx.on_settings_changed = apply_settings
    apply_hotkeys(config)

    def on_event(event: str, payload: dict) -> None:
        """Rückmeldung für Druck auf Pedal oder Tastenkürzel: Einblendung und Ton. Dazu die Meldung zum Tagessoll."""
        if event == "target_reached":
            window = window_holder["window"]
            if window is not None:
                detail = i18n.t("target.toast", name=payload.get("name", ""),
                                target=format_hm(payload.get("target_seconds", 0)))
                window.post("toast", (i18n.t("target.notice_title"), detail, True))
            if store.load_config()["reminder_sound"]:
                _chime()
            return
        if payload.get("source") != "hotkey" or event not in ("started", "stopped"):
            return
        current = store.load_config()
        window = window_holder["window"]
        if current["toast"] and window is not None:
            window.post("toast", window.feedback_text(event, payload))
        if current["sound"]:
            _beep(event == "started")

    tracker.add_listener(on_event)

    def on_reminder(event: str, payload: dict) -> None:
        """Eine Bewegungspause oder ein Arbeitsanker ist fällig: Fenster in den Vordergrund, dazu ein Ton."""
        window = window_holder["window"]
        if event == "reminder":
            if window is not None:
                window.post("reminder", payload)
            if store.load_config()["reminder_sound"]:
                _chime()
        elif event == "cleared" and window is not None:
            window.post("reminder_cleared", payload["id"])

    health.add_listener(on_reminder)

    stop = threading.Event()

    def request_quit() -> None:
        """Beendet PYT auf Wunsch aus dem Browser: über das Fenster, wenn es eines gibt."""
        window = window_holder["window"]
        if window is not None:
            window.post("quit")
        else:
            stop.set()

    ctx.on_quit = request_quit

    threading.Thread(
        target=server.serve_forever, kwargs={"poll_interval": 0.25}, name="pyt-server", daemon=True
    ).start()

    def beat() -> None:
        while not stop.wait(HEARTBEAT_SECONDS):
            try:
                tracker.heartbeat()
            except Exception:
                log.exception("Lebenszeichen fehlgeschlagen")

    threading.Thread(target=beat, name="pyt-lebenszeichen", daemon=True).start()

    def remind() -> None:
        while not stop.wait(HEALTH_TICK_SECONDS):
            try:
                health.tick()
            except Exception:
                log.exception("Tagesprogramm: Takt fehlgeschlagen")

    threading.Thread(target=remind, name="pyt-pausen", daemon=True).start()

    log.info("Weboberfläche unter %s", url)
    if config["open_browser_on_start"] and not args.no_browser:
        _open_in_browser(url)

    try:
        _run_interface(args, tracker, i18n, url, store, window_holder, stop, console, ctx)
    finally:
        stop.set()
        hotkeys.stop()
        try:
            tracker.shutdown()
        except Exception:
            log.exception("Ausstempeln beim Beenden fehlgeschlagen")
        server.shutdown()
        server.server_close()
        log.info("PYT beendet")
        logging.shutdown()
    return 0


def _run_interface(args, tracker, i18n, url, store, window_holder, stop, console, ctx) -> None:
    """Zeigt das Programmfenster und wartet, bis es geschlossen wird. Ohne Fenster: wartet auf Ctrl+C."""
    if not args.no_window:
        try:
            from .window import StatusWindow

            window = StatusWindow(
                tracker, i18n, url,
                open_browser=lambda: _open_in_browser(url),
                get_config=store.load_config,
                icon_dir=WEB_DIR / "img",
                health=ctx.health,
                minimized=args.minimized,
                plain=args.plain_window,
            )
        except Exception:
            # Kein tkinter oder keine Anzeige: PYT läuft trotzdem, bedient und beendet wird es im Browser.
            log.exception("Programmfenster nicht verfügbar; PYT läuft ohne Fenster weiter")
            ctx.window_state = "failed"
        else:
            window_holder["window"] = window
            # «plain»: Das gezeichnete Fenster gelang nicht (oder war nicht gewünscht), es erscheint das schlichte.
            ctx.window_state = "plain" if window.is_plain else "shown"
            window.run()
            return

    if console:
        print(f"{APP_TITLE} läuft: {url}\nBeenden mit Ctrl+C.")
    for name in ("SIGTERM", "SIGINT"):
        try:
            signal.signal(getattr(signal, name), lambda *_: stop.set())
        except (ValueError, OSError, AttributeError):
            pass
    try:
        while not stop.wait(0.5):
            pass
    except KeyboardInterrupt:
        pass
