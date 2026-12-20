<img src="docs/logo.svg" alt="PYT – Punch Your Time" width="340">

# PYT – Punch Your Time

**English** · [Deutsch](README.de.md)

PYT is a punch clock for your own computer. You punch in and out with a click, a keyboard shortcut or a USB foot pedal, on projects if you like, and you can note what you did. PYT also reminds you to take movement breaks and of fixed tasks during the day.

Version 1.0.0 Beta 3 (`1.0.0b3`) speaks English and German. What changes from version to version is listed in [CHANGELOG.md](CHANGELOG.md).

Website: [punchyourtime.com](https://punchyourtime.com/en/)

![The punch clock in the browser](docs/en/punch-clock.png)

## What PYT does

- **Punch with one click.** One big key punches in and out. Every project has a key of its own; a click on it switches the clock to that project.
- **Keyboard shortcut or pedal** (Windows). `Ctrl+Alt+Shift+P` punches even while another program is in the foreground; you can choose another shortcut. A USB foot pedal does the same if you care to connect one.
- **Comments.** For every entry you can note what you did, right away or later. You don't have to.
- **Search.** Under “Entries” you search all comments and project names and jump from a result to its day.
- **Corrections.** Entries can be added, changed and deleted. Times you enter or change by hand are stamped red; times stamped by the clock are black.
- **Employers and daily targets.** A project can belong to an employer. For each employer you set how many hours and minutes you have to work for them per day. When the target is reached, PYT lets you know.
- **Breaks with one click.** Six symbols (coffee, meal, cigarette, toilet, phone, other) punch you out and remember what for. When you punch back in, PYT records how long the break lasted.
- **Report.** Totals per day, project and employer, plus breaks and movement breaks, for any period. Each section can be shown or hidden. There is a CSV export for Excel.
- **Movement breaks and work anchors.** A day plan reminds you at intervals to take a movement break and, at fixed times, of a task such as “Check mail”.
- **Catches a forgotten punch-out.** PYT notices when the computer was asleep or the program was not closed properly, and asks.
- **English and German.** PYT uses your computer's language. Under *Settings → Behavior → Language* you choose it yourself; the page, the program window and the notifications switch at once.

## Your data stays with you

- All data is stored as readable JSON files on your computer.
- PYT sends nothing, downloads nothing and does not look for updates.
- The footer and “About PYT” show three links to the PYT website (website, legal notice, privacy). They only open in your browser when you click them; PYT itself never fetches them.
- The web interface comes from a small server that can only be reached on this computer (address `127.0.0.1`). Other devices on the network do not see it.
- Fonts, images and logo are in the program folder. The page loads nothing from the internet.
- Automated tests guard these promises (`tests/test_web.py`, `tests/test_links.py`).

## Install

There are two ways. Both use the same data folder; you can switch at any time.

### With the setup file (Windows, no Python needed)

The files are on the [Releases](https://github.com/AdiRegez/PYT/releases) page.

`PYT-Setup-1.0.0b3.exe` sets up PYT for your user account. It needs no administrator rights. The installer creates a Start menu entry and, if you wish, a desktop shortcut and an autostart at sign-in. It speaks English and German and follows the display language of Windows. PYT can be removed again under *Settings → Apps*; your times are kept.

There is also `PYT-1.0.0b3-windows-portable.zip`: unpack it and start `PYT.exe`, for example from a USB stick. This portable edition stores the times in the folder `data` next to `PYT.exe`.

You can also build both files from the source yourself, see [Building the Windows edition](#building-the-windows-edition).

The setup file is not signed. That is why Windows shows “Windows protected your PC” at the first start. *More info* → *Run anyway* continues. For the same reason an antivirus program may speak up.

### From source (with Python)

Requirements:

- Windows 10 or 11. PYT also runs on Linux, there without keyboard shortcut and pedal. macOS is untested.
- Python 3.11 or newer, from [python.org](https://www.python.org/downloads/) or the Microsoft Store. No additional packages are needed.
- A current browser (Edge, Chrome or Firefox).

To start:

1. Unpack the folder `PYT` anywhere you like.
2. Double-click `PYT-starten.bat`. A double-click on `PYT.pyw` works too.

On Linux you start with `python3 PYT.pyw`. If PYT does not start, `PYT-Diagnose.bat` shows the reason in a console window.

## The program window

![The program window: punched out and while the time is running](docs/en/program-window.png)

After the start a small program window appears, and the browser opens the punch clock. As long as the program window is open, the page in the browser, the keyboard shortcut, the pedal and the reminders work. You may close the browser; the time keeps running.

In the program window you punch with the big key, also with the space bar or the Enter key. While the time is running, the panel is orange and the key stays latched. You quit PYT with “Quit”. If the time is still running, PYT punches you out.

The window follows the Windows setting for light or dark apps.

Like the favicon in the browser, PYT's icon shows whether the time is running: when you punch in, Windows puts a small green lamp at the bottom right of the taskbar button, and the window itself gets the green glove (title bar, Alt+Tab). The lamp is the way Windows provides for showing a state; Windows 11 and pinned programs often do not pick up a changed window icon in the taskbar.

Favicon and title in the browser tab change at once, even when the tab is in the background: PYT announces every change over an open connection (`/api/events`), and browsers do not slow such messages down in background tabs. If several PYT tabs are open, only one holds the connection and passes the messages on to the others. If Edge or Chrome puts a long-unused tab to sleep, the icon only changes when you open the tab; an exception for `127.0.0.1` helps (Chrome: *Settings → Performance → Always keep these sites active*; Edge: *Settings → System and performance*, the list of sites that should never be put to sleep).

Start options (after `PYT.exe` or `PYT.pyw`):

| Option | Effect |
|---|---|
| `--no-browser` | do not open the browser at start |
| `--minimized` | start with the program window minimized |
| `--plain-window` | show the program window in plain form, made of ordinary buttons |
| `--data FOLDER` | use a different data folder |
| `--port NUMBER` | use a different port for the page |
| `--quit` | quit a running PYT; it punches you out |
| `--no-window` | start without the program window (quit in the browser or with Ctrl+C) |

The plain window also appears by itself if the drawn one cannot be built on a computer. The reason is then in `pyt.log`.

If PYT should start at every sign-in, tick that in the installer. Without the installer, put a shortcut to `PYT-starten.bat` into the startup folder; you open it with `Win+R` and `shell:startup`.

## Keyboard shortcut and pedal

You can punch in three ways: with a click in the browser or in the program window, with a keyboard shortcut or with a foot pedal. The last two work in every program (on Windows only).

**Keyboard shortcut.** `Ctrl+Alt+Shift+P` punches in and out, whichever program is in the foreground. Under *Settings → Keyboard shortcut and pedal* you can enter another combination; there you also see whether Windows accepted the shortcut.

**Pedal (optional).** A USB foot pedal shows up on the computer as a keyboard and sends a single key.

1. Use the pedal manufacturer's software to make the pedal send the key **F13**. Ordinary keyboards do not have this key.
2. In PYT, *Settings → Keyboard shortcut and pedal* already says F13 under “Key of the pedal”. There you also see whether the key could be registered.

If F13 cannot be set on the pedal, have it send the keyboard shortcut `Ctrl+Alt+Shift+P`. PYT already knows it; you don't have to enter anything else.

After the shortcut or the pedal, PYT briefly shows at the bottom right what happened. The card is orange when the time is now running, and light after punching out. The same pop-up announces a daily target that has been reached.

![The pop-up after punching in and after punching out](docs/en/toast.png)

Windows only tells PYT about the registered keys. PYT never learns what else you type.

## Employers and daily targets

Under “Projects” you create employers and give each a daily target in hours and minutes (0 and 0 means: no target). In the list of projects you choose the employer for each project; an employer can have several projects. “General”, the time without a project, is listed there too and can be assigned to an employer.

![The notice “Daily target reached”](docs/en/daily-target.png)

For every employer with a target the punch clock shows a bar: worked of target. When today's target is reached, the notice “Daily target reached!” appears once a day with the dancing clock character, plus a pop-up and a sound. The notice comes when you punch out, or within half a minute while the clock is running.

## Recording breaks

The punch clock and the “Breaks” view show six symbols: coffee break, meal break, cigarette break, toilet break, phone break and other break. A click punches you out and remembers the kind. When you punch back in, PYT records the break with start, end and kind. Ordinary punching out, with the pedal for instance, starts an “other break”; while it lasts, a click on another symbol changes the kind.

Three rules keep the list clean: breaks shorter than a minute do not count. If you only punch back in on another day, you had finished for the day and it was not a break. And switching from one project to another is not a break.

## Movement breaks and work anchors

![The “Breaks” view](docs/en/breaks.png)

Under “Breaks” you set up day plans. Every activity has its own field there; you change the order by dragging the handle or with the arrows. A day plan defines:

- **Frequency.** After how many minutes PYT reminds you to take a movement break.
- **Activities.** What you should do then, for example “Stand up and do 10 jumping jacks”. PYT suggests the activities in turn.
- **Quiet times.** Times during which nothing appears, over lunch for example.
- **Fixed work anchors.** Times at which PYT reminds you of a fixed task, for example “Check mail”. If you only read mail at fixed times, you do not have to keep checking.

You can create several day plans. One of them can be the default; it starts by itself every time PYT starts. For a single day you pick a different one or none. At the first start PYT creates the example “Office day”. It only runs once you choose it.

**How it counts.** By default a plan only reminds you while you are punched in, and it counts the punched working time. If you are punched out for at least three minutes, you have taken a break; the count then starts over. The same applies after a quiet time and after the computer was asleep. By default the work anchors, too, only appear while the time is running. Alternatively a plan follows the clock, regardless of punching.

**How PYT reminds you.** A reminder appears as a card above all other programs, also in the browser and with a sound. The card has a red head from which the clock character in a top hat points at you, a dark border, and sits on a dark base; that makes it stand out from light and dark windows alike. It does not take the focus away from the program you are typing in. You answer with “Done”, “Remind me in 5 min” or “Skip”. For a meeting you mute the reminders for a while under “Breaks”; reminders that fall due come afterwards.

![The reminder to take a movement break](docs/en/reminder.png)

A movement break does not interrupt time tracking. Short breaks are part of working time.

## Search

![The search in the entries](docs/en/search.png)

The search field under “Entries” searches the comments and project names of all entries. Upper and lower case, umlauts and accents make no difference; with several words, all of them have to occur in the same entry. A click on a result shows the day with the entry highlighted.

## Report

![The report](docs/en/report.png)

For a week, a month or a period of your own the report shows the total and below it five sections: projects, employers (with the daily target and the number of days on which it was reached), days, breaks by kind and movement breaks. With the buttons after “Show” you show or hide each section; PYT remembers the choice. The “Employer” selection limits total, projects and days to one employer. Under “Show and edit the breaks” you correct the kind of a break or delete it. “Save as a CSV file” writes all entries of the period into a file that Excel opens; the last column names the employer. On Windows PYT separates the columns with the list separator from the regional settings (a comma in the USA and the UK, a semicolon in Switzerland and Germany): Excel goes by the same character.

Dates follow the language: German uses the Swiss notation (27.11.2026). English uses the notation of the English that is set in your browser, British notation otherwise. Times are always shown in the 24-hour format.

## Where the data is

On Windows in the folder `PYT-Daten` (“PYT data”) in your user folder, that is `C:\Users\<name>\PYT-Daten`. In PYT, *Settings → Data → Open folder* takes you there.

The place is chosen on purpose. It is outside the folders that OneDrive usually copies to the cloud (Documents, Desktop, Pictures). And it survives when PYT or Python is reinstalled, updated or removed.

| File | Contents |
|---|---|
| `entries/YYYY-MM.json` | finished entries, one file per month |
| `projects.json` | projects |
| `employers.json` | employers with their daily target, plus the employer of “General” |
| `pauses/YYYY-MM.json` | breaks with start, end and kind, one file per month |
| `health.json` | day plans for movement breaks and work anchors |
| `breaks/YYYY-MM.json` | answered reminders (done or skipped) |
| `state.json` | the running entry, the running break and open notices |
| `config.json` | settings |
| `backups/` | a daily backup as a ZIP file; the last 30 are kept |
| `pyt.log` | log for troubleshooting |

If there is a folder `data` next to `PYT.pyw` or `PYT.exe`, PYT uses that one (handy for a USB stick). The file `.gitignore` excludes it so that no time data ends up in a repository.

To restore a backup, quit PYT and unpack the contents of the ZIP file into the data folder.

## Building the Windows edition

The setup file and the portable edition are built from this folder. This works on Windows only.

You need:

- Python 3.11 or newer, from [python.org](https://www.python.org/downloads/) or the Microsoft Store.
- an internet connection the first time. It downloads the tool PyInstaller, which packs Python and PYT into one `PYT.exe`. This only concerns the build; PYT itself never accesses the internet.
- for the setup file, the free program NSIS. If it is missing, the script offers to install it.

Then double-click `Setup-bauen.bat` (“build setup”; its messages are in German). The script

1. runs the automated tests,
2. packs PYT with PyInstaller,
3. tries out the packed program: self-check, a real start in a throwaway folder, a clean exit,
4. adds the license texts,
5. builds the setup file with NSIS,
6. stores the portable edition as a ZIP file.

The result is in the folder `dist`. The tools end up in the folder `build`; you may delete both folders at any time. `Setup-bauen.bat --skip-tests` skips step 1, `--skip-check` step 3.

For setting up several computers the setup file also runs silently: `PYT-Setup-1.0.0b3.exe /S`, with `/AUTOSTART=1` and `/DESKTOP=0` if you wish. `/LANGUAGE=en` or `/LANGUAGE=de` sets the installer's language.

## Building on GitHub

The job `.github/workflows/windows.yml` builds PYT on a Windows machine at GitHub every time something is uploaded to `main`: it runs the tests with Python 3.11, 3.12 and 3.13, builds `PYT.exe`, the setup file and the portable edition (with `--strict`: without complete license texts or without NSIS it stops), sets the setup file up silently, checks it with `packaging/windows/installer-test.ps1` and removes it again. Afterwards the finished files are attached to the run under “Artifacts”.

A version under “Releases” is created when you start the build under *Actions → Windows → Run workflow* with the box “Als Version veröffentlichen” (publish as a version) ticked; the tag is then `v` plus the version from `pyt/__init__.py`, that is `v1.0.0b3`. With Git a pushed tag works as well; it has to match the version. Versions ending in `a`, `b` or `rc` appear there as pre-releases. The text of the release comes from `packaging/windows/release-notes.md`.

Python writes the beta as `1.0.0b3`. Windows demands plain numbers for the exe file and the installer; there it says `1.0.0`, while the name of the setup file keeps the full version.

## Structure

PYT consists of Python (program), HTML, CSS and JavaScript (web interface) and JSON (data and texts). The comments in the code are in German.

```
PYT.pyw                start
PYT-starten.bat        start on Windows without a console window
PYT-Diagnose.bat       start with a console window, for troubleshooting
Tests-ausfuehren.bat   runs the automated tests
Setup-bauen.bat        builds the setup file and the portable edition for Windows
LICENSE                the license of the program code (MIT)
NOTICE.md              which licence applies to which part; name and logo
CHANGELOG.md           what changes from version to version
CONTRIBUTING.md        reporting bugs, taking part, contributing a language
SECURITY.md            reporting security problems in confidence
pyt/                   the program
  core.py              time tracking: entries, projects, employers, breaks, report, search
  health.py            movement breaks and work anchors: day plans and how they run
  storage.py           reading and writing the JSON files, backups
  server.py            local web server and interface to the web page, announces changes at once
  window.py            the program window, the pop-up and the reminder
  taskbar.py           lamp in the Windows taskbar while the time is running
  look.py              colors and shapes of these windows, matching the web interface
  paint.py             draws round areas, keys and bases as images
  hotkey.py            keyboard shortcuts for keyboard and pedal (Windows)
  links.py             the address of the PYT website; the program only shows it as links
  i18n.py              texts and choice of language (computer's language or setting)
  csvexport.py         CSV file for Excel
  selfcheck.py         self-check of the packed program
  app.py               puts everything together
web/                   the web interface
  index.html
  css/pyt.css
  js/                  views and building blocks
  lang/de.json         all texts in German
  lang/en.json         the same texts in English; another language is one more file
  fonts/               fonts (PYT Display, a version of Lilita One, and Figtree) with license texts
  img/                 logo, clock character and break symbols
packaging/windows/     build script and installer for Windows
.github/               build job for GitHub (Windows), templates for reports, sponsor button
docs/                  logo and screenshots for this guide (German ones in docs, English ones in docs/en)
tests/                 automated tests
```

## Logo and design

The logo is a clock character: an alarm clock with a face, arms and legs that is being hit by a red boxing glove – *Punch Your Time*. The character was drawn for PYT. It appears in the header, under “About PYT”, in the taskbar and in the installer. The browser tab and small icons show a simplified version that stays recognizable at 16 pixels. When a daily target is reached, the character dances; in the reminder to take a movement break it points at you in a top hat, loosely after the 1917 poster “I Want You”.

| File | Use |
|---|---|
| `web/img/logo-mark.svg` | the logo |
| `web/img/favicon.svg` | the simplified version for the browser tab |
| `web/img/favicon-running.svg` | the same with a green glove: the time is running |
| `web/img/pyt-running.ico`, `web/img/icon-running-64.png` | the window icon with the green glove while the time is running |
| `web/img/taskbar-running.ico` | the green lamp for the taskbar |
| `web/img/pyt.ico` | the icon for Windows (small sizes simplified, large ones with every detail) |
| `web/img/mascot-dance.svg` | the dancing character of the notice “Daily target reached” |
| `web/img/mascot-point.svg` | the pointing character of the reminders |
| `web/img/pause-*.svg` | the six break symbols |
| `docs/logo.svg`, `docs/logo.png` | the logo with lettering |

The name and the logo are under no licence, see [License](#license).

The design borrows from comics and posters of the past: cream paper with halftone dots, dark blue outlines, hard drop shadows and the colors orange, red, turquoise and mustard yellow. Orange means “the clock is running”: punching in turns the panel with the counter orange and makes rays rise, in the web interface and in the program window alike. Important buttons are keys with a dark border and a base; they sink when pressed, and the punch key stays latched while the time is running. Numbers and headings are set in “PYT Display”, a version of the font Lilita One, the remaining text in Figtree. In the program window the small text uses the Windows font. Page and window follow the light or dark appearance of the operating system.

![The punch clock in dark appearance](docs/en/punch-clock-dark.png)

## Tests

Double-click `Tests-ausfuehren.bat`, or in the folder `PYT`:

```
py -m unittest discover -s tests -t .
```

The last line has to say `OK`. Some tests open real windows for a moment. Without a screen they are skipped.

## Status and next steps

PYT is a beta. It is developed on Linux with Python 3.11 to 3.13 and Chrome. With every change GitHub checks the state on a Windows machine: tests with Python 3.11, 3.12 and 3.13, build of `PYT.exe` and the setup file, silent setup, check and removal. What can only be checked by hand (keyboard shortcut, pedal, sound, the look of window and taskbar, the installer with the mouse) is checked by hand on Windows by Adrian Regez; Beta 1 passed this check. On Linux PYT runs without keyboard shortcut and pedal; macOS is untested.

The English version is new. If you stumble over an awkward sentence, please report it as an [issue](https://github.com/AdiRegez/PYT/issues).

Planned:

- focus blocks during which reminders are held back
- detecting idle time and a locked screen
- recognizing the pedal as a device, not just by its key
- more languages

## Taking part and supporting

PYT is a spare-time project. Bugs and wishes go to the [Issues](https://github.com/AdiRegez/PYT/issues) page; answers come when there is time, and without guarantee. How to report a bug so that it can be found, and how another language is added, is described in [CONTRIBUTING.md](CONTRIBUTING.md). Please report security problems in confidence, see [SECURITY.md](SECURITY.md).

If PYT saves you work, you can support its development through [GitHub Sponsors](https://github.com/sponsors/AdiRegez). Courses on PYT are available on request, see [punchyourtime.com/en/courses.html](https://punchyourtime.com/en/courses.html).

## License

© 2026 Adrian Regez. PYT is free software: you may use, share and modify it. Which licence applies to which part is set out in [`NOTICE.md`](NOTICE.md). In short:

- **Program code:** MIT license; the license text is in the file `LICENSE`.
- **Documentation and images** (this guide, the screenshots, the break symbols): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit them like this: *Adrian Regez, PYT – Punch Your Time, CC BY 4.0*.
- **Name and logo:** “PYT”, “Punch Your Time” and the clock character are under neither licence. You may use them to refer to PYT. A modified version needs a name and a logo of its own.

Logo, clock character, break symbols and the other symbols, screenshots and texts were created specifically for PYT. None of the images and symbols comes from an image agency or a third-party icon collection.

**Fonts.** Both are under the SIL Open Font License 1.1; the license texts are in the folder `web/fonts`.

| File | Font | Author |
|---|---|---|
| `web/fonts/figtree-latin-variable.woff2` | Figtree, reduced to Latin characters | © 2022 The Figtree Project Authors (`Figtree-OFL.txt`) |
| `web/fonts/pyt-display.woff2`, `web/fonts/pyt-display.ttf`, `web/fonts/pyt-counter.ttf` | “PYT Display” and “PYT Counter”: versions of Lilita One reduced to Latin characters and converted for PYT; in “PYT Counter” all digits have the same width | © 2011 Juan Montoreano (`Lilita-OFL.txt`) |

Under the license the name “Lilita One” is reserved (“Reserved Font Name”) and may not be used for modified versions. That is why the files have a different name in PYT. Author and license are also stated in the font files themselves.

**Windows edition.** It additionally contains Python with its libraries (among others OpenSSL, libffi, zlib, bzip2, expat, SQLite), Tcl/Tk, the Microsoft Visual C++ runtime and the bootloader of PyInstaller; the installer is built with NSIS. An overview is in `LIZENZEN-DRITTER.txt` (third-party licenses, German and English) in the program folder, the full license texts in the folder `lizenzen` next to it. The build script adds them by itself. If Python does not include the license text of Tcl, the script takes `packaging/windows/tcl-license.terms`, an unchanged copy from the Tcl project (version 8.6.15).
