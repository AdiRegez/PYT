# Changelog / Änderungen

What changed from version to version, newest first. Each entry is given in English and in German.

Was sich von Version zu Version geändert hat, das Neueste zuerst. Jeder Eintrag steht auf Englisch und auf Deutsch.

## 1.0.0 Beta 2 (`1.0.0b2`) – 2026-12-08

### English

**New**

- PYT speaks English. The web page, the program window, the pop-ups, the reminders and the error messages are available in English and German.
- The language follows the computer: German where Windows is set to German, English everywhere else. Under *Settings → Behavior → Language* you choose it yourself. The change applies at once, in every open tab and in the program window, without a restart.
- The installer and the uninstaller speak English and German and follow the display language of Windows. `/LANGUAGE=en` or `/LANGUAGE=de` sets the language for a silent setup.
- Dates follow the language. English uses the notation of the English that is set in the browser (for example 11/27/2026 or 27/11/2026).
- Templates for bug reports and wishes, a security policy and a sponsor button for the project on GitHub.

**Changed**

- The CSV export separates the columns with the list separator from the Windows regional settings, the character Excel expects (a comma in the USA and the UK, a semicolon in Switzerland and Germany). Until now it was always a semicolon, which put every row into a single column on computers with US settings.
- The portable edition is now called `PYT-…-windows-portable.zip` (before: `…-tragbar.zip`). The note inside is in both languages.
- The overview of third-party licenses (`LIZENZEN-DRITTER.txt`) is in German and English.

**Fixed**

- Installer: the last page cut off the sentence about where the times are stored.
- Uninstaller: the first page cut off its text after two lines, and the last page showed a standard text instead of the note that your times are kept.

### Deutsch

**Neu**

- PYT spricht Englisch. Die Seite im Browser, das Programmfenster, die Einblendungen, die Erinnerungen und die Fehlermeldungen gibt es auf Deutsch und Englisch.
- Die Sprache richtet sich nach dem Computer: Deutsch, wo Windows auf Deutsch eingestellt ist, sonst Englisch. Unter *Einstellungen → Verhalten → Sprache* wählst du sie selbst. Der Wechsel gilt sofort, in jedem offenen Tab und im Programmfenster, ohne Neustart.
- Installer und Deinstaller sprechen Deutsch und Englisch und richten sich nach der Anzeigesprache von Windows. `/LANGUAGE=de` oder `/LANGUAGE=en` legt die Sprache für die stille Einrichtung fest.
- Das Datum richtet sich nach der Sprache. Englisch nimmt die Schreibweise des Englischen, das im Browser eingestellt ist.
- Vorlagen für Fehlermeldungen und Wünsche, Hinweise zu Sicherheitslücken und ein Sponsor-Knopf für das Projekt auf GitHub.

**Geändert**

- Der CSV-Export trennt die Spalten mit dem Listentrennzeichen aus den Regionseinstellungen von Windows, also mit dem Zeichen, das Excel erwartet (Strichpunkt in der Schweiz und in Deutschland, Komma in den USA). Bisher war es immer der Strichpunkt; auf Computern mit amerikanischen Einstellungen landete damit jede Zeile in einer einzigen Spalte.
- Die tragbare Fassung heisst neu `PYT-…-windows-portable.zip` (bisher `…-tragbar.zip`). Der Hinweis darin steht in beiden Sprachen.
- Die Übersicht der Lizenzen Dritter (`LIZENZEN-DRITTER.txt`) steht auf Deutsch und Englisch.

**Behoben**

- Installer: Die letzte Seite schnitt den Satz ab, wo die Zeiten gespeichert werden.
- Deinstaller: Die erste Seite schnitt ihren Text nach zwei Zeilen ab, und die letzte zeigte einen Standardtext statt des Hinweises, dass deine Zeiten bleiben.

## 1.0.0 Beta 1 (`1.0.0b1`) – 2026-12-07

### English

First beta, in German only.

- Punching with a click, a keyboard shortcut or a USB pedal, on projects, with comments.
- Entries can be added, changed, deleted and searched. Times entered by hand are stamped red.
- Employers with a daily target, breaks with one click on a symbol, a report with filters and a CSV export.
- Day plans with reminders to take movement breaks and work anchors at fixed times.
- A program window that shows in the taskbar whether the time is running. The favicon in the browser tab changes at once, even in a background tab.
- Setup file and portable edition for Windows, built and checked on GitHub with every change.

Versions 0.1 to 0.4 were development versions and were not published.

### Deutsch

Erste Beta, nur auf Deutsch.

- Stempeln mit einem Klick, einem Tastenkürzel oder einem USB-Pedal, auf Projekte, mit Kommentaren.
- Abschnitte lassen sich nachtragen, ändern, löschen und durchsuchen. Von Hand eingetragene Zeiten sind rot gestempelt.
- Arbeitgeber mit Tagessoll, Pausen mit einem Klick auf ein Symbol, eine Auswertung mit Filtern und ein CSV-Export.
- Tagesprogramme mit Erinnerungen an Bewegungspausen und Arbeitsankern zu festen Uhrzeiten.
- Ein Programmfenster, das in der Taskleiste zeigt, ob die Zeit läuft. Das Favicon im Browser-Tab wechselt sofort, auch in einem Tab im Hintergrund.
- Setup-Datei und tragbare Fassung für Windows, bei jeder Änderung auf GitHub gebaut und geprüft.

Die Versionen 0.1 bis 0.4 waren Entwicklungsstände und wurden nicht veröffentlicht.
