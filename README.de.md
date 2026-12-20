<img src="docs/logo.svg" alt="PYT – Punch Your Time" width="340">

# PYT – Punch Your Time

[English](README.md) · **Deutsch**

PYT ist eine Stempeluhr für den eigenen Computer. Du stempelst mit einem Klick, einem Tastenkürzel oder einem USB-Pedal ein und aus, wahlweise auf Projekte, und schreibst bei Bedarf dazu, was du gemacht hast. Dazu erinnert dich PYT an Bewegungspausen und an feste Aufgaben im Tag.

Version 1.0.0 Beta 3 (`1.0.0b3`) spricht Deutsch und Englisch. Was sich von Version zu Version ändert, steht in [CHANGELOG.md](CHANGELOG.md).

Webseite: [punchyourtime.com](https://punchyourtime.com/)

![Die Stempeluhr im Browser](docs/stempeluhr.png)

## Was PYT kann

- **Stempeln mit einem Klick.** Eine grosse Taste stempelt ein und aus. Jedes Projekt hat eine eigene Taste; ein Klick darauf stempelt um.
- **Tastenkürzel oder Pedal** (Windows). `Ctrl+Alt+Shift+P` stempelt um, auch wenn ein anderes Programm im Vordergrund ist; das Kürzel ist frei wählbar. Ein USB-Fusspedal tut dasselbe, wenn du eines anschliessen magst.
- **Kommentare.** Zu jedem Zeitabschnitt kannst du notieren, was du gemacht hast, sofort oder später. Du musst nicht.
- **Suche.** Unter «Einträge» durchsuchst du alle Kommentare und Projektnamen und springst vom Treffer zum Tag.
- **Korrigieren.** Abschnitte lassen sich nachtragen, ändern und löschen. Zeiten, die du von Hand einträgst oder änderst, sind rot gestempelt; Zeiten, die die Uhr gestempelt hat, schwarz.
- **Arbeitgeber und Tagessoll.** Jedes Projekt gehört auf Wunsch zu einem Arbeitgeber. Pro Arbeitgeber legst du fest, wie viele Stunden und Minuten du am Tag für ihn arbeiten musst. Ist das Soll erreicht, meldet sich PYT.
- **Pausen mit einem Klick.** Sechs Symbole (Kaffee, Essen, Zigarette, Toilette, Telefon, Sonstiges) stempeln aus und merken sich, wofür. Beim Einstempeln hält PYT fest, wie lange die Pause war.
- **Auswertung.** Summen pro Tag, Projekt und Arbeitgeber, dazu Pausen und Bewegungspausen, für einen frei wählbaren Zeitraum. Jeder Abschnitt lässt sich ein- und ausblenden. Dazu ein CSV-Export für Excel.
- **Bewegungspausen und Arbeitsanker.** Ein Tagesprogramm erinnert dich in Abständen an eine Bewegungspause und zu festen Uhrzeiten an eine Aufgabe wie «Mails checken».
- **Vergessenes Ausstempeln abfangen.** PYT merkt, wenn der Computer im Ruhezustand war oder das Programm unsauber beendet wurde, und fragt nach.
- **Deutsch und Englisch.** PYT nimmt die Sprache des Computers. Unter *Einstellungen → Verhalten → Sprache* wählst du sie selbst; Seite, Programmfenster und Meldungen wechseln sofort.

## Deine Daten bleiben bei dir

- Alle Daten liegen als lesbare JSON-Dateien auf deinem Computer.
- PYT sendet nichts, lädt nichts nach und sucht nicht nach Updates.
- In der Fusszeile und unter «Über PYT» stehen drei Verweise auf die Webseite von PYT (Webseite, Impressum, Datenschutz). Erst ein Klick öffnet sie im Browser; PYT selbst ruft sie nie ab.
- Die Weboberfläche kommt von einem kleinen Server, der nur auf diesem Computer erreichbar ist (Adresse `127.0.0.1`). Andere Geräte im Netz sehen ihn nicht.
- Schriften, Bilder und Logo liegen im Programmordner. Die Seite lädt nichts aus dem Internet.
- Automatische Tests wachen über diese Zusagen (`tests/test_web.py`, `tests/test_links.py`).

## Installieren

Es gibt zwei Wege. Beide benutzen denselben Datenordner; du kannst jederzeit wechseln.

### Mit der Setup-Datei (Windows, ohne Python)

Die Dateien liegen auf der Seite [Releases](https://github.com/AdiRegez/PYT/releases).

`PYT-Setup-1.0.0b3.exe` richtet PYT für dein Benutzerkonto ein. Administratorrechte braucht es nicht. Der Installer legt einen Eintrag im Startmenü an, auf Wunsch eine Verknüpfung auf dem Desktop und einen Autostart bei der Anmeldung. Er spricht Deutsch und Englisch und richtet sich nach der Anzeigesprache von Windows. Unter *Einstellungen → Apps* lässt sich PYT wieder entfernen; deine Zeiten bleiben dabei erhalten.

Daneben gibt es `PYT-1.0.0b3-windows-portable.zip`: entpacken und `PYT.exe` starten, zum Beispiel von einem USB-Stick. Diese tragbare Fassung speichert die Zeiten im Ordner `data` neben `PYT.exe`.

Beide Dateien kannst du aus dem Quelltext auch selbst bauen, siehe [Windows-Fassung bauen](#windows-fassung-bauen).

Die Setup-Datei ist nicht signiert. Windows zeigt deshalb beim ersten Start «Der Computer wurde durch Windows geschützt». Mit *Weitere Informationen* → *Trotzdem ausführen* geht es weiter. Aus demselben Grund kann sich ein Virenschutz-Programm melden.

### Aus dem Quelltext (mit Python)

Voraussetzungen:

- Windows 10 oder 11. Unter Linux läuft PYT ebenfalls, dort ohne Tastenkürzel und Pedal. macOS ist ungeprüft.
- Python 3.11 oder neuer, von [python.org](https://www.python.org/downloads/) oder aus dem Microsoft Store. Zusätzliche Pakete braucht es nicht.
- Ein aktueller Browser (Edge, Chrome oder Firefox).

So startest du:

1. Den Ordner `PYT` an einen beliebigen Ort entpacken.
2. `PYT-starten.bat` doppelklicken. Ein Doppelklick auf `PYT.pyw` geht ebenfalls.

Unter Linux startest du mit `python3 PYT.pyw`. Startet PYT nicht, zeigt `PYT-Diagnose.bat` in einem Konsolenfenster, woran es liegt.

## Das Programmfenster

![Das Programmfenster: ausgestempelt und während die Zeit läuft](docs/programmfenster.png)

Nach dem Start erscheint ein kleines Programmfenster, und der Browser öffnet die Stempeluhr. Solange das Programmfenster offen ist, funktionieren die Seite im Browser, das Tastenkürzel, das Pedal und die Erinnerungen. Den Browser darfst du schliessen; die Zeit läuft weiter.

Im Programmfenster stempelst du mit der grossen Taste, auch mit der Leertaste oder der Eingabetaste. Läuft die Zeit, ist das Feld orange und die Taste eingerastet. Du beendest PYT mit «Beenden». Läuft dabei noch die Zeit, wird ausgestempelt.

Das Fenster folgt der Windows-Einstellung für helle oder dunkle Apps.

Wie das Favicon im Browser zeigt auch das Symbol von PYT, ob die Zeit läuft: Beim Einstempeln legt Windows ein grünes Lämpchen unten rechts auf die Schaltfläche in der Taskleiste, und das Fenster selbst bekommt den grünen Handschuh (Titelleiste, Alt+Tab). Das Lämpchen ist der Weg, den Windows für einen Zustand vorsieht; ein geändertes Fenstersymbol übernimmt die Taskleiste unter Windows 11 und bei angehefteten Programmen oft nicht.

Favicon und Titel im Browser-Tab wechseln sofort, auch wenn der Tab gerade im Hintergrund liegt: PYT meldet jede Änderung über eine offene Verbindung (`/api/events`), und solche Meldungen bremst der Browser in Hintergrund-Tabs nicht. Sind mehrere PYT-Tabs offen, hält nur einer die Verbindung und gibt die Meldungen an die anderen weiter. Legt Edge oder Chrome einen lange unbenutzten Tab schlafen, wechselt das Symbol erst beim Öffnen; dagegen hilft eine Ausnahme für `127.0.0.1` (Chrome: *Einstellungen → Leistung → Diese Websites immer aktiv lassen*; Edge: *Einstellungen → System und Leistung*, bei den schlafenden Registerkarten die Liste der Websites, die nie schlafen sollen).

Zusätze beim Start (hinter `PYT.exe` oder `PYT.pyw`):

| Zusatz | Wirkung |
|---|---|
| `--no-browser` | den Browser beim Start nicht öffnen |
| `--minimized` | das Programmfenster verkleinert starten |
| `--plain-window` | das Programmfenster schlicht anzeigen, aus gewöhnlichen Knöpfen |
| `--data ORDNER` | einen anderen Datenordner benutzen |
| `--port NUMMER` | einen anderen Port für die Seite benutzen |
| `--quit` | ein laufendes PYT beenden; es stempelt dabei aus |
| `--no-window` | ohne Programmfenster starten (Beenden im Browser oder mit Ctrl+C) |

Das schlichte Fenster erscheint auch von selbst, falls sich das gezeichnete auf einem Computer nicht aufbauen lässt. Der Grund steht dann in `pyt.log`.

Soll PYT bei jeder Anmeldung starten, kreuz das im Installer an. Ohne Installer legst du eine Verknüpfung zu `PYT-starten.bat` in den Autostart-Ordner; du öffnest ihn mit `Win+R` und der Eingabe `shell:startup`.

## Tastenkürzel und Pedal

Stempeln kannst du auf drei Arten: mit einem Klick im Browser oder im Programmfenster, mit einem Tastenkürzel oder mit einem Fusspedal. Die letzten beiden wirken in jedem Programm (nur unter Windows).

**Tastenkürzel.** `Ctrl+Alt+Shift+P` stempelt ein und aus, gleich welches Programm gerade im Vordergrund ist. Unter *Einstellungen → Tastenkürzel und Pedal* trägst du eine andere Kombination ein; dort steht auch, ob Windows das Kürzel angenommen hat.

**Pedal (freiwillig).** Ein USB-Fusspedal meldet sich am Computer als Tastatur und sendet eine einzige Taste.

1. Leg mit der Software des Pedal-Herstellers fest, dass das Pedal die Taste **F13** sendet. Diese Taste gibt es auf normalen Tastaturen nicht.
2. In PYT steht unter *Einstellungen → Tastenkürzel und Pedal* bei «Taste des Pedals» bereits F13. Dort siehst du auch, ob die Taste angemeldet werden konnte.

Lässt sich F13 am Pedal nicht einstellen, lass es das Tastenkürzel `Ctrl+Alt+Shift+P` senden. Das kennt PYT schon; du musst nichts weiter eintragen.

Nach Tastenkürzel oder Pedal blendet PYT unten rechts kurz ein, was geschehen ist. Die Karte ist orange, wenn die Zeit jetzt läuft, und hell nach dem Ausstempeln. Dieselbe Einblendung meldet ein erreichtes Tagessoll.

![Die Einblendung nach dem Ein- und nach dem Ausstempeln](docs/einblendung.png)

Windows meldet PYT nur die angemeldeten Tasten. Was du sonst tippst, erfährt PYT nicht.

## Arbeitgeber und Tagessoll

Unter «Projekte» legst du Arbeitgeber an und gibst jedem ein Tagessoll in Stunden und Minuten (0 und 0 heisst: kein Soll). In der Liste der Projekte wählst du für jedes Projekt seinen Arbeitgeber; ein Arbeitgeber kann mehrere Projekte haben. Auch «Allgemein», die Zeit ohne Projekt, steht dort und lässt sich einem Arbeitgeber zuschreiben.

![Die Meldung «Tagessoll erreicht»](docs/tagessoll.png)

Die Stempeluhr zeigt für jeden Arbeitgeber mit Soll einen Balken: gearbeitet von Soll. Ist das Soll von heute erreicht, erscheint einmal am Tag die Meldung «Tagessoll erreicht!» mit der tanzenden Uhrfigur, dazu eine Einblendung und ein Ton. Die Meldung kommt beim Ausstempeln oder innert einer halben Minute, während die Uhr läuft.

## Pausen festhalten

Auf der Stempeluhr und unter «Pausen» stehen sechs Symbole: Kaffeepause, Essenspause, Zigarettenpause, Toilettenpause, Telefonpause und sonstige Pause. Ein Klick stempelt aus und merkt sich die Art. Stempelst du wieder ein, hält PYT die Pause mit Beginn, Ende und Art fest. Gewöhnliches Ausstempeln, etwa mit dem Pedal, beginnt eine «sonstige Pause»; solange sie läuft, änderst du die Art mit einem Klick auf ein anderes Symbol.

Drei Regeln halten die Liste sauber: Pausen unter einer Minute zählen nicht. Stempelst du erst an einem anderen Tag wieder ein, war es Feierabend und keine Pause. Und der Wechsel von einem Projekt aufs andere ist keine Pause.

## Bewegungspausen und Arbeitsanker

![Die Ansicht «Pausen»](docs/pausen.png)

Unter «Pausen» richtest du Tagesprogramme ein. Jede Aktivität hat dort ein eigenes Feld; die Reihenfolge änderst du durch Ziehen am Griff oder mit den Pfeilen. Ein Tagesprogramm legt fest:

- **Frequenz.** Nach wie vielen Minuten PYT an eine Bewegungspause erinnert.
- **Aktivitäten.** Was du dann tun sollst, zum Beispiel «Aufstehen und 10× Hampelmann». PYT schlägt die Aktivitäten der Reihe nach vor.
- **Benachrichtigungspausen.** Zeiten, in denen nichts erscheint, zum Beispiel über Mittag.
- **Fixe Arbeitsanker.** Uhrzeiten, zu denen PYT an eine feste Aufgabe erinnert, zum Beispiel «Mails checken». Wer Mails nur zu festen Zeiten liest, muss nicht ständig nachsehen.

Du kannst mehrere Tagesprogramme anlegen. Eines kannst du als Standard festlegen; es läuft bei jedem Start von PYT von selbst los. Für einen einzelnen Tag wählst du ein anderes oder keines. Beim ersten Start legt PYT das Beispiel «Bürotag» an. Es läuft erst, wenn du es wählst.

**So wird gezählt.** In der Vorgabe erinnert ein Programm nur, während du eingestempelt bist, und es zählt die gestempelte Arbeitszeit. Wer mindestens drei Minuten ausgestempelt ist, hat Pause gemacht; die Zählung beginnt dann von vorn. Dasselbe gilt nach einer Benachrichtigungspause und nach dem Ruhezustand des Computers. Auch die Arbeitsanker erscheinen in der Vorgabe nur, während die Zeit läuft. Wahlweise richtet sich ein Programm nach der Uhr, unabhängig vom Stempeln.

**So meldet sich PYT.** Eine Erinnerung erscheint als Karte über allen anderen Programmen, dazu im Browser und mit einem Ton. Die Karte hat einen roten Kopf, aus dem die Uhrfigur mit Zylinder auf dich zeigt, einen dunklen Rand und sitzt auf einem dunklen Sockel; so hebt sie sich von hellen wie von dunklen Fenstern ab. Sie nimmt dem Programm, in dem du gerade tippst, den Fokus nicht weg. Du antwortest mit «Gemacht», «In 5 Min. erinnern» oder «Auslassen». Für eine Sitzung schaltest du unter «Pausen» für eine Weile auf Ruhe; fällige Erinnerungen kommen danach.

![Die Erinnerung an eine Bewegungspause](docs/erinnerung.png)

Eine Bewegungspause unterbricht die Zeiterfassung nicht. Kurze Pausen gehören zur Arbeitszeit.

## Suche

![Die Suche in den Einträgen](docs/suche.png)

Das Suchfeld unter «Einträge» durchsucht die Kommentare und Projektnamen aller Abschnitte. Gross- und Kleinschreibung, Umlaute und Akzente spielen keine Rolle; bei mehreren Wörtern müssen alle im selben Abschnitt vorkommen. Ein Klick auf einen Treffer zeigt den Tag mit dem hervorgehobenen Abschnitt.

## Auswertung

![Die Auswertung](docs/auswertung.png)

Die Auswertung zeigt für eine Woche, einen Monat oder einen eigenen Zeitraum die Summe und darunter fünf Abschnitte: Projekte, Arbeitgeber (mit Tagessoll und der Zahl der Tage, an denen es erreicht war), Tage, Pausen nach Art und Bewegungspausen. Mit den Knöpfen hinter «Zeigen» blendest du jeden Abschnitt ein oder aus; PYT merkt sich die Auswahl. Die Auswahl «Arbeitgeber» schränkt Summe, Projekte und Tage auf einen Arbeitgeber ein. Unter «Alle Pausen zeigen und ändern» korrigierst du die Art einer Pause oder löschst sie. «Als CSV-Datei speichern» schreibt alle Abschnitte des Zeitraums in eine Datei, die Excel öffnet; die letzte Spalte nennt den Arbeitgeber. Als Trennzeichen nimmt PYT unter Windows das Listentrennzeichen aus den Regionseinstellungen (in der Schweiz und in Deutschland der Strichpunkt, in den USA das Komma): Excel richtet sich nach demselben Zeichen.

Das Datum richtet sich nach der Sprache: Deutsch schreibt es wie in der Schweiz (27.11.2026). Englisch nimmt die Schreibweise des Englischen, das im Browser eingestellt ist, sonst die britische. Uhrzeiten stehen immer im 24-Stunden-Format.

## Wo die Daten liegen

Unter Windows im Ordner `PYT-Daten` in deinem Benutzerordner, also `C:\Users\<Name>\PYT-Daten`. In PYT führt *Einstellungen → Daten → Ordner öffnen* dorthin.

Der Ort ist bewusst gewählt. Er liegt ausserhalb der Ordner, die OneDrive üblicherweise in die Cloud kopiert (Dokumente, Desktop, Bilder). Und er bleibt erhalten, wenn PYT oder Python neu installiert, aktualisiert oder entfernt wird.

| Datei | Inhalt |
|---|---|
| `entries/JJJJ-MM.json` | abgeschlossene Zeitabschnitte, eine Datei pro Monat |
| `projects.json` | Projekte |
| `employers.json` | Arbeitgeber mit Tagessoll, dazu der Arbeitgeber von «Allgemein» |
| `pauses/JJJJ-MM.json` | Pausen mit Beginn, Ende und Art, eine Datei pro Monat |
| `health.json` | Tagesprogramme für Bewegungspausen und Arbeitsanker |
| `breaks/JJJJ-MM.json` | beantwortete Erinnerungen (gemacht oder ausgelassen) |
| `state.json` | laufender Abschnitt, laufende Pause und offene Hinweise |
| `config.json` | Einstellungen |
| `backups/` | tägliche Sicherung als ZIP, die letzten 30 bleiben erhalten |
| `pyt.log` | Protokoll für die Fehlersuche |

Liegt neben `PYT.pyw` oder `PYT.exe` ein Ordner `data`, benutzt PYT diesen (praktisch für einen USB-Stick). Die Datei `.gitignore` schliesst ihn aus, damit keine Zeitdaten in ein Repository geraten.

Eine Sicherung spielst du zurück, indem du PYT beendest und den Inhalt des ZIP in den Datenordner entpackst.

## Windows-Fassung bauen

Aus diesem Ordner entstehen die Setup-Datei und die tragbare Fassung. Das geht nur unter Windows.

Du brauchst:

- Python 3.11 oder neuer, von [python.org](https://www.python.org/downloads/) oder aus dem Microsoft Store.
- beim ersten Mal eine Internetverbindung. Sie lädt das Werkzeug PyInstaller, das Python und PYT zu einer `PYT.exe` verpackt. Das betrifft nur den Bau; PYT selbst greift nie aufs Internet zu.
- für die Setup-Datei das freie Programm NSIS. Fehlt es, bietet das Skript an, es zu installieren.

Dann `Setup-bauen.bat` doppelklicken. Das Skript

1. lässt die automatischen Tests laufen,
2. verpackt PYT mit PyInstaller,
3. probiert das verpackte Programm aus: Selbstprüfung, ein echter Start in einem Wegwerf-Ordner, sauberes Beenden,
4. legt die Lizenztexte dazu,
5. baut mit NSIS die Setup-Datei,
6. legt die tragbare Fassung als ZIP ab.

Das Ergebnis liegt im Ordner `dist`. Die Werkzeuge landen im Ordner `build`; beide Ordner darfst du jederzeit löschen. `Setup-bauen.bat --skip-tests` überspringt Schritt 1, `--skip-check` Schritt 3.

Für die Einrichtung auf mehreren Computern läuft die Setup-Datei auch still: `PYT-Setup-1.0.0b3.exe /S`, dazu nach Wunsch `/AUTOSTART=1` und `/DESKTOP=0`. `/LANGUAGE=de` oder `/LANGUAGE=en` legt die Sprache des Installers fest.

## Auf GitHub bauen

Bei jedem Hochladen auf «main» baut der Auftrag `.github/workflows/windows.yml` PYT auf einem Windows-Rechner von GitHub: Er führt die Tests mit Python 3.11, 3.12 und 3.13 aus, baut `PYT.exe`, Setup-Datei und tragbare Fassung (mit `--strict`: ohne vollständige Lizenztexte oder ohne NSIS bricht er ab), richtet die Setup-Datei still ein, prüft sie mit `packaging/windows/installer-test.ps1` und entfernt sie wieder. Die fertigen Dateien liegen danach beim Lauf unter «Artifacts».

Eine Version unter «Releases» entsteht, wenn du den Bau unter *Actions → Windows → Run workflow* mit dem Häkchen «Als Version veröffentlichen» startest; der Tag heisst dann `v` plus die Version aus `pyt/__init__.py`, also `v1.0.0b3`. Mit Git geht es auch über einen hochgeladenen Tag; er muss zur Version passen. Versionen mit `a`, `b` oder `rc` am Ende erscheinen dort als Vorabversion. Den Text des Eintrags liefert `packaging/windows/release-notes.md`.

Python schreibt die Beta als `1.0.0b3`. Windows verlangt für exe-Datei und Installer reine Zahlen; dort steht `1.0.0`, der Name der Setup-Datei behält die volle Version.

## Aufbau

PYT besteht aus Python (Programm), HTML, CSS und JavaScript (Weboberfläche) und JSON (Daten und Texte).

```
PYT.pyw                Start
PYT-starten.bat        Start unter Windows ohne Konsolenfenster
PYT-Diagnose.bat       Start mit Konsolenfenster, für die Fehlersuche
Tests-ausfuehren.bat   führt die automatischen Tests aus
Setup-bauen.bat        baut die Setup-Datei und die tragbare Fassung für Windows
LICENSE                die Lizenz des Programmcodes (MIT)
NOTICE.md              welche Lizenz für welchen Teil gilt; Name und Logo
CHANGELOG.md           was sich von Version zu Version ändert
CONTRIBUTING.md        Fehler melden, mitmachen, eine Sprache beisteuern
SECURITY.md            Sicherheitslücken vertraulich melden
pyt/                   das Programm
  core.py              Zeiterfassung: Abschnitte, Projekte, Arbeitgeber, Pausen, Auswertung, Suche
  health.py            Bewegungspausen und Arbeitsanker: Tagesprogramme und ihr Ablauf
  storage.py           Lesen und Schreiben der JSON-Dateien, Sicherungen
  server.py            lokaler Webserver und Schnittstelle zur Weboberfläche, meldet Änderungen sofort
  window.py            das Programmfenster, die Einblendung und die Erinnerung
  taskbar.py           Lämpchen in der Windows-Taskleiste, solange die Zeit läuft
  look.py              Farben und Formen dieser Fenster, passend zur Weboberfläche
  paint.py             zeichnet runde Flächen, Tasten und Sockel als Bilder
  hotkey.py            Tastenkürzel für Tastatur und Pedal (Windows)
  links.py             die Adresse der Webseite von PYT; das Programm zeigt sie nur als Verweise
  i18n.py              Texte und Sprachwahl (Sprache des Computers oder Einstellung)
  csvexport.py         CSV-Datei für Excel
  selfcheck.py         Selbstprüfung des verpackten Programms
  app.py               fügt alles zusammen
web/                   die Weboberfläche
  index.html
  css/pyt.css
  js/                  Ansichten und Bausteine
  lang/de.json         alle Texte auf Deutsch
  lang/en.json         dieselben Texte auf Englisch; eine weitere Sprache ist eine weitere Datei
  fonts/               Schriften (PYT Display, eine Fassung der Lilita One, und Figtree) mit Lizenztexten
  img/                 Logo, Uhrfigur und Pausensymbole
packaging/windows/     Bauskript und Installer für Windows
.github/               Bauauftrag für GitHub (Windows), Vorlagen für Meldungen, Sponsor-Knopf
docs/                  Logo und Bildschirmfotos für diese Anleitung (englische unter docs/en)
tests/                 automatische Tests
```

## Logo und Gestaltung

Das Logo ist eine Uhrfigur: ein Wecker mit Gesicht, Armen und Beinen, den ein roter Boxhandschuh trifft – *Punch Your Time*. Die Figur ist für PYT gezeichnet. Sie steht in der Kopfzeile, unter «Über PYT», in der Taskleiste und im Installer. Im Browser-Tab und in kleinen Symbolen steht eine vereinfachte Fassung, die auch bei 16 Pixeln erkennbar bleibt. Ist ein Tagessoll erreicht, tanzt die Figur; in der Erinnerung an eine Bewegungspause zeigt sie mit Zylinder auf dich, frei nach dem Werbeplakat «I Want You» von 1917.

| Datei | Verwendung |
|---|---|
| `web/img/logo-mark.svg` | das Logo |
| `web/img/favicon.svg` | die vereinfachte Fassung für den Browser-Tab |
| `web/img/favicon-running.svg` | dieselbe mit grünem Handschuh: Die Zeit läuft |
| `web/img/pyt-running.ico`, `web/img/icon-running-64.png` | das Fenstersymbol mit grünem Handschuh, solange die Zeit läuft |
| `web/img/taskbar-running.ico` | das grüne Lämpchen für die Taskleiste |
| `web/img/pyt.ico` | das Symbol für Windows (kleine Grössen vereinfacht, grosse mit allen Einzelheiten) |
| `web/img/mascot-dance.svg` | die tanzende Figur der Meldung «Tagessoll erreicht» |
| `web/img/mascot-point.svg` | die zeigende Figur der Erinnerungen |
| `web/img/pause-*.svg` | die sechs Pausensymbole |
| `docs/logo.svg`, `docs/logo.png` | das Logo mit Schriftzug |

Name und Logo stehen unter keiner Lizenz, siehe [Lizenz](#lizenz).

Die Gestaltung lehnt sich an Comics und Plakate von früher an: cremefarbenes Papier mit Rasterpunkten, dunkelblaue Konturen, harte Schlagschatten und die Farben Orange, Rot, Türkis und Senfgelb. Orange heisst «die Uhr läuft»: Wer einstempelt, färbt das Feld mit dem Zählwerk orange und lässt Strahlen aufgehen, in der Weboberfläche wie im Programmfenster. Wichtige Knöpfe sind Tasten mit dunklem Rand und einem Sockel; beim Drücken senken sie sich, und die Stempeltaste bleibt eingerastet, solange die Zeit läuft. Zahlen und Überschriften stehen in «PYT Display», einer Fassung der Schrift Lilita One, der übrige Text in Figtree. Im Programmfenster steht der kleine Text in der Schrift von Windows. Seite und Fenster folgen der hellen oder dunklen Darstellung des Betriebssystems.

![Die Stempeluhr in dunkler Darstellung](docs/stempeluhr-dunkel.png)

## Tests

`Tests-ausfuehren.bat` doppelklicken, oder im Ordner `PYT`:

```
py -m unittest discover -s tests -t .
```

Am Ende muss `OK` stehen. Einige Tests öffnen für einen Augenblick echte Fenster. Ohne Bildschirm werden sie übersprungen.

## Stand und nächste Schritte

PYT ist eine Beta. Entwickelt wird unter Linux mit Python 3.11 bis 3.13 und Chrome. Bei jeder Änderung prüft GitHub den Stand auf einem Windows-Rechner: Tests mit Python 3.11, 3.12 und 3.13, Bau von `PYT.exe` und Setup-Datei, stille Einrichtung, Prüfung und Entfernen. Was sich nur von Hand prüfen lässt (Tastenkürzel, Pedal, Ton, das Aussehen von Fenster und Taskleiste, der Installer mit der Maus), prüft Adrian Regez unter Windows von Hand; die Beta 1 hat diese Prüfung bestanden. Unter Linux läuft PYT ohne Tastenkürzel und Pedal, macOS ist ungeprüft.

Die englische Fassung ist neu. Wer über einen schiefen Satz stolpert, meldet ihn bitte als [Issue](https://github.com/AdiRegez/PYT/issues).

Geplant:

- Fokusblöcke, in denen Erinnerungen zurückgehalten werden
- Erkennen von Leerlauf und Bildschirmsperre
- das Pedal als Gerät erkennen, nicht nur an seiner Taste
- weitere Sprachen

## Mitmachen und unterstützen

PYT ist ein Freizeitprojekt. Fehler und Wünsche nimmt die Seite [Issues](https://github.com/AdiRegez/PYT/issues) entgegen; Antworten kommen, wenn Zeit ist, und ohne Gewähr. Wie du einen Fehler so meldest, dass er sich finden lässt, und wie eine weitere Sprache entsteht, steht in [CONTRIBUTING.md](CONTRIBUTING.md). Sicherheitslücken meldest du bitte vertraulich, siehe [SECURITY.md](SECURITY.md).

Wenn dir PYT Arbeit abnimmt, kannst du die Entwicklung über [GitHub Sponsors](https://github.com/sponsors/AdiRegez) unterstützen. Kurse zu PYT gibt es auf Anfrage, siehe [punchyourtime.com/kurse.html](https://punchyourtime.com/kurse.html).

## Lizenz

© 2026 Adrian Regez. PYT ist freie Software: Du darfst es nutzen, weitergeben und verändern. Welche Lizenz für welchen Teil gilt, steht in [`NOTICE.md`](NOTICE.md). Kurz:

- **Programmcode:** MIT-Lizenz, der Lizenztext steht in der Datei `LICENSE`.
- **Dokumentation und Bilder** (diese Anleitung, die Bildschirmfotos, die Pausensymbole): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.de). Nenn sie so: *Adrian Regez, PYT – Punch Your Time, CC BY 4.0*.
- **Name und Logo:** «PYT», «Punch Your Time» und die Uhrfigur stehen unter keiner der beiden Lizenzen. Du darfst sie verwenden, um auf PYT hinzuweisen. Eine veränderte Fassung braucht einen eigenen Namen und ein eigenes Logo.

Logo, Uhrfigur, Pausensymbole und die übrigen Symbole, Bildschirmfotos und Texte sind eigens für PYT erstellt. Keines der Bilder und Symbole stammt aus einer Bildagentur oder einer fremden Symbolsammlung.

**Schriften.** Beide stehen unter der SIL Open Font License 1.1; die Lizenztexte liegen im Ordner `web/fonts`.

| Datei | Schrift | Urheber |
|---|---|---|
| `web/fonts/figtree-latin-variable.woff2` | Figtree, auf lateinische Zeichen gekürzt | © 2022 The Figtree Project Authors (`Figtree-OFL.txt`) |
| `web/fonts/pyt-display.woff2`, `web/fonts/pyt-display.ttf`, `web/fonts/pyt-counter.ttf` | «PYT Display» und «PYT Counter»: auf lateinische Zeichen gekürzte, für PYT umgewandelte Fassungen der Lilita One; bei «PYT Counter» sind alle Ziffern gleich breit | © 2011 Juan Montoreano (`Lilita-OFL.txt`) |

Der Name «Lilita One» ist nach der Lizenz geschützt («Reserved Font Name») und darf für veränderte Fassungen nicht verwendet werden. Darum heissen die Dateien in PYT anders. Urheber und Lizenz stehen auch in den Schriftdateien selbst.

**Windows-Fassung.** Sie enthält zusätzlich Python mit seinen Bibliotheken (unter anderem OpenSSL, libffi, zlib, bzip2, expat, SQLite), Tcl/Tk, die Laufzeit von Microsoft Visual C++ und den Startcode von PyInstaller; der Installer ist mit NSIS gebaut. Eine Übersicht steht in `LIZENZEN-DRITTER.txt` im Programmordner, die vollständigen Lizenztexte im Ordner `lizenzen` daneben. Das Bauskript legt sie von selbst dazu. Bringt Python den Lizenztext von Tcl nicht mit, nimmt es `packaging/windows/tcl-license.terms`, eine unveränderte Abschrift aus dem Tcl-Projekt (Fassung 8.6.15).
