# PYT 1.0.0 Beta 2 testen

Diese Anleitung hat drei Teile:

1. **Die Windows-Fassung bauen** (Abschnitt 3): aus diesem Ordner die Setup-Datei erzeugen. Etwa 15 Minuten, das meiste davon wartest du.
2. **Die Installation prüfen** (Abschnitt 4): etwa 10 Minuten.
3. **Die Prüfliste** (Abschnitt 5): einmal durch alle Funktionen. Wer die Beta 1 schon durchgespielt hat, braucht nur die Schritte mit dem Vermerk **neu** (N3, N11, M1 und den ganzen Abschnitt O); das sind etwa 20 Minuten. Der ganze Durchlauf dauert rund anderthalb Stunden.

Jeder Schritt hat eine Nummer. Wenn etwas anders ist als beschrieben, notier die Nummer und was du stattdessen gesehen hast. Am Schluss schickst du mir alles in einer Nachricht (siehe Abschnitt 8).

## Neu seit der Beta 1

- **Englisch.** Die Seite im Browser, das Programmfenster, die Einblendungen, die Erinnerungen und die Fehlermeldungen gibt es auf Deutsch und Englisch.
- **Sprachwahl.** Vorgabe ist die Sprache von Windows (Deutsch, sonst Englisch). Unter *Einstellungen → Verhalten → Sprache (Language)* wählst du selbst. Der Wechsel gilt sofort, in allen offenen Tabs und im Programmfenster.
- **Installer zweisprachig.** Setup-Datei und Deinstaller richten sich nach der Anzeigesprache von Windows. Bei dir bleiben sie deutsch.
- **Installer berichtigt.** Die letzte Seite zeigt jetzt beide Absätze ganz; der Deinstaller zeigt seinen Text ganz und sagt am Ende, dass deine Zeiten bleiben.
- **CSV-Datei.** Das Trennzeichen richtet sich nach den Regionseinstellungen von Windows, damit Excel die Spalten auf jedem Computer richtig trennt. Auf einem Schweizer oder deutschen Windows bleibt es der Strichpunkt.
- **Tragbare Fassung** heisst neu `PYT-1.0.0b2-windows-portable.zip`.
- **Dateien fürs Publikum:** `README.md` ist jetzt englisch, die deutsche Anleitung heisst `README.de.md`. Dazu kommen `CHANGELOG.md`, `CONTRIBUTING.md`, `SECURITY.md`, Vorlagen für Meldungen und der Sponsor-Knopf (Ordner `.github`).

Deine Daten bleiben, wie sie sind. Hast du in der Beta 1 einmal eine Einstellung geändert, steht die Sprache jetzt fest auf «Deutsch»; sonst steht sie auf «Automatisch». Auf einem deutschen Windows ist beides dasselbe.

## Was ich geprüft habe und was nicht

Unter Linux:

- 356 automatische Tests mit Python 3.11, 3.12 und 3.13. Die Fenster-Tests liefen nur mit 3.12, weil den beiden anderen Python-Installationen bei mir tkinter fehlt.
- Zufallsprüfungen der Zeiterfassung und der Tagesprogramme: einige hundert zufällige Abläufe, nach jedem Schritt auf Widersprüche geprüft.
- ein Durchlauf der ganzen deutschen Weboberfläche in Chrome mit 124 Prüfpunkten, ein zweiter mit 58 Prüfpunkten für die englische Fassung und den Wechsel der Sprache (zwei Tabs, amerikanische und britische Schreibweise des Datums, CSV-Datei, Erinnerung), dazu die Sofortmeldung mit drei Tabs, die sich als «im Hintergrund» ausgeben: Ihr Favicon wechselt innert 2 Sekunden, auch nachdem der Tab mit der Verbindung geschlossen wurde. Zur Gegenprobe ohne Sofortmeldung wechselt es nicht.
- eine Prüfung der Zugänglichkeit (Kontraste, Beschriftungen) in 19 Zuständen, je hell und dunkel, und alle Ansichten bei vier Fensterbreiten bis hinunter zu 320 Pixeln.
- das Programmfenster auf einer virtuellen Anzeige, bedient mit Maus und Tastatur, mit dem Wechsel des Fenstersymbols beim Ein- und Ausstempeln und dem Wechsel der Sprache, während die Zeit läuft.
- den Installer unter Wine, einem Windows-Nachbau für Linux: einrichten, erneut einrichten, Autostart, entfernen, und den Namen unter «Installierte Apps» Zeichen für Zeichen. Dazu alle Seiten von Installer und Deinstaller auf Deutsch und Englisch angesehen, auch die Wahl der Sprache nach dem System (Deutsch, Englisch, Französisch → Englisch). Als `PYT.exe` diente dabei ein Platzhalter.

Auf GitHub unter Windows (Windows Server 2025, bei jedem Hochladen): die automatischen Tests mit drei Python-Versionen, der Bau der `PYT.exe` mit Probelauf (Weboberfläche, Stempeln, Zeichnen, Programmfenster mit eigenen Schriften) und die vollständigen Lizenztexte. Mit dieser Fassung kommen dort dazu: das Lämpchen in der Taskleiste über die echte Windows-Schnittstelle und die Setup-Datei, die still eingerichtet, geprüft und wieder entfernt wird.

**Nur auf deinem PC lässt sich prüfen**, wie es aussieht und sich anfühlt:

- das Programmfenster unter Windows: die Schrift, die Schärfe bei 125 % oder 150 % Skalierung, die dunkle Darstellung (A2 bis A4, A9).
- das Lämpchen und das Symbol in der Taskleiste (B2, B3, H9). Auf GitHub gibt es keinen Bildschirm, auf dem man es sehen könnte.
- die runden Ecken der Erinnerung und der Einblendung (H2, I2).
- Tastenkürzel und Pedal, der Ton, der Fokus (Abschnitt H).
- die Einrichtung mit Klicks statt still (Abschnitt 4).
- der Wechsel der Sprache im echten Programmfenster und in den Einblendungen (Abschnitt O) und die CSV-Datei in deinem Excel (O6).

Für den Fall, dass sich das gezeichnete Programmfenster auf deinem Computer nicht aufbauen lässt, erscheint von selbst ein schlichtes Fenster aus gewöhnlichen Knöpfen. PYT funktioniert dann trotzdem. Sag mir in dem Fall Bescheid und schick die Datei `pyt.log` mit.

Zwei weitere Lücken:

- **Python-Version.** Geprüft ist bis 3.13. Mit neueren Versionen konnte ich nicht prüfen. Die automatischen Tests (Abschnitt 2) zeigen in wenigen Sekunden, ob deine Version passt.
- **Browser.** Geprüft ist Chrome. Edge benutzt dieselbe Technik. Firefox ist ungeprüft.

Die Bilder in `README.md` und `README.de.md` stammen aus meiner Linux-Umgebung. Unter Windows steht der kleine Text im Programmfenster in der Schrift Segoe UI und sieht darum etwas feiner aus.

## 1. Vorbereitung

1. **Python prüfen.** Öffne die Eingabeaufforderung (`Win+R`, `cmd`, Enter) und gib ein: `py --version`. Kennt Windows den Befehl nicht, versuch `python --version`. Erscheint eine Version ab 3.11, ist alles bereit.
2. **Sonst Python installieren:** von python.org oder aus dem Microsoft Store, mit den vorgeschlagenen Einstellungen. Öffne danach eine neue Eingabeaufforderung und prüf noch einmal. Das Python, mit dem 0.2.0 lief, genügt.
3. **ZIP freigeben.** Rechtsklick auf `PYT-1.0.0b2.zip` → *Eigenschaften*. Steht unten «Zulassen», setz den Haken und bestätige. Das erspart Warnungen beim Start.
4. **Entpacken.** Rechtsklick → *Alle extrahieren…*, zum Beispiel nach `C:\Users\<dein Name>\`. Es entsteht der Ordner `PYT`. Nimm einen Ort ausserhalb von OneDrive; beim Bau entstehen dort viele kleine Dateien.
5. **Ein laufendes PYT 0.2.0 beenden**, falls eines offen ist.

## 2. Automatische Tests

Doppelklicke `Tests-ausfuehren.bat`.

Zeigt Windows «Der Computer wurde durch Windows geschützt», klick auf *Weitere Informationen* und dann auf *Trotzdem ausführen*. Das passiert bei Dateien aus dem Internet, die nicht signiert sind.

**Erwartet:** Zuoberst steht die Python-Version. Für ein paar Sekunden blitzen kleine Fenster auf; das sind die Tests des Programmfensters. Danach folgt `Ran 356 tests` und in der letzten Zeile `OK (skipped=2)`: Ein Test gilt nur unter Linux, und einer liest die Web-Schrift nur, wenn das Zusatzpaket fontTools installiert ist. Steht dort `OK (skipped=5)`, ist das auch in Ordnung: Drei Tests zur Zeitumstellung laufen nur, wenn der Computer auf mitteleuropäische Zeit eingestellt ist.

Steht dort `FAILED` oder eine Fehlermeldung, kopier mir den ganzen Text aus dem Fenster. Diese Tests laufen bei dir zum ersten Mal unter Windows; ein Fehler hier ist für mich die wertvollste Rückmeldung. Den Rest der Anleitung kannst du trotzdem versuchen.

## 3. Die Windows-Fassung bauen

Hier entsteht aus dem Ordner `PYT` die Datei `PYT-Setup-1.0.0b2.exe`. Das musst du nur einmal machen; die fertige Setup-Datei kannst du danach weitergeben.

### Was du brauchst

- **Python 3.11 oder neuer** (Schritt 1 der Vorbereitung). Das Skript prüft selbst, ob dein Python alles Nötige mitbringt.
- **Eine Internetverbindung** beim ersten Bau. Das Skript lädt damit das Werkzeug PyInstaller. Es verpackt Python und PYT zu einer `PYT.exe`. Das betrifft nur den Bau: PYT selbst greift nie aufs Internet zu, auch die fertige `PYT.exe` nicht.
- **NSIS**, ein kleines, freies Programm, das die Setup-Datei baut. Fehlt es, bietet das Skript an, es zu installieren.

### Schritt für Schritt

| Nr. | Schritt | Erwartet |
|---|---|---|
| S1 | Im Ordner `PYT` die Datei `Setup-bauen.bat` doppelklicken. Bei der Warnung von Windows: *Weitere Informationen* → *Trotzdem ausführen*. | Ein Konsolenfenster mit der Überschrift «PYT fuer Windows bauen» und der Python-Version. |
| S2 | Warten. | «[Vorbereitung] Eigene Python-Umgebung im Ordner build\venv», dann «[Vorbereitung] PyInstaller laden (braucht jetzt das Internet)» mit einigen Zeilen zum Herunterladen. Das dauert ein bis zwei Minuten. |
| S3 | Fragt das Skript «NSIS jetzt installieren (winget)?», drück `J`. Windows fragt danach, ob die App Änderungen vornehmen darf: *Ja*. | NSIS wird installiert. Erscheint die Frage nicht, ist NSIS schon da. |
| S4 | Warten. Dabei blitzen kleine Fenster auf, und einmal erscheint für einige Sekunden das Programmfenster von PYT. Lass es in Ruhe; es schliesst sich von selbst. | Nacheinander sechs Schritte: «[1/6] Automatische Tests» (endet mit `OK (skipped=2)`), «[2/6] PYT verpacken (PyInstaller)» (ein bis drei Minuten), «[3/6] Probelauf des verpackten Programms», «[4/6] Lizenztexte dazulegen» (darunter je eine Zeile für Python, Tcl und Tk; bei Tcl und Tk steht entweder ein Ort oder «in python-LICENSE.txt enthalten». Die Zeile «Achtung, nicht gefunden» darf nicht vorkommen), «[5/6] Setup-Datei bauen (NSIS)», «[6/6] Tragbare Fassung (ZIP)». |
| S5 | Die Zeilen unter «[3/6] Probelauf» lesen. | Vier Zeilen, die mit `ok` beginnen (Dateien der Weboberfläche, Zeiterfassung, Zeichnen der Tasten, Programmfenster), dann «Ergebnis: alles in Ordnung», «gestartet: PYT 1.0.0b2, Programmfenster: shown», «Weboberfläche wird ausgeliefert» und «mit «--quit» sauber beendet». In der Zeile «Programmfenster» steht «eigene Schriften: ja» und «runde Ecken der Einblendungen: ja». |
| S6 | Das Ende abwarten. | «Fertig.» und «Alles gebaut. Die Dateien liegen im Ordner "dist"». Der Explorer öffnet den Ordner `dist` mit `PYT-Setup-1.0.0b2.exe` und `PYT-1.0.0b2-windows-portable.zip`. |

Schick mir bitte in jedem Fall den Text unter «[3/6] Probelauf», auch wenn alles klappt. Er sagt mir, ob die Schriften und die runden Ecken unter Windows funktionieren. Markieren mit der Maus, kopieren mit Enter.

### Wenn der Bau stockt

| Meldung | Was hilft |
|---|---|
| «Auf diesem Computer wurde kein Python gefunden.» | Python von python.org oder aus dem Microsoft Store installieren und die Datei noch einmal starten. |
| «Diesem Python fehlt "tkinter" (tcl/tk).» | Python von python.org neu installieren. Fragt der Installer nach Bestandteilen, bleibt «tcl/tk and IDLE» angekreuzt. |
| «PyInstaller liess sich nicht laden.» | Internetverbindung prüfen. In einem Schul- oder Firmennetz sperrt manchmal die Firewall; zu Hause klappt es dann. |
| «Abgebrochen: Mindestens ein Test ist gescheitert» | Mir den Text schicken. Trotzdem bauen: Eingabeaufforderung im Ordner `PYT` öffnen und `Setup-bauen.bat --skip-tests` eingeben. |
| «Abgebrochen: Die Selbstprüfung des verpackten Programms ist gescheitert» oder ein anderer Abbruch bei «[3/6]» | Mir den Text schicken. Er nennt, was fehlt. |
| «NSIS wurde nicht gefunden.» am Ende | Es entsteht nur die tragbare Fassung. In einer Eingabeaufforderung `winget install NSIS.NSIS` eingeben, danach `Setup-bauen.bat` noch einmal starten. Der zweite Lauf ist schneller. |
| «Achtung: Diese Lizenztexte fehlen im Programmordner» am Ende | Das Programm funktioniert, darf so aber nicht weitergegeben werden. Mir den Text schicken; er nennt die fehlenden Dateien. |
| Der Virenschutz meldet sich bei `PYT.exe` oder der Setup-Datei | Das kommt bei frisch gebauten, nicht signierten Programmen vor. Die Datei stammt aus deinem eigenen Bau. Lass sie zu, oder schick mir die Meldung. |

Der Ordner `build` enthält danach die Werkzeuge und Zwischenstände, `dist` das Ergebnis. Beide darfst du löschen; ein neuer Bau legt sie wieder an.

## 4. Die Installation prüfen

| Nr. | Schritt | Erwartet |
|---|---|---|
| N1 | `PYT-Setup-1.0.0b2.exe` im Ordner `dist` doppelklicken, **nicht** «Als Administrator ausführen». Bei «Der Computer wurde durch Windows geschützt»: *Weitere Informationen* → *Trotzdem ausführen*. Dass es ein paar Sekunden dauert, bis das Fenster erscheint, ist normal: Windows prüft die unbekannte Datei zuerst auf Viren. | Windows fragt nicht nach Administratorrechten. Es erscheint «PYT einrichten» mit der Uhrfigur und dem Boxhandschuh am linken Rand. Titel und Text zeigen die Umlaute richtig: «Installation von PYT – Punch Your Time», «für deinen Computer», «Tastenkürzel», «Läuft PYT gerade». |
| N2 | «Weiter» klicken. | Die Seite «Was soll eingerichtet werden?»: «PYT (Programm und Eintrag im Startmenü)» ist grau angekreuzt, «Verknüpfung auf dem Desktop» angekreuzt, «PYT bei der Anmeldung an Windows starten» nicht. |
| N3 **neu** | Den Autostart ankreuzen, «Weiter», den vorgeschlagenen Ordner lassen, «Installieren». | Nach wenigen Sekunden «PYT ist eingerichtet» mit dem Haken «PYT jetzt starten». Darüber stehen zwei Absätze, beide ganz lesbar; der zweite endet mit «… im Ordner «PYT-Daten» in deinem Benutzerordner.» Alle Seiten sind deutsch. |
| N4 | «Fertigstellen» klicken. | PYT startet: Programmfenster und Stempeluhr im Browser. |
| N5 | Startmenü öffnen und `PYT` tippen. | Der Eintrag «PYT» mit der Uhrfigur als Symbol. Auf dem Desktop liegt dieselbe Verknüpfung. |
| N6 | *Einstellungen → Apps → Installierte Apps*, nach `PYT` suchen. | «PYT – Punch Your Time» mit einem Gedankenstrich (keine Zeichen wie «â€“»), Version 1.0.0b2, Herausgeber Adrian Regez. Hattest du die erste Fassung schon eingerichtet: Die neue einfach darüber installieren; der Name wird dabei berichtigt. |
| N7 | Im Explorer `%LOCALAPPDATA%\Programs\PYT` in die Adresszeile eingeben. Rechtsklick auf `PYT.exe` → *Eigenschaften* → *Details*. | Im Ordner liegen `PYT.exe`, `PYT-entfernen.exe`, `LIZENZ.txt`, `LIZENZEN-DRITTER.txt` und die Ordner `_internal` und `lizenzen`. Im Ordner `lizenzen` liegen mindestens `python-LICENSE.txt`, `Figtree-OFL.txt` und `Lilita-OFL.txt`, je nach Python auch `tcl-license.terms` und `tk-license.terms`. Öffnest du `python-LICENSE.txt`, kommen darin unter anderem OpenSSL und Tcl vor. In den Details steht unter Copyright «© 2026 Adrian Regez, MIT-Lizenz». |
| N8 | Einstempeln. Dann `PYT-Setup-1.0.0b2.exe` noch einmal starten und bis zum Ende durchklicken, ohne etwas zu ändern. | Das laufende PYT schliesst sich von selbst, bevor die Dateien ersetzt werden. Der Autostart ist auf der zweiten Seite noch angekreuzt. Nach dem Start von PYT endet der Abschnitt zum Zeitpunkt der Einrichtung; deine Daten sind da. |
| N9 | Windows abmelden und wieder anmelden (oder neu starten). | PYT startet von selbst, verkleinert in der Taskleiste und ohne Browser-Tab. Ein Klick auf das Symbol in der Taskleiste zeigt das Programmfenster. |
| N10 | Die Prüfliste in Abschnitt 5 mit dieser installierten Fassung durchgehen. | – |
| N11 **neu** | Zum Schluss: *Einstellungen → Apps*, bei PYT «Deinstallieren». | «PYT entfernen» mit dem Satz, dass die erfassten Zeiten erhalten bleiben. Der Text darunter ist ganz lesbar und endet mit «… wird vorher beendet und stempelt aus.» Nach dem Entfernen steht oben «Fertig» und «PYT ist entfernt. Deine Zeiten liegen weiterhin im Ordner «PYT-Daten».» Danach sind der Eintrag im Startmenü, die Verknüpfung auf dem Desktop und der Autostart weg. Der Ordner `C:\Users\<dein Name>\PYT-Daten` ist noch da. |

Die tragbare Fassung prüfst du in Abschnitt M.

## 5. Prüfliste

Die Schritte gelten für die installierte Fassung. Wer lieber aus dem Quelltext startet, nimmt statt des Startmenüs `PYT-starten.bat`; alles andere ist gleich.

### A. Start, Aussehen und Programmfenster

| Nr. | Schritt | Erwartet |
|---|---|---|
| A1 | PYT starten (Startmenü oder `PYT-starten.bat`). | Es erscheint ein kleines Fenster «PYT – Punch Your Time». Der Browser öffnet die Stempeluhr unter `http://127.0.0.1:16252/`. Windows fragt nicht nach einer Freigabe für die Firewall. |
| A2 | Programmfenster ansehen. | Ein rundes, sandfarbenes Feld mit dem Zählwerk `00:00:00` in grosser, runder Comic-Schrift; rechts «Heute» und die Zeit von heute. Darunter eine graue Lampe und «Ausgestempelt.» (oder «Sonstige Pause seit …», wenn du heute schon gestempelt hast). Dann eine breite orange Taste «Einstempeln» mit dunklem Rand; sie sitzt auf einem dunklen Sockel. Unter «Einstempeln» steht klein, auf welches Projekt gestempelt wird. Darunter zwei kleine helle Tasten «Im Browser öffnen» und «Beenden», zuunterst die Adresse der Seite. Alle Kanten sind glatt, die Schrift ist scharf. |
| A3 | Mit der Maus über die orange Taste fahren, die Maustaste drücken und halten, dann loslassen. | Über der Taste wird der Mauszeiger zur Hand und die Taste etwas heller. Beim Drücken senkt sie sich auf den Sockel. Beim Loslassen stempelt PYT ein: Das Feld wird orange, das Zählwerk läuft dunkelblau, die Lampe ist grün, die Taste ist dunkel, heisst «Ausstempeln» und bleibt eingerastet. Stemple danach wieder aus. |
| A4 | Ins Programmfenster klicken (neben die Tasten) und dreimal `Tab` drücken, dann zweimal die `Leertaste`. | Mit jedem `Tab` wandert ein dunkler Ring eine Taste weiter: zu «Im Browser öffnen», zu «Beenden», dann zur grossen Stempeltaste. Die Leertaste drückt die Taste mit dem Ring: Die Stempeltaste senkt sich kurz und stempelt ein, beim zweiten Mal wieder aus. Ein Mausklick ins Fenster lässt den Ring verschwinden. |
| A5 | Taskleiste ansehen. | PYT hat ein eigenes Symbol: die Uhr mit dem roten Boxhandschuh. |
| A6 | PYT ein zweites Mal starten. | Kein zweites Programmfenster. Es öffnet sich nur ein weiterer Browser-Tab mit derselben Adresse. |
| A7 | Die Seite im Browser ansehen. | Cremefarbener Hintergrund mit feinen Rasterpunkten. Oben links das Logo (Uhrfigur, die ein roter Boxhandschuh trifft) und «PYT», daneben die Bereiche; der gewählte ist orange mit dunklem Rand. Links ein grosses rundes Feld mit dem Zählwerk in derselben kräftigen Schrift wie im Programmfenster und der orangen Taste «Einstempeln» mit Rand und Sockel. Alle Karten haben dunkelblaue Konturen und einen harten Schatten nach rechts unten. Rechts eine helle Karte mit dem Datum; oben rechts ist ihre Ecke abgeschnitten. |
| A8 | «Einstellungen» wählen und nach unten zu «Über PYT» blättern. | Dasselbe Zeichen wie in der Kopfzeile, daneben «PYT – Punch Your Time, Version 1.0.0b2» und «© 2026 Adrian Regez. Freie Software unter der MIT-Lizenz: Du darfst PYT nutzen, weitergeben und verändern.». |
| A9 | In Windows unter *Einstellungen → Personalisierung → Farben* den App-Modus auf «Dunkel» stellen. PYT beenden und neu starten. | Die Seite ist dunkel und bleibt gut lesbar. Das Programmfenster ist ebenfalls dunkel, samt Titelleiste; die orange Taste bleibt orange. Beim Einstempeln wird das Feld orange wie in der hellen Darstellung. Stell den Modus danach zurück, wenn du willst, und starte PYT neu. |

### B. Stempeln

| Nr. | Schritt | Erwartet |
|---|---|---|
| B1 | Im Browser die orange Taste «Einstempeln» klicken. | Die Taste rastet ein: Sie senkt sich, wird dunkel, die Lampe grün, die Beschriftung «Ausstempeln». Das Feld wird orange, und hinter dem Zählwerk gehen Strahlen auf wie auf einem alten Plakat. Das Zählwerk läuft. Darunter steht «Läuft auf «Allgemein» seit …». Auf der Karte rechts erscheint eine orange hinterlegte Zeile mit «läuft». |
| B2 | Programmfenster und Browser-Tab ansehen. | Im Programmfenster ist das Feld ebenfalls orange, und das Zählwerk läuft mit. Der Tab heisst «0:00 läuft – PYT»; sein Symbol ist die vereinfachte Uhr mit Boxhandschuh; der Handschuh ist jetzt grün statt rot. Oben rechts auf der Seite steht die laufende Zeit in einem orangen Feld. **Neu:** In der Taskleiste sitzt unten rechts auf dem Symbol von PYT ein grünes Lämpchen. Je nach Windows zeigt das Symbol in der Taskleiste zusätzlich den grünen Handschuh; in Alt+Tab und in der Titelleiste des Programmfensters ist er sicher zu sehen. |
| B3 | 10 Sekunden warten, «Ausstempeln» klicken. | Das Feld wird wieder grau, das Zählwerk blass. Die Zeile bekommt unter «Geht» eine Zeit. Beide Zeiten sind schwarz gestempelt. Darunter steht die Summe. Das Symbol im Tab zeigt wieder den roten Handschuh, oben rechts steht «Ausgestempelt». Das Lämpchen in der Taskleiste ist weg. |
| B4 | Einstempeln und innert 3 Sekunden wieder ausstempeln. | Es entsteht kein neuer Abschnitt. Alles unter 5 Sekunden gilt als Versehen. |
| B5 | Im Programmfenster «Einstempeln» klicken. | Der Browser zeigt innert 2 Sekunden, dass die Zeit läuft. Stemple danach im Programmfenster wieder aus. |

### C. Projekte

| Nr. | Schritt | Erwartet |
|---|---|---|
| C1 | Unter «Projekt wählen» ins Feld «Neues Projekt» `Test A` eintragen, «Anlegen» klicken. Dasselbe mit `Test B`. | Neben «Allgemein» erscheinen zwei neue Tasten mit je einem farbigen Punkt. |
| C2 | Taste «Test A» klicken. | Die Zeit läuft auf Test A. Die Taste ist dunkel. |
| C3 | Nach 10 Sekunden Taste «Test B» klicken. | Ein Klick genügt: Auf der Karte endet der Abschnitt «Test A», und «Test B» beginnt zur selben Uhrzeit. |
| C4 | «Ausstempeln» klicken, die grosse Taste ansehen, dann klicken. | Unter «Einstempeln» steht «auf «Test B»», im Browser wie im Programmfenster. Der Klick stempelt wieder auf Test B ein. Stemple danach aus. |
| C5 | Oben «Projekte» wählen, bei Test B «Bearbeiten»: Name `Test Beta`, andere Farbe, «Speichern». | Name und Farbe ändern sich in der Liste, auf der Stempeluhr und in den bisherigen Abschnitten. |
| C6 | Bei Test A «Archivieren» klicken. | Test A verschwindet aus der Liste. Darunter erscheint «Archivierte Projekte (1)»; ein Klick darauf zeigt Test A mit dem Knopf «Reaktivieren». Auf der Stempeluhr hat Test A keine Taste mehr. Die erfassten Abschnitte bleiben. |
| C7 | Ein Projekt `Leer` anlegen und gleich «Löschen» klicken. | Nach einer Rückfrage ist es weg. Bei Projekten mit erfasster Zeit gibt es keinen Knopf «Löschen». |

### C2. Arbeitgeber und Tagessoll

| Nr. | Schritt | Erwartet |
|---|---|---|
| CA1 | Oben «Projekte» wählen. | Zuoberst in der Liste steht «Allgemein – Zeit ohne Projekt». Jede Zeile hat eine Auswahl «Kein Arbeitgeber». Unter der Liste folgt die Karte «Arbeitgeber» mit «Noch kein Arbeitgeber angelegt.». |
| CA2 | Bei «Neuer Arbeitgeber» `Schule Test` eintragen, Tagessoll `0` Std. `2` Min., «Arbeitgeber anlegen». Dasselbe noch einmal mit `schule test`. | Der Arbeitgeber erscheint mit «0:02» und «0» Projekten. Der zweite Versuch meldet, dass es den Namen schon gibt. |
| CA3 | In der Projektliste bei «Test Beta» und bei «Allgemein» den Arbeitgeber «Schule Test» wählen. | Meldung «Arbeitgeber zugeordnet.». Bei «Schule Test» steht jetzt «1» Projekt. |
| CA4 | «Stempeln» öffnen und auf «Test Beta» einstempeln. | Unter dem Zählwerk steht ein Balken «Schule Test» mit «0:00 von 0:02». Er füllt sich. |
| CA5 | Gut zwei Minuten warten, ohne etwas zu tun. Ein anderes Programm darf im Vordergrund sein. | Innert einer halben Minute nach Erreichen der zwei Minuten: ein Ton, unten rechts die Einblendung «Tagessoll erreicht!», und oben auf der Seite ein senfgelbes Feld mit Strahlen: die Uhrfigur tanzt (sie wippt hin und her), daneben «Tagessoll erreicht!» und «Für «Schule Test» sind die 0:02 Stunden:Minuten von heute geschafft.». Der Balken ist grün und sagt «Soll erreicht». |
| CA6 | «Juhu» klicken. Aus- und wieder einstempeln. | Das Feld verschwindet und kommt heute für diesen Arbeitgeber nicht wieder. |
| CA7 | Ausstempeln. Unter «Projekte» bei «Schule Test» auf «Bearbeiten»: Tagessoll `7` Std. `30` Min., «Speichern». | In der Liste steht «7:30». Auf der Stempeluhr zeigt der Balken «… von 7:30». |

### C3. Pausen mit Symbol

| Nr. | Schritt | Erwartet |
|---|---|---|
| CP1 | «Stempeln» öffnen, einstempeln. Die Zeile «Pause machen» ansehen. | Sechs runde Comic-Symbole: Kaffeetasse, Teller, Zigarette, WC-Rolle, Telefon, Sprechblase. Fährst du darüber, nennt ein kleines Feld die Art. Darunter: «Ein Klick stempelt aus und merkt sich, wofür.» |
| CP2 | Auf die Kaffeetasse klicken. | PYT stempelt aus. Unter dem Zählwerk steht «Kaffeepause seit …». Die Tasse ist hervorgehoben. Auch das Programmfenster zeigt «Kaffeepause seit …». |
| CP3 | Auf das Telefon klicken. | Die Art wechselt auf «Telefonpause», die Anfangszeit bleibt. |
| CP4 | Gut eine Minute warten, dann einstempeln (Taste, Pedal oder Kürzel). «Pausen» öffnen. | Oben unter «Pause machen» stehen dieselben Symbole gross mit Namen und der Satz «Pausen heute: 1, zusammen 0:01 Stunden:Minuten.» |
| CP5 | Mit dem Tastenkürzel oder im Programmfenster ausstempeln, eine gute Minute warten, einstempeln. | Die Stempeluhr zeigte in der Zwischenzeit «Sonstige Pause seit …». Unter «Pausen» sind es jetzt 2 Pausen. |
| CP6 | Ausstempeln und nach zehn Sekunden wieder einstempeln. Danach von einem Projekt aufs andere umstempeln. | Die Zahl der Pausen bleibt bei 2: Pausen unter einer Minute und Projektwechsel zählen nicht. |

### D. Kommentare

| Nr. | Schritt | Erwartet |
|---|---|---|
| D1 | Einstempeln, ins Feld «Kommentar zum laufenden Abschnitt» `Prüfung vorbereiten` tippen. | Nach knapp einer Sekunde steht darunter «Gespeichert». Der Text erscheint in der laufenden Zeile der Karte. |
| D2 | Den Kommentar um `, Kapitel 3` ergänzen und sofort «Ausstempeln» klicken. | Der ganze Kommentar steht beim abgeschlossenen Abschnitt. |
| D3 | Bei einem anderen abgeschlossenen Abschnitt auf den Stift klicken, als Kommentar `Elterngespräch` eintragen, «Speichern». | Die Karte zeigt den neuen Kommentar. Die Zeiten bleiben schwarz gestempelt: Ein Kommentar ändert nichts daran, dass die Uhr sie gestempelt hat. |

### E. Korrigieren

Nimm für E2 bis E5 Uhrzeiten von heute, die vor deinem ersten Stempel liegen, zum Beispiel 06:00 bis 07:00.

| Nr. | Schritt | Erwartet |
|---|---|---|
| E1 | Beim obersten Abschnitt der Karte auf den Stift klicken, «Von» um eine Minute früher stellen, «Speichern». | Die Dauer wächst. Beide Zeiten dieser Zeile sind jetzt rot gestempelt, und in der Zeile steht «von Hand». Unter der Liste erklärt ein Satz die roten Stempel. |
| E2 | «Abschnitt nachtragen» klicken, Von `06:00`, Bis `07:00`, «Speichern». | Im Dialog steht «Dauer 1:00». Die neue Zeile ist rot gestempelt mit «von Hand». |
| E3 | Noch einmal nachtragen: Von `06:30`, Bis `07:30`. | Der Dialog bleibt offen und meldet «Überschneidet sich mit dem Abschnitt von … bis …». Schliess ihn mit «Abbrechen». |
| E4 | Bei der Zeile 06:00 auf den Stift, Bis auf `07:15` ändern, «Speichern». | Die Dauer ist 1:15. |
| E5 | Bei dieser Zeile auf den Papierkorb klicken. | Rückfrage «Abschnitt löschen?». Nach «Löschen» ist die Zeile weg. |
| E6 | Nachtragen: bei «Von» die jetzige Uhrzeit, bei «Bis» eine Stunde später. | Meldung «Die Zeit liegt in der Zukunft.» Schliess den Dialog mit «Abbrechen». |
| E7 | Einstempeln, in der laufenden Zeile auf den Stift, «Seit» um zwei Minuten früher stellen, «Speichern». | Das Zählwerk springt um zwei Minuten vor. Die Zeit unter «Kommt» ist rot gestempelt. Liegt in diesen zwei Minuten ein anderer Abschnitt, meldet der Dialog stattdessen die Überschneidung. Stemple danach aus. |

### F. Einträge und Auswertung

| Nr. | Schritt | Erwartet |
|---|---|---|
| F1 | Oben «Einträge» wählen. | Eine Wochenleiste mit sieben Tagen. Die Säule von heute ist orange mit dunklem Rand, die anderen sind blass. Darunter die Karte von heute. Rechts oben das Suchfeld. |
| F2 | «Vortag» klicken, dort «Abschnitt nachtragen»: Von `09:00`, Bis `10:30`, Kommentar `Zeugnisse schreiben`. | Die Karte von gestern zeigt den Abschnitt. Die Wochenleiste zeigt die Woche des gewählten Tages; gestern hat dort jetzt eine Säule. |
| F3 | Mit der Maus über eine Säule fahren, dann darauf klicken. | Ein kleines Feld zeigt Dauer und Datum. Der Klick zeigt die Karte dieses Tages. «Heute» führt zurück. |
| F4 | Oben «Auswertung» wählen. | Gross die Summe der Woche, daneben drei Kacheln (Pausen, Bewegungspausen gemacht, Tagessoll erreicht). Darunter ein oranger Balken mit dunklem Rand pro Projekt, mit Dauer und Anteil, dann die Abschnitte «Nach Arbeitgeber», «Pro Tag» mit einer Säule pro Tag, «Pausen nach Art» und «Bewegungspausen und Arbeitsanker». «Als Tabelle zeigen» klappt die Zahlen der Säulen als Tabelle auf. |
| F5 | «Als CSV-Datei speichern» klicken, die Datei mit Excel öffnen. | Die Datei heisst `pyt-export_…csv`. Excel zeigt die Spalten Datum, Start, Ende, Dauer, Minuten, Projekt, Kommentar, Arbeitgeber. Umlaute stimmen. |
| F6 | «Eigener Zeitraum» wählen, bei «Von» ein späteres Datum eintragen als bei «Bis». | Meldung «Das Enddatum liegt vor dem Anfangsdatum.» |
| F7 | «Diese Woche» wählen. In der Zeile «Zeigen» auf «Tage» und «Bewegungspausen» klicken. Seite neu laden (`F5`). | Die beiden Knöpfe sind durchgestrichen, ihre Abschnitte verschwinden. Nach dem Neuladen ist die Auswahl dieselbe. Schalte danach alles wieder ein. |
| F8 | Bei «Arbeitgeber» «Schule Test» wählen, dann wieder «Alle». | Summe, Projekte und Tage zeigen nur die Zeit dieses Arbeitgebers; die Pausen bleiben. Im Abschnitt «Nach Arbeitgeber» steht bei «Schule Test» das Soll und an wie vielen Arbeitstagen es erreicht war. |
| F9 | Im Abschnitt «Pausen nach Art» auf «Alle … Pausen zeigen und ändern» klicken. Bei der Telefonpause die Art auf «Essenspause» stellen. Die sonstige Pause mit dem Papierkorb löschen. | Eine Tabelle mit Datum, Zeit, Dauer und Art jeder Pause. Die Balken darüber passen sich an: Essenspause statt Telefonpause, die gelöschte Pause fehlt. |
| F10 | Das Browserfenster ganz schmal ziehen und «Projekte» und «Auswertung» ansehen. | Nichts ragt seitlich hinaus. Die Projektliste wird zu Karten: Name oben, darunter Arbeitgeber, Angaben und Knöpfe. |

### G. Suche

Die Suche braucht die Kommentare aus D1, D3 und F2.

| Nr. | Schritt | Erwartet |
|---|---|---|
| G1 | Oben «Einträge» wählen, ins Feld «Kommentare durchsuchen» `prufung` tippen (klein, ohne Umlaut), Enter. | Eine Trefferliste «1 Treffer für «prufung»», nach Tagen geordnet. Im Kommentar ist «Prüfung» farbig markiert. Davor stehen Uhrzeiten und Dauer. |
| G2 | `ELTERN` suchen. | Der Abschnitt mit «Elterngespräch» erscheint; «Eltern» ist markiert. |
| G3 | `test beta` suchen. | Alle Abschnitte auf dem Projekt Test Beta erscheinen; der Projektname ist markiert. |
| G4 | `zeugnisse eltern` suchen. | Kein Treffer: Beide Wörter kommen vor, aber in verschiedenen Abschnitten. Es müssen alle Suchwörter im selben Abschnitt stehen; die Seite erklärt das in einem Satz. |
| G5 | `zeugnisse` suchen, auf den Treffer klicken. | Die Karte von gestern erscheint. Der gefundene Abschnitt ist farbig hinterlegt und dunkel umrandet. |
| G6 | Im Browser «Zurück» klicken. | Die Trefferliste ist wieder da, mit dem Suchwort im Feld. «Zurück zum Tag» führt zur Tagesansicht. |

### H. Tastenkürzel und Pedal

Diesen Teil konnte ich nicht ausführen. Hier bin ich auf dein Ergebnis besonders angewiesen.

| Nr. | Schritt | Erwartet |
|---|---|---|
| H1 | Oben «Einstellungen» wählen. | Unter den beiden Feldern steht mit grüner Lampe «F13 ist aktiv.» und «Ctrl+Alt+Shift+P ist aktiv.». Auf der Stempeluhr steht unter der grossen Taste «Geht auch mit F13 oder Ctrl+Alt+Shift+P.». |
| H2 | Ein anderes Programm in den Vordergrund holen, zum Beispiel den Editor, und dort `Ctrl+Alt+Shift+P` drücken. | Sofort ein kurzer ansteigender Ton. Unten rechts erscheint für gut zwei Sekunden eine orange Karte mit runden Ecken, dunklem Rand und dunklem Sockel: eine grüne Lampe, «Eingestempelt», darunter Projekt und Uhrzeit. Um die runden Ecken herum ist nichts zu sehen, auch kein grüner oder farbiger Saum. Der Editor bleibt aktiv: Was du weitertippst, landet im Editor. Das Programmfenster zeigt «Ausstempeln». |
| H3 | Nach 10 Sekunden noch einmal `Ctrl+Alt+Shift+P`. | Ein tiefer Ton und eine weisse Karte «Ausgestempelt» mit grauer Lampe und der erfassten Dauer. |
| H4 | Die Tastenkombination zwei Sekunden gedrückt halten. | Es wird nur einmal gestempelt. Stemple danach wieder aus. |
| H5 | In den Einstellungen das zweite Kürzel auf `strg+alt+k` ändern, mit der Tab-Taste das Feld verlassen. | Das Feld zeigt `Ctrl+Alt+K`, darunter «Ctrl+Alt+K ist aktiv.». Das neue Kürzel stempelt, das alte nicht mehr. Achte darauf, dass am Ende ausgestempelt ist. |
| H6 | Ins selbe Feld nur `K` eintragen und das Feld verlassen. | Meldung, dass das Kürzel Ctrl, Alt oder Win als Zusatztaste braucht. Trag danach wieder `Ctrl+Alt+Shift+P` ein. |
| H7 | «Kurze Einblendung» und «Ton» ausschalten, mit dem Kürzel stempeln. | Kein Ton und keine Einblendung. Gestempelt wird trotzdem. Schalte beides wieder ein. |
| H8 | **Mit Pedal:** In der Software des Herstellers dem Pedal die Taste F13 geben. Pedal drücken, während ein anderes Programm im Vordergrund ist. | Wie H2 und H3. Ein gehaltenes Pedal stempelt nur einmal. |
| H9 | PYT im Browser offen lassen, aber einen anderen Tab nach vorne holen (zum Beispiel eine Nachrichtenseite). Mindestens zwei Minuten warten, dann mit Pedal oder Kürzel einstempeln, ohne den PYT-Tab anzuklicken. Danach wieder ausstempeln. | Innert etwa einer Sekunde wechselt das Symbol des PYT-Tabs auf den grünen Handschuh, beim Ausstempeln zurück auf Rot. Gleichzeitig erscheint und verschwindet das Lämpchen in der Taskleiste. |
| H10 | Einen zweiten Tab mit `http://127.0.0.1:16252` öffnen, wieder einen fremden Tab nach vorne holen und stempeln. Dann einen der beiden PYT-Tabs schliessen und noch einmal stempeln. | Beide PYT-Tabs wechseln ihr Symbol gleichzeitig. Auch nach dem Schliessen des einen wechselt der andere sofort. |

Lässt sich F13 in der Pedal-Software nicht wählen, gib dem Pedal eine Kombination wie `Ctrl+Alt+Shift+F12` und trag dieselbe bei «Taste des Pedals» ein.

Legt der Browser einen lange unbenutzten Tab schlafen (Edge nach zwei Stunden, Chrome im Arbeitsspeicher-Sparmodus), wechselt dessen Symbol erst, wenn du ihn öffnest. Dagegen hilft eine Ausnahme für `127.0.0.1`: in Chrome unter *Einstellungen → Leistung → Diese Websites immer aktiv lassen → Hinzufügen*, in Edge unter *Einstellungen → System und Leistung* bei den schlafenden Registerkarten in der Liste der Websites, die nie schlafen sollen.

### I. Pausen: Bewegungspausen und Arbeitsanker

Für I5 bis I11 brauchst du etwa zwanzig Minuten. Das Testprogramm erinnert jede Minute; so musst du nicht lange warten. Stört eine Erinnerung zwischendurch, beantworte sie einfach. Wer 0.3.0 schon geprüft hat, braucht hier nur I2 und I13.

| Nr. | Schritt | Erwartet |
|---|---|---|
| I1 | Oben «Pausen» wählen. | Links die Karte «Heute» mit dem Satz «Heute läuft kein Tagesprogramm. Es erscheinen keine Erinnerungen.». Rechts unter «Tagesprogramme» das Beispiel «Bürotag» mit seinen Angaben. |
| I2 | Ein anderes Programm öffnen, zum Beispiel den Editor mit weissem Hintergrund, und so neben den Browser legen, dass beide sichtbar sind. Im Browser «Erinnerung ausprobieren» klicken, dann sofort im Editor weitertippen. | Drei kurze, ansteigende Töne. Im oberen Drittel des Bildschirms erscheint in der Mitte, über allen Programmen, eine Karte mit runden Ecken, dunklem Rand und dunklem Sockel. Ihr Kopf ist rot; darin zeigt die Uhrfigur mit Sternenzylinder auf dich, daneben steht in heller Schrift «Zeit für eine Bewegungspause». Darunter auf hellem Grund der Text «Steh auf und beweg dich ein paar Minuten.», der Satz «Das ist ein Versuch und zählt nicht mit.» und drei Tasten: «Gemacht» (orange), «In 5 Min. erinnern» und «Auslassen». Die Karte hebt sich klar vom Fenster dahinter ab. Um die runden Ecken ist kein farbiger Saum. Was du tippst, landet weiter im Editor. Im Browser steht oben derselbe Hinweis als Feld mit rotem Streifen, dunklem Rand und der zeigenden Uhrfigur; er bleibt beim Blättern oben stehen. |
| I3 | Mit der Maus über «Gemacht» fahren und klicken. | Die Taste wird beim Überfahren heller und senkt sich beim Klick. Die Karte verschwindet, der Hinweis im Browser innert 2 Sekunden auch. Unter «Bewegungspausen» steht bei «heute gemacht» weiter 0. |
| I4 | «Neues Tagesprogramm» klicken. Name `Test`, «Bewegungspause nach» `1` Minute. Bei «Aktivitäten» zweimal «Aktivität hinzufügen» klicken und in die beiden Felder `Aufstehen und strecken` und `Wasser holen` schreiben. «Arbeitsanker hinzufügen»: eine Uhrzeit, die etwa acht Minuten in der Zukunft liegt, Aufgabe `Mails checken`. «Speichern». | Unter «Tagesprogramme» erscheint «Test» mit den Zeilen «Bewegungspause nach je 1 Min. Arbeitszeit», «Aktivitäten: Aufstehen und strecken, Wasser holen» und «Arbeitsanker: … Mails checken». |
| I5 | Bei «Test» auf «Heute verwenden» klicken. | Die Karte «Test» wird farbig hervorgehoben und trägt «läuft heute». Links steht «Bis zur nächsten Bewegungspause fehlen 1 Min. Arbeitszeit. Dieses Programm erinnert nur, während du eingestempelt bist.». Unter «Feste Zeiten heute» steht der Arbeitsanker. |
| I6 | Einstempeln (mit dem Kürzel oder im Programmfenster, damit «Pausen» offen bleibt) und eine gute Minute warten. | Links steht zuerst «Nächste Bewegungspause nach 1 Min. Arbeitszeit.». Dann erscheinen Erinnerung, Ton und Hinweis im Browser mit «Aufstehen und strecken», diesmal ohne den Satz zum Versuch. Links steht «Eine Erinnerung wartet auf deine Antwort.». |
| I7 | In der Erinnerung «Auslassen» klicken, eine weitere Minute warten, dann «Gemacht» klicken. | Nach «Auslassen» steht bei «heute ausgelassen» 1. Die zweite Erinnerung nennt «Wasser holen». Nach «Gemacht» steht bei «heute gemacht» 1. |
| I8 | «30 Min. Ruhe» klicken und zwei Minuten warten. Dann «Ruhe beenden» klicken. | Während der Ruhe steht links «Ruhe bis …», und es erscheint nichts. Nach «Ruhe beenden» kommt die fällige Erinnerung innert 2 Sekunden. Beantworte sie. |
| I9 | Eingestempelt bleiben, bis die Uhrzeit des Arbeitsankers erreicht ist. Bis dahin kommt etwa jede Minute eine Bewegungspause; beantworte sie. | Eine Erinnerung mit dem Kopf «Arbeitsanker», dem Text «Mails checken» und der Taste «Erledigt». Ist gerade eine Bewegungspause offen, kommt der Anker gleich nach deiner Antwort. Lag die Uhrzeit in der Ruhe von I8, kam er schon dort nach der Bewegungspause; auch das ist richtig. Unter «Feste Zeiten heute» ist die Zeile danach blasser. |
| I10 | Ausstempeln. Bei «Test» auf «Als Standard festlegen» klicken. PYT beenden und neu starten. «Pausen» öffnen. | Die Karte «Test» trägt «Standard» und nach dem Neustart wieder «läuft heute»: Das Standardprogramm läuft von selbst los. |
| I11 | Einstempeln. Bei «Test» auf «Bearbeiten»: «Benachrichtigungspause hinzufügen», von der jetzigen Minute bis drei Minuten später, «Speichern». Eine Erinnerung, die schon offen ist, beantworten. Eingestempelt bleiben. | Links steht «Benachrichtigungspause bis …» mit der Endzeit. Bis dahin erscheint keine Erinnerung. Etwa eine Minute nach dem Ende kommt wieder eine Bewegungspause. |
| I13 | Vor dem Aufräumen: bei «Test» auf «Bearbeiten». Den Griff (sechs Punkte) links von `Wasser holen` mit der Maus packen und über `Aufstehen und strecken` ziehen. Dann beim obersten Feld den Pfeil nach unten klicken. Eine dritte Aktivität hinzufügen und mit dem Papierkorb wieder entfernen. «Speichern». | Beim Ziehen rückt die Zeile an die neue Stelle; der Pfeil stellt die alte Reihenfolge wieder her. Die Karte «Test» zeigt die Aktivitäten in der Reihenfolge, die du zuletzt gesehen hast. |
| I12 | Aufräumen: die offene Erinnerung beantworten, ausstempeln, bei «Test» auf «Löschen» klicken und bestätigen. | «Test» ist weg. Links steht wieder «Heute läuft kein Tagesprogramm. Es erscheinen keine Erinnerungen.», und es kommt auch keine mehr. |

Willst du die Erinnerungen im Alltag nutzen, stell beim «Bürotag» Frequenz, Aktivitäten und Zeiten nach deinem Geschmack ein und leg ihn als Standard fest.

### J. Beenden, Absturz, Ruhezustand

| Nr. | Schritt | Erwartet |
|---|---|---|
| J1 | Einstempeln. Im Programmfenster «Beenden» klicken. | Rückfrage «Die Zeit läuft noch. Beim Beenden wird ausgestempelt.». Nach «OK» schliesst das Fenster. Im Browser erscheint oben ein roter Balken «PYT antwortet nicht.». |
| J2 | PYT gleich wieder starten. | Der rote Balken im alten Tab verschwindet von selbst; zusätzlich öffnet sich ein neuer Tab. Die Adresse ist wieder `127.0.0.1:16252`. Der Abschnitt aus J1 endet zum Zeitpunkt des Beendens. |
| J3 | Einstempeln, eine Minute warten. Dann im Task-Manager (`Ctrl+Shift+Esc`) unter *Details* den Prozess `PYT.exe` beenden. Wer aus dem Quelltext startet, beendet `pythonw.exe` oder `pyw.exe`. PYT neu starten. | Im Browser steht ein Hinweis «PYT wurde beendet, während die Zeit auf … lief». Der Abschnitt endet höchstens 20 Sekunden vor dem Abschuss. «Verstanden» schliesst den Hinweis. |
| J4 | Einstempeln. Den Computer für mindestens fünf Minuten in den Ruhezustand schicken (Deckel zu oder *Energie sparen*), dann aufwecken. | Innert einer halben Minute steht im Browser «Von … bis … war der Computer im Ruhezustand, die Zeit lief aber weiter». «Als Pause abziehen» teilt den Abschnitt: Der erste Teil endet beim Einschlafen, der zweite beginnt beim Aufwachen. Stemple danach aus. |
| J5 | Einstempeln. In den Einstellungen ganz unten «PYT beenden» klicken und bestätigen. | Das Programmfenster schliesst sich, im Browser erscheint der rote Balken. Starte PYT wieder: Der Abschnitt ist gespeichert und endet zum Zeitpunkt des Beendens. |

### K. Daten

| Nr. | Schritt | Erwartet |
|---|---|---|
| K1 | «Einstellungen» → Abschnitt «Daten» → «Ordner öffnen». | Der Explorer zeigt `C:\Users\<dein Name>\PYT-Daten` mit `config.json`, `projects.json`, `employers.json`, `health.json`, `state.json`, `pyt.log` und den Ordnern `entries`, `pauses`, `breaks` und `backups`. |
| K2 | Im Ordner `entries` die Datei des laufenden Monats (zum Beispiel `2026-12.json`) in VS Code öffnen. Bei einem Abschnitt den Text hinter `"comment"` ändern und speichern. Im Browser die Seite neu laden (`F5`). | Die Datei ist ohne Vorkenntnisse lesbar. Die Karte zeigt den geänderten Kommentar. |
| K3 | In den Einstellungen «Jetzt sichern» klicken. | Meldung «Sicherung pyt-sicherung-… angelegt». Die ZIP-Datei liegt im Unterordner `backups` des Datenordners. Von selbst legt PYT dort einmal am Tag eine Sicherung an. |

### L. Kontrolle: nichts geht nach aussen

| Nr. | Schritt | Erwartet |
|---|---|---|
| L1 | Im Browser `F12` drücken, den Reiter *Netzwerk* wählen, die Seite mit `F5` neu laden. Ein paar Zeilen der Liste anklicken. | Bei jeder Zeile beginnt die Adresse mit `http://127.0.0.1:16252/`, auch bei den Schriften und beim Logo. Eine andere Adresse kommt nicht vor. |
| L2 | WLAN ausschalten und stempeln. | PYT funktioniert unverändert. |

### M. Tragbare Fassung, eigener Datenordner und sehr langer Abschnitt

Dieser Teil braucht leere Daten. Die tragbare Fassung bringt einen eigenen Datenordner mit; deine bisherigen Testdaten bleiben unberührt.

| Nr. | Schritt | Erwartet |
|---|---|---|
| M1 **neu** | Das installierte PYT beenden. `PYT-1.0.0b2-windows-portable.zip` aus dem Ordner `dist` entpacken, zum Beispiel auf den Desktop. Im entpackten Ordner `PYT` die Datei `PYT.exe` doppelklicken. | PYT startet ohne Einrichtung. Die Stempeluhr ist leer: keine Projekte, keine Abschnitte. Unter «Einstellungen» → «Daten» steht der Pfad `…\PYT\data`. Im Ordner `data` liegt `README.txt` mit einem Hinweis auf Deutsch und Englisch. |
| M2 | In den Einstellungen «Nachfragen, wenn ein Abschnitt länger läuft als» auf `1` stellen und das Feld verlassen. Auf der Stempeluhr einstempeln. In der laufenden Zeile auf den Stift klicken, «Seit» um zwei Stunden zurückstellen, «Speichern». | Das Zählwerk zeigt gut zwei Stunden. Über der Stempeluhr steht der Hinweis «Die Zeit läuft seit …, also seit über 1 Std. Hast du vergessen auszustempeln?». |
| M3 | Im Hinweis «Ausstempeln und Ende korrigieren» klicken. | PYT stempelt aus, der Hinweis verschwindet, und der Dialog «Abschnitt ändern» öffnet sich. Dort lässt sich das Ende richtigstellen. |
| M4 | Die tragbare Fassung beenden und den entpackten Ordner löschen. Das installierte PYT starten. | Die Daten aus den Abschnitten B bis L sind wieder da. |

Wer aus dem Quelltext startet, legt für M1 stattdessen neben `PYT.pyw` einen leeren Ordner namens `data` an und löscht ihn in M4 wieder.

### O. Sprache (neu)

Mit dem installierten PYT und deinen Testdaten. Am Schluss steht alles wieder auf Deutsch.

| Nr. | Schritt | Erwartet |
|---|---|---|
| O1 **neu** | *Einstellungen* öffnen und zum Abschnitt «Verhalten» gehen. | Zuoberst das Feld «Sprache (Language)». Es zeigt «Deutsch» oder «Automatisch (Sprache des Computers)»; beides ist richtig. Zur Wahl stehen «Automatisch (Sprache des Computers)», «Deutsch» und «English». |
| O2 **neu** | Einstempeln. Dann im Feld «English» wählen. | Die Seite lädt neu und ist englisch: oben «Punch, Entries, Report, Projects, Breaks, Settings». Du bist weiterhin in den Einstellungen, das Feld heisst jetzt «Language (Sprache)». Die Zeit läuft weiter. |
| O3 **neu** | Das Programmfenster ansehen. | Es ist ohne Neustart englisch: «Punch out», darunter «Open in browser» und «Quit», der Zustand «Running on “…” since …». Das Fenster ist gleich breit wie vorher, nichts ist abgeschnitten. |
| O4 **neu** | Mit dem Pedal oder dem Tastenkürzel aus- und wieder einstempeln. | Die Einblendungen heissen «Punched out» mit «… recorded» und «Punched in» mit «“…” since …». |
| O5 **neu** | Im Browser «Breaks» öffnen und «Try a reminder» klicken. | Die Erinnerung über allen Fenstern: «Time for a movement break» mit «Done», «Remind me in 5 min» und «Skip». Dieselbe Meldung steht englisch im Browser. Mit «Skip» schliessen. |
| O6 **neu** | «Report» öffnen, «Save as a CSV file» klicken und die Datei mit einem Doppelklick in Excel öffnen. | Jede Angabe steht in einer eigenen Spalte. Die erste Zeile heisst «Date, Start, End, Duration, Minutes, Project, Comment, Employer». Umlaute in Projektnamen und Kommentaren stimmen. |
| O7 **neu** | «Entries» öffnen. | Die Überschrift nennt den Tag englisch, zum Beispiel «Tuesday, 8 December 2026» oder «Tuesday, December 8, 2026», je nach Sprache deines Browsers. Uhrzeiten stehen im 24-Stunden-Format. |
| O8 **neu** | PYT in einem zweiten Tab öffnen. Im ersten Tab unter «Settings» die Sprache auf «Deutsch» stellen. | Der erste Tab lädt deutsch neu. Der zweite Tab folgt innert weniger Sekunden von selbst, ebenso das Programmfenster. |
| O9 **neu** | Die Sprache auf «Automatisch (Sprache des Computers)» stellen. | PYT bleibt deutsch, weil dein Windows deutsch ist. |
| O10 **neu** | «Auswertung» → «Als CSV-Datei speichern», die Datei in Excel öffnen. | Wie in O6, aber mit deutschen Spaltentiteln «Datum, Start, Ende, Dauer, Minuten, Projekt, Kommentar, Arbeitgeber». |
| O11 **neu** | Nur wenn du magst: `Win+R` drücken und den Pfad der Setup-Datei eingeben, gefolgt von einem Leerzeichen und `/LANGUAGE=en`, zum Beispiel `"%USERPROFILE%\Downloads\PYT-Setup-1.0.0b2.exe" /LANGUAGE=en`. | Der Installer erscheint englisch: «Set up PYT». Mit «Cancel» und «Yes» abbrechen; an der Installation ändert sich nichts. |

## 6. Nach dem Test: leer beginnen

Willst du nach dem Test mit leeren Daten anfangen, beende PYT und lösch den Ordner `C:\Users\<dein Name>\PYT-Daten`. Beim nächsten Start legt PYT ihn neu an, samt dem Beispielprogramm «Bürotag».

## 7. Was die Beta bewusst noch nicht kann

- ein Soll pro Woche oder ein Soll, das je nach Wochentag anders ist
- eine Pause von Hand nachtragen (Art ändern und löschen geht in der Auswertung)
- Fokusblöcke für vertieftes Arbeiten
- Leerlauf und Bildschirmsperre erkennen (der Ruhezustand wird erkannt)
- das Pedal als Gerät erkennen; im Moment zählt die Taste, die es sendet
- ein Tagesprogramm nur an bestimmten Wochentagen
- andere Sprachen als Deutsch und Englisch
- eine signierte Setup-Datei; ohne Signatur warnt Windows beim ersten Start
- sich selbst aktualisieren: Eine neue Version richtest du mit ihrer Setup-Datei über die alte ein

## 8. Wenn etwas nicht klappt

**Das Programmfenster sieht falsch aus** (verschobene Schrift, fehlende Tasten, unscharf) oder erscheint schlicht, mit gewöhnlichen grauen Knöpfen:

1. Mach ein Bildschirmfoto (`Win+Shift+S`).
2. Schick es mir zusammen mit der Datei `pyt.log` aus dem Datenordner und der Angabe, welche Skalierung unter *Einstellungen → System → Bildschirm* eingestellt ist.
3. Bis zur Korrektur kannst du PYT mit dem schlichten Fenster benutzen: Rechtsklick auf die Verknüpfung → *Eigenschaften*, im Feld «Ziel» hinter dem letzten Anführungszeichen ein Leerzeichen und `--plain-window` anfügen.

**Etwas anderes klappt nicht:**

1. Notier die Nummer des Schritts und was du gesehen hast.
2. Schick mir in einer einzigen Nachricht:
   - die Nummern der Schritte, die anders waren, und was du gesehen hast
   - die Datei `pyt.log` aus dem Datenordner (`C:\Users\<dein Name>\PYT-Daten`)
   - bei Darstellungsfehlern ein Bildschirmfoto
   - beim Bau: den Text aus dem Konsolenfenster

Wer aus dem Quelltext startet, bekommt mit `PYT-Diagnose.bat` zusätzlich ein Konsolenfenster, das mitschreibt, was PYT tut. Startet PYT gar nicht, genügt der Text daraus. Er beginnt mit der Python-Version.
