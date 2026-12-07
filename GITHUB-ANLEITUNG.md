# PYT privat auf GitHub stellen und dort bauen lassen (nur im Browser)

Diese Anleitung bringt PYT 1.0.0 Beta 1 in ein privates GitHub-Projekt, ausschliesslich über die Webseite github.com. Danach baut GitHub bei jedem Hochladen auf einem Windows-Rechner die Setup-Datei und die tragbare Fassung, prüft beide und stellt sie dir zum Herunterladen bereit. Du brauchst dafür weder Git noch Python auf deinem PC.

Zeitbedarf beim ersten Mal: etwa 30 Minuten, davon 20 Minuten Warten auf den ersten Bau. Nimm einen aktuellen Browser (Edge, Chrome oder Firefox); nur damit lassen sich ganze Ordner hochladen.

Die Schritte mit **(einmalig)** machst du nur beim ersten Mal.

## 1. Leeres Projekt anlegen (einmalig)

1. Auf **github.com** anmelden. GitHub verlangt einen zweiten Faktor (App auf dem Handy oder Sicherheitsschlüssel); richte ihn ein, wenn GitHub danach fragt.
2. Oben rechts auf **+** → **New repository**.
3. Ausfüllen:
   - *Repository name*: `PYT`
   - *Description*: `Punch Your Time – Stempeluhr für Windows`
   - **Private** wählen
   - *Add a README*: **aus** · *.gitignore*: **No .gitignore** · *License*: **No license** (alles drei bringt das Projekt schon mit)
4. **Create repository** klicken. Du landest auf einer fast leeren Seite «Quick setup».

## 2. Dateien vorbereiten (einmalig)

1. `PYT-1.0.0b1.zip` auf deinem PC freigeben (Rechtsklick → *Eigenschaften* → «Zulassen» ankreuzen) und entpacken.
2. Den entpackten Ordner `PYT` im Explorer öffnen. Darin liegen direkt `PYT.pyw`, `README.md`, die Ordner `pyt`, `web` usw. und der Ordner `.github`. **Diese Inhalte** lädst du gleich hoch, nicht den Ordner `PYT` selbst. Sonst landet im Projekt alles eine Ebene zu tief, und GitHub findet den Bauauftrag nicht.

GitHub nimmt höchstens 100 Dateien pro Durchgang; das Projekt hat 113. Darum zwei Durchgänge.

## 3. Hochladen, Durchgang 1: die grossen Ordner (einmalig)

1. Auf der Seite «Quick setup» auf den Link **uploading an existing file** klicken.
2. Im Explorer die vier Ordner **`docs`, `packaging`, `pyt` und `web`** markieren (Strg gedrückt halten und anklicken) und ins Browserfenster auf die Fläche «Drag files here» ziehen.
3. Warten, bis unten die Dateiliste fertig ist (85 Dateien).
4. Unten bei *Commit changes* in das erste Feld `PYT 1.0.0 Beta 1: Programm` schreiben → **Commit changes**.

## 4. Hochladen, Durchgang 2: der Rest (einmalig)

1. Auf der Projektseite oben rechts **Add file** → **Upload files**.
2. Im Explorer **alles Übrige** markieren: den Ordner **`tests`**, den Ordner **`.github`** und alle Dateien auf der obersten Ebene (`.gitattributes`, `.gitignore`, `GITHUB-ANLEITUNG.md`, `LICENSE`, die vier `.bat`-Dateien, `PYT.pyw`, `README.md`, `TESTANLEITUNG.md`). Am einfachsten: alles mit Strg+A markieren und dann mit Strg-Klick die vier Ordner aus Durchgang 1 wieder abwählen.
3. Ins Browserfenster ziehen, warten (28 Dateien).
4. Bei *Commit changes*: `PYT 1.0.0 Beta 1: Tests, Anleitungen, Bauauftrag` → **Commit changes**.

**Kontrolle:** Auf der Startseite des Projekts steht neben dem Namen **Private**. In der Dateiliste stehen ganz oben `.github`, `docs`, `packaging`, `pyt`, `tests`, `web`, darunter die einzelnen Dateien, und das README wird mit dem Logo angezeigt. Fehlt `.github`: Durchgang 2 nur mit diesem Ordner wiederholen. Er ist im Explorer sichtbar; falls nicht: im Explorer *Ansicht* → *Einblenden* → *Ausgeblendete Elemente*.

## 5. Der erste Bau

Mit Durchgang 2 kam der Bauauftrag ins Projekt; GitHub startet den Bau von selbst.

1. Oben auf den Reiter **Actions** klicken. Dort läuft «Windows» mit einem gelben Kreis.
2. Draufklicken. Du siehst vier Kästchen: dreimal «Tests mit Python …» (je etwa 3 Minuten) und danach «PYT.exe und Setup-Datei bauen» (etwa 10 bis 15 Minuten).
3. Warten, bis alle vier einen **grünen Haken** haben.
4. Ganz unten auf derselben Seite, unter **Artifacts**, steht `PYT-windows`. Klicken lädt ein ZIP herunter. Darin liegen `PYT-Setup-1.0.0b1.exe` und `PYT-1.0.0b1-windows-tragbar.zip`.

Was dabei geprüft wurde: alle automatischen Tests unter Windows mit drei Python-Versionen, der Probelauf der fertigen `PYT.exe` (Selbstprüfung und echter Start), die vollständigen Lizenztexte; die Setup-Datei wurde still eingerichtet, noch einmal eingerichtet und wieder entfernt.

Was nicht geprüft wurde: Pedal, Tastenkürzel, Töne und wie PYT auf deinem Bildschirm aussieht. Das bleibt bei der Testanleitung auf deinem PC.

### Wenn ein Kästchen rot wird

1. Auf das rote Kästchen klicken, dann auf den Schritt mit dem roten ✗. Er klappt auf und zeigt die Meldungen.
2. Den Text ab der ersten Zeile mit «FEHL», «Error» oder «Abgebrochen» markieren und mir schicken. Oder oben rechts über das Zahnrad-Menü *Download log archive* und mir die Datei schicken.

Wichtig: Diesen Bauauftrag konnte ich nur auf Linux nachstellen, nicht auf einem echten Windows-Rechner von GitHub. Der erste Lauf ist darum auch ein Test des Bauauftrags. Ein rotes Kästchen beim ersten Mal ist kein Drama; mit der Meldung lässt es sich meist schnell beheben.

## 6. Die Beta als Version veröffentlichen (bleibt privat)

Die Dateien unter *Artifacts* löscht GitHub nach 30 Tagen. Damit die Beta dauerhaft im Projekt liegt, veröffentlichst du sie als Version:

1. Reiter **Actions** → links **Windows** anklicken.
2. Rechts erscheint der graue Knopf **Run workflow** → anklicken.
3. *Branch: main* lassen, das Häkchen **«Als Version veröffentlichen»** setzen → grüner Knopf **Run workflow**.
4. Wieder warten, bis alle Kästchen grün sind (etwa 20 Minuten).
5. Auf der Startseite des Projekts steht rechts unter **Releases** jetzt «PYT v1.0.0b1» mit dem Vermerk **Pre-release** und den beiden Dateien.

Den Namen der Version (`v1.0.0b1`) nimmt der Bauauftrag aus dem Programm; du musst nichts eintippen. Auch diese Version ist privat: Nur wer Zugang zum Projekt hat, sieht sie.

Bitte nicht zusätzlich über *Releases → Draft a new release* eine Version anlegen; das Häkchen erledigt alles.

## 7. Später: eine neue Fassung hochladen

1. **Add file** → **Upload files**, die geänderten Dateien oder Ordner hineinziehen. Gleichnamige Dateien werden ersetzt. GitHub merkt sich jede frühere Fassung.
2. Bei *Commit changes* kurz beschreiben, was sich geändert hat (zum Beispiel `Pausen: Fehler beim Wechsel behoben`) → **Commit changes**.
3. Der Bau startet von selbst.
4. Eine Datei, die es nicht mehr braucht, öffnest du im Projekt und löschst sie über das Menü **…** → *Delete file*. Ich sage dir jeweils dazu, ob das nötig ist.
5. Für eine neue Beta erhöhe ich die Version im Programm (zum Beispiel auf `1.0.0b2`); danach Schritt 6 wiederholen.

Einen Bau ohne Änderung startest du unter *Actions* → *Windows* → **Run workflow**, ohne Häkchen.

## Kosten

Für private Projekte rechnet GitHub die Zeit auf seinen Rechnern ab. Im Gratis-Konto ist jeden Monat ein Guthaben inbegriffen. Ein Durchlauf von PYT braucht etwa 20 Minuten auf Windows-Rechnern (drei Testläufe und der Bau), das sind rund 20 Rappen. Das Guthaben reicht damit für einige Dutzend Durchläufe im Monat. Jeder Klick auf *Commit changes* startet einen Durchlauf; mehrere Dateien darum lieber auf einmal hochladen.

Solange du bei GitHub kein Zahlungsmittel hinterlegst, kann nichts abgebucht werden; ist das Guthaben aufgebraucht, warten weitere Bauten bis zum nächsten Monat. Den Stand siehst du unter deinem Profilbild → *Settings* → *Billing and licensing*.

## Datenschutz

- Hochgeladen wird nur der Programmcode. Deine erfassten Zeiten liegen in `PYT-Daten` in deinem Benutzerordner, ausserhalb des entpackten Projekts. Lade nie etwas aus diesem Ordner hoch.
- «Private» heisst: Nur du siehst Code, Bauten und Versionen, bis du jemanden einlädst oder das Projekt öffentlich machst.
- Vor einem Wechsel auf «öffentlich» bitte die Punkte unter «Vor einer Veröffentlichung zu klären» im README durchgehen.
