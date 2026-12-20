# Changelog / Änderungen

What changed from version to version, newest first. Each entry is given in English and in German.

Was sich von Version zu Version geändert hat, das Neueste zuerst. Jeder Eintrag steht auf Englisch und auf Deutsch.

## 1.0.0 Beta 3 (`1.0.0b3`) – 2026-12-14

### English

**New**

- PYT has a website: [punchyourtime.com](https://punchyourtime.com/en/). The footer of every page and *Settings → About PYT* link to the website, to its legal notice and to its privacy page, in the language of the interface. The links only open in your browser when you click them; PYT itself still fetches nothing. The address is written in one place only (`pyt/links.py`), and a test guards that.
- The installer records the website with PYT's entry under “Apps”.
- Security problems can also be reported to contact@punchyourtime.com (`SECURITY.md`).

**Changed**

- *Settings*: the section is now called “Keyboard shortcut and pedal”. The keyboard shortcut (`Ctrl+Alt+Shift+P`) comes first, and the pedal is marked as optional.
- The hint below the punch button names the keyboard shortcut first and the pedal second. On the orange of the running clock it is darker and easier to read.
- The pencil symbols for “edit” and “by hand” are redrawn.
- README: the three ways of punching (click, keyboard shortcut, pedal) are described side by side. A pedal that cannot send F13 simply sends the keyboard shortcut `Ctrl+Alt+Shift+P`.
- Licences: the program code stays under the MIT license. Documentation and images are now under CC BY 4.0. The name and the logo, the clock character, are under neither licence; a modified version needs a name and a logo of its own. `NOTICE.md` sets out which licence applies to which part, and *Settings → About PYT* says it too.

**Fixed**

- Installing again without autostart, or uninstalling, now reliably removes PYT's shortcuts, even if Windows briefly holds one open (for example while a virus scanner checks it). Before, the autostart entry could stay behind.

### Deutsch

**Neu**

- PYT hat eine Webseite: [punchyourtime.com](https://punchyourtime.com/). Die Fusszeile jeder Seite und *Einstellungen → Über PYT* verweisen auf die Webseite, auf ihr Impressum und auf ihre Datenschutz-Seite, in der Sprache der Oberfläche. Die Verweise öffnen sich erst im Browser, wenn du sie anklickst; PYT selbst ruft weiterhin nichts ab. Die Adresse steht an einer einzigen Stelle (`pyt/links.py`); ein Test wacht darüber.
- Der Installer hält die Webseite beim Eintrag von PYT unter «Apps» fest.
- Sicherheitslücken lassen sich auch an contact@punchyourtime.com melden (`SECURITY.md`).

**Geändert**

- *Einstellungen*: Der Abschnitt heisst neu «Tastenkürzel und Pedal». Das Tastenkürzel (`Ctrl+Alt+Shift+P`) steht zuerst, das Pedal ist als freiwillig bezeichnet.
- Der Hinweis unter der Stempeltaste nennt zuerst das Tastenkürzel, dann das Pedal. Auf dem Orange der laufenden Uhr ist er dunkler und besser lesbar.
- Die Stift-Symbole für «Ändern» und «von Hand» sind neu gezeichnet.
- README: Die drei Wege zu stempeln (Klick, Tastenkürzel, Pedal) stehen gleichwertig nebeneinander. Ein Pedal, das kein F13 senden kann, sendet einfach das Tastenkürzel `Ctrl+Alt+Shift+P`.
- Lizenzen: Der Programmcode bleibt unter der MIT-Lizenz. Dokumentation und Bilder stehen neu unter CC BY 4.0. Der Name und das Logo, die Uhrfigur, stehen unter keiner der beiden Lizenzen; eine veränderte Fassung braucht einen eigenen Namen und ein eigenes Logo. Welche Lizenz für welchen Teil gilt, steht in `NOTICE.md`, kurz auch unter *Einstellungen → Über PYT*.

**Behoben**

- Eine erneute Einrichtung ohne Autostart und die Deinstallation entfernen die Verknüpfungen von PYT jetzt zuverlässig, auch wenn Windows eine davon kurz offen hält (etwa während ein Virenscanner sie prüft). Bisher konnte der Autostart-Eintrag zurückbleiben.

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
