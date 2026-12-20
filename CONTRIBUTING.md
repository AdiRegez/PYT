# Contributing / Mitmachen

## English

PYT is a spare-time project by one person. Reports, ideas and corrections are welcome, in English or German. Answers come when there is time, and without guarantee.

### Reporting a bug

Use the form under [Issues → New issue](https://github.com/AdiRegez/PYT/issues/new/choose). A report can be acted on when it says:

- the PYT version (*Settings → About PYT*),
- how you run PYT (setup file, portable edition or from source) and on which Windows and browser,
- the steps that lead to the problem, and what you expected instead.

If PYT does not start, `PYT-Diagnose.bat` (from source) shows the reason. The log `pyt.log` is in the data folder (*Settings → Data → Open folder*). It contains project names; look through it before you post lines from it.

Security problems do not belong in a public issue. See [SECURITY.md](SECURITY.md).

### Wishes

PYT stays small on purpose. Three things are fixed:

- **No internet.** PYT sends nothing and loads nothing. Wishes that need a server, an account or a cloud do not fit.
- **No additional packages.** The program runs with Python's standard library alone.
- **Your data in readable files** on your own computer.

### Correcting or adding a language

All visible texts are in `web/lang/<code>.json`; the program window and the web page use the same file.

- A better wording: change the text in `web/lang/en.json` (or `de.json`) and open a pull request, or simply describe it in an issue.
- A new language: copy `web/lang/en.json` to `web/lang/<code>.json`, translate the texts on the right-hand side, and leave the words in braces such as `{project}` as they are. Then add the code to `LANGUAGES` in `pyt/i18n.py` and a text `settings.language_<code>` with the language's own name to every language file. The tests check that no text is missing and that the placeholders match. Which language the setting “Automatic” picks is decided by `system_language()` in the same file; so far it knows German and English.

### Changing code

- Python 3.11 or newer, no additional packages. The comments in the code are in German; English comments are fine in new code.
- Run the tests before a pull request: `py -m unittest discover -s tests -t .` (or double-click `Tests-ausfuehren.bat`). The last line has to say `OK`.
- GitHub then builds and checks the Windows edition by itself.
- By contributing you agree that your contribution is published under the licences of the project: code under the MIT license, documentation and images under CC BY 4.0 (see `NOTICE.md`).

## Deutsch

PYT ist das Freizeitprojekt einer einzelnen Person. Meldungen, Ideen und Korrekturen sind willkommen, auf Deutsch oder Englisch. Antworten kommen, wenn Zeit ist, und ohne Gewähr.

### Einen Fehler melden

Nimm das Formular unter [Issues → New issue](https://github.com/AdiRegez/PYT/issues/new/choose). Eine Meldung lässt sich bearbeiten, wenn darin steht:

- die PYT-Version (*Einstellungen → Über PYT*),
- wie du PYT benutzt (Setup-Datei, tragbare Fassung oder aus dem Quelltext) und unter welchem Windows und Browser,
- die Schritte, die zum Fehler führen, und was du stattdessen erwartet hast.

Startet PYT nicht, zeigt `PYT-Diagnose.bat` (aus dem Quelltext) den Grund. Das Protokoll `pyt.log` liegt im Datenordner (*Einstellungen → Daten → Ordner öffnen*). Es enthält Projektnamen; sieh es durch, bevor du Zeilen daraus veröffentlichst.

Sicherheitslücken gehören nicht in ein öffentliches Issue. Siehe [SECURITY.md](SECURITY.md).

### Wünsche

PYT bleibt bewusst klein. Drei Dinge stehen fest:

- **Kein Internet.** PYT sendet nichts und lädt nichts. Wünsche, die einen Server, ein Konto oder eine Cloud brauchen, passen nicht dazu.
- **Keine zusätzlichen Pakete.** Das Programm läuft allein mit der Standardbibliothek von Python.
- **Deine Daten in lesbaren Dateien** auf dem eigenen Computer.

### Eine Sprache verbessern oder beisteuern

Alle sichtbaren Texte stehen in `web/lang/<kürzel>.json`; Programmfenster und Seite benutzen dieselbe Datei.

- Eine bessere Formulierung: den Text in `web/lang/de.json` (oder `en.json`) ändern und einen Pull Request öffnen, oder sie einfach in einem Issue beschreiben.
- Eine neue Sprache: `web/lang/en.json` nach `web/lang/<kürzel>.json` kopieren, die Texte auf der rechten Seite übersetzen und die Wörter in geschweiften Klammern wie `{project}` stehen lassen. Danach das Kürzel in `LANGUAGES` in `pyt/i18n.py` eintragen und in jede Sprachdatei einen Text `settings.language_<kürzel>` mit dem Namen der Sprache in der Sprache selbst. Die Tests prüfen, dass kein Text fehlt und die Platzhalter übereinstimmen. Welche Sprache die Einstellung «Automatisch» wählt, entscheidet `system_language()` in derselben Datei; bisher kennt sie Deutsch und Englisch.

### Code ändern

- Python 3.11 oder neuer, keine zusätzlichen Pakete. Die Kommentare im Code sind deutsch; in neuem Code sind englische Kommentare in Ordnung.
- Vor einem Pull Request die Tests laufen lassen: `py -m unittest discover -s tests -t .` (oder `Tests-ausfuehren.bat` doppelklicken). Am Ende muss `OK` stehen.
- GitHub baut und prüft danach die Windows-Fassung von selbst.
- Mit einem Beitrag bist du einverstanden, dass er unter den Lizenzen des Projekts veröffentlicht wird: Code unter der MIT-Lizenz, Dokumentation und Bilder unter CC BY 4.0 (siehe `NOTICE.md`).
