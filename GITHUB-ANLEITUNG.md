# PYT 1.0.0 Beta 2 auf GitHub bringen (nur im Browser)

Diese Anleitung bringt die Beta 2 in dein bestehendes privates Projekt `AdiRegez/PYT`, schaltet den Sponsor-Knopf ein und zeigt am Schluss, was beim späteren Wechsel auf «öffentlich» zu tun ist. Alles geschieht auf github.com im Browser.

Zeitbedarf: etwa 10 Minuten Arbeit und 20 Minuten Warten auf den Bau.

## Was diesmal anders ist

- **Alles hochladen, nicht nur einzelne Ordner.** Fast jede Datei hat sich geändert, und es sind neue dazugekommen. Dateien, die gleich geblieben sind, erkennt GitHub von selbst.
- **Der Ordner `.github` muss diesmal mit.** Darin liegen der Sponsor-Knopf, die Vorlagen für Meldungen und der angepasste Bauauftrag. Ohne den neuen Bauauftrag fehlt nach dem Bau die tragbare Fassung, weil sie jetzt `…-windows-portable.zip` heisst.
- **`README.md` ist jetzt englisch.** Die deutsche Anleitung heisst `README.de.md`; oben in beiden Dateien steht ein Link zur anderen Sprache.

## 1. Dateien vorbereiten

1. `PYT-1.0.0b2.zip` freigeben (Rechtsklick → *Eigenschaften* → «Zulassen» ankreuzen), dann **Rechtsklick → *Alle extrahieren…* → *Extrahieren***. Ein Doppelklick auf das ZIP genügt nicht: Aus dieser Ansicht lassen sich keine Ordner in den Browser ziehen.
2. Den entpackten Ordner `PYT` im Explorer öffnen. Du siehst die Ordner `.github`, `docs`, `packaging`, `pyt`, `tests`, `web` und 15 einzelne Dateien.

GitHub nimmt höchstens 100 Dateien pro Durchgang; das Projekt hat 139. Darum zwei Durchgänge.

## 2. Durchgang 1: `web`, `pyt` und `docs`

1. Im Projekt auf GitHub: **Add file** → **Upload files**.
2. Im Explorer die drei Ordner **`web`, `pyt` und `docs`** markieren (Strg gedrückt halten und anklicken) und auf die Fläche «Drag files here» ziehen.
3. Warten, bis die Liste fertig ist (94 Dateien). Die Einträge müssen mit dem Ordner beginnen, zum Beispiel `web/lang/en.json`, `pyt/i18n.py`, `docs/en/report.png`.
4. Bei *Commit changes* ins erste Feld genau das schreiben, mit den eckigen Klammern:

   `PYT 1.0.0 Beta 2: Programm [skip ci]`

   Der Zusatz `[skip ci]` sagt GitHub, dass es nach diesem halben Stand noch nicht bauen soll.
5. **Commit changes** klicken.

## 3. Durchgang 2: alles Übrige

1. Wieder **Add file** → **Upload files**.
2. Im Explorer die Ordner **`tests`, `packaging` und `.github`** und **alle einzelnen Dateien** der obersten Ebene markieren. Am einfachsten: mit Strg+A alles markieren und dann mit Strg-Klick `web`, `pyt` und `docs` wieder abwählen.
3. Ins Browserfenster ziehen und warten (45 Dateien). In der Liste müssen `.github/FUNDING.yml` und `.github/workflows/windows.yml` vorkommen.
4. Bei *Commit changes*: `PYT 1.0.0 Beta 2: Tests, Anleitungen, Bauauftrag` (diesmal **ohne** `[skip ci]`) → **Commit changes**.

**Kontrolle:** Auf der Startseite des Projekts erscheint das README jetzt englisch, mit der Zeile «English · Deutsch» unter dem Titel. In der Dateiliste stehen neu `CHANGELOG.md`, `CONTRIBUTING.md`, `README.de.md` und `SECURITY.md`.

## 4. Den Bau abwarten

1. Reiter **Actions**. Zuoberst läuft «PYT 1.0.0 Beta 2: Tests, Anleitungen, Bauauftrag» mit einem gelben Kreis. Sollte darunter auch ein Lauf zu Durchgang 1 stehen (rot oder grau), kannst du ihn übergehen; es zählt nur der oberste.
2. Draufklicken und warten, bis alle vier Kästchen einen **grünen Haken** haben: dreimal «Tests mit Python …» und «PYT.exe und Setup-Datei bauen».
3. Unten auf der Seite unter **Artifacts** auf `PYT-windows` klicken. Im heruntergeladenen ZIP liegen `PYT-Setup-1.0.0b2.exe` und `PYT-1.0.0b2-windows-portable.zip`.
4. Die Setup-Datei mit einem Doppelklick starten (nicht als Administrator). Sie richtet die Beta 2 über die Beta 1 ein; deine Zeiten bleiben.
5. In `TESTANLEITUNG.md` die Schritte mit dem Vermerk **neu** durchgehen: N3, N11, M1 und Abschnitt O (Sprache). Das dauert etwa 20 Minuten.

### Wenn ein Kästchen rot wird

1. Auf das rote Kästchen klicken, dann auf den Schritt mit dem roten ✗.
2. Den Text ab der ersten Zeile mit «FAIL», «Error» oder «Abgebrochen» markieren und mir schicken.

Neu und auf einem echten Windows noch nie gelaufen sind diesmal: das Auslesen der Windows-Sprache und des Listentrennzeichens und der zweisprachige Installer. Unter Linux und im Windows-Nachbau Wine habe ich alles geprüft; der erste Lauf auf GitHub ist trotzdem die Probe aufs Exempel.

## 5. Den Sponsor-Knopf einschalten

Die Datei `.github/FUNDING.yml` verweist auf dein Sponsors-Profil `AdiRegez`. Damit der Knopf erscheint, braucht es noch ein Häkchen:

1. Im Projekt oben auf **Settings**.
2. Auf der Seite «General» nach unten zum Abschnitt **Features**.
3. **Sponsorships** ankreuzen.
4. Zurück auf die Startseite des Projekts: Oben neben «Watch» steht jetzt ein Knopf **Sponsor** mit einem Herz. Ein Klick darauf zeigt dein Profil.

Solange das Projekt privat ist, sehen den Knopf nur du und Leute, die du einlädst.

### Dein Sponsors-Profil ergänzen

Dein Profil unter `github.com/sponsors/AdiRegez` nennt bisher Liloport und «What Was There Before». PYT ergänzt du so: oben rechts auf dein Profilbild → **Your sponsors** → falls eine Liste erscheint, **Dashboard** → links **Profile details** → Text im Feld «Introduction» ergänzen → **Update profile**. Ein Vorschlag, deutsch und englisch wie der Rest deines Profils:

> **PYT – Punch Your Time** ist eine Stempeluhr für den eigenen Computer: Einstempeln mit einem Klick, einem Tastenkürzel oder einem Fusspedal. Alle Zeiten bleiben auf dem eigenen Computer, ohne Konto und ohne Cloud.

> **PYT – Punch Your Time** is a punch clock for your own computer: punch in with a click, a keyboard shortcut or a foot pedal. All times stay on your own computer, with no account and no cloud.

Einen Link auf das Projekt setzt du erst, wenn es öffentlich ist; vorher führt er für andere ins Leere. Aus demselben Grund wählst du PYT unter «Featured work» (bis zu sechs Projekte) erst dann aus.

## 6. Die Beta 2 als Version ablegen (bleibt privat)

1. Reiter **Actions** → links **Windows** → rechts **Run workflow**.
2. *Branch: main* lassen, das Häkchen **«Als Version veröffentlichen»** setzen → grüner Knopf **Run workflow**.
3. Nach etwa 20 Minuten steht auf der Startseite rechts unter **Releases** «PYT v1.0.0b2» mit dem Vermerk **Pre-release** und den beiden Dateien. Der Text dazu ist englisch und deutsch.

## 7. Später: das Projekt öffentlich stellen

Das ist der Schritt nach der Webseite. Die Reihenfolge hat sich bewährt:

1. **Zwei Anleitungen prüfen.** `GITHUB-ANLEITUNG.md` und `TESTANLEITUNG.md` sind an dich gerichtet («schick mir …»). Vor dem Wechsel löschst du `GITHUB-ANLEITUNG.md` im Projekt (Datei öffnen → **…** → *Delete file*). Für `TESTANLEITUNG.md` mache ich dir auf Wunsch eine Fassung für das Publikum.
2. **Sichtbarkeit ändern.** *Settings* → ganz unten **Danger Zone** → *Change repository visibility* → **Change to public**. Damit wird auch die ganze Geschichte der hochgeladenen Fassungen sichtbar.
3. **Beschreibung setzen.** Auf der Startseite rechts neben «About» auf das Zahnrad:
   - *Description*: `Punch clock for your own computer: click, shortcut or USB foot pedal. Local, no account, no cloud. English and German.`
   - *Website*: die Adresse deiner Webseite
   - *Topics*: `time-tracking`, `time-tracker`, `punch-clock`, `foot-pedal`, `windows`, `offline`, `local-first`, `privacy`, `python`, `zeiterfassung`, `stempeluhr`
4. **Vorschaubild.** *Settings* → *General* → **Social preview** → *Edit* → `docs/social-preview.png` aus dem Projektordner hochladen. Dieses Bild erscheint, wenn jemand den Link zum Projekt teilt.
5. **Vertrauliche Meldungen.** *Settings* → links **Advanced Security** → bei **Private vulnerability reporting** auf *Enable*. Darauf verweisen `SECURITY.md` und die Vorlage für Meldungen.
6. **Sponsors-Profil.** Jetzt den Link auf das Projekt eintragen und PYT unter «Featured work» auswählen.
7. **Version veröffentlichen.** Schritt 6 dieser Anleitung wiederholen, falls seit der letzten Version etwas hochgeladen wurde.

Ab dann sind die Bau-Rechner von GitHub für dieses Projekt kostenlos.

## Kosten bis dahin

Für private Projekte rechnet GitHub die Zeit auf seinen Rechnern ab. Im Gratis-Konto ist jeden Monat ein Guthaben inbegriffen. Ein Durchlauf von PYT braucht etwa 20 Minuten auf Windows-Rechnern. Jeder Klick auf *Commit changes* ohne `[skip ci]` startet einen Durchlauf.

Solange du bei GitHub kein Zahlungsmittel hinterlegst, kann nichts abgebucht werden. Den Stand siehst du unter deinem Profilbild → *Settings* → *Billing and licensing*.

## Datenschutz

- Hochgeladen wird nur der Programmcode. Deine erfassten Zeiten liegen in `PYT-Daten` in deinem Benutzerordner, ausserhalb des entpackten Projekts. Lade nie etwas aus diesem Ordner hoch.
- «Private» heisst: Nur du siehst Code, Bauten und Versionen, bis du jemanden einlädst oder das Projekt öffentlich machst.
