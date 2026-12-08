@echo off
rem PYT - Punch Your Time
rem Baut aus diesem Ordner die Windows-Fassung von PYT:
rem   dist\PYT-Setup-<Version>.exe            (Installer)
rem   dist\PYT-<Version>-windows-portable.zip  (entpacken und starten)
rem
rem Braucht Python 3.11 oder neuer (python.org oder Microsoft Store) und beim
rem ersten Mal eine Internetverbindung, um das Werkzeug PyInstaller zu laden.
rem Das betrifft nur diesen Bau. PYT selbst greift nie aufs Internet zu.
rem
rem Zusaetze werden weitergereicht, z. B.:  Setup-bauen.bat --skip-tests

setlocal
cd /d "%~dp0"
set "VENV=build\venv"
set "VPY=%VENV%\Scripts\python.exe"

echo.
echo  PYT fuer Windows bauen
echo  ======================
echo.

rem ---------------------------------------------------------------- Python finden
where py >nul 2>nul
if not errorlevel 1 goto mit_py
rem Ohne installiertes Python gibt es unter Windows trotzdem einen Befehl "python",
rem der nur auf den Microsoft Store verweist. Deshalb wird er hier ausprobiert.
python -c "import sys" >nul 2>nul
if not errorlevel 1 goto mit_python
goto kein_python

:mit_py
set "PY=py"
goto python_pruefen

:mit_python
set "PY=python"

:python_pruefen
%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"
if errorlevel 1 goto python_zu_alt
%PY% -c "import tkinter" >nul 2>nul
if errorlevel 1 goto kein_tkinter
%PY% -VV

rem ---------------------------------------------------------------- Werkzeug bereitstellen
echo.
echo  [Vorbereitung] Eigene Python-Umgebung im Ordner build\venv
if exist "%VPY%" goto venv_da
%PY% -m venv "%VENV%"
if errorlevel 1 goto venv_fehler

:venv_da
"%VPY%" -c "import PyInstaller" >nul 2>nul
if not errorlevel 1 goto werkzeug_da
echo  [Vorbereitung] PyInstaller laden (braucht jetzt das Internet)
"%VPY%" -m pip install --disable-pip-version-check "pyinstaller>=6.6"
if errorlevel 1 goto pip_fehler

:werkzeug_da

rem ---------------------------------------------------------------- NSIS (fuer die Setup-Datei)
where makensis >nul 2>nul
if not errorlevel 1 goto bauen
if exist "%ProgramFiles(x86)%\NSIS\makensis.exe" goto bauen
if exist "%ProgramFiles%\NSIS\makensis.exe" goto bauen
echo.
echo  NSIS fehlt. Dieses kleine, freie Programm baut die Setup-Datei.
where winget >nul 2>nul
if errorlevel 1 goto nsis_von_hand
choice /C JN /N /M "  NSIS jetzt installieren (winget)? Windows fragt dabei um Erlaubnis. [J/N] "
if errorlevel 2 goto nsis_von_hand
winget install --id NSIS.NSIS -e --accept-source-agreements --accept-package-agreements
goto bauen

:nsis_von_hand
echo.
echo  Ohne NSIS entsteht nur die tragbare Fassung (ZIP), keine Setup-Datei.
echo  NSIS bekommst du so: in einer Eingabeaufforderung
echo      winget install NSIS.NSIS
echo  eingeben oder es von https://nsis.sourceforge.io laden. Danach diese Datei
echo  noch einmal starten.
echo.

rem ---------------------------------------------------------------- bauen
:bauen
"%VPY%" packaging\windows\build.py %*
set "ERGEBNIS=%ERRORLEVEL%"
echo.
if "%ERGEBNIS%"=="0" goto gebaut
if "%ERGEBNIS%"=="2" goto nur_tragbar
echo  Der Bau ist nicht durchgelaufen. Die Meldung oben nennt den Schritt.
echo  Scheitern nur die Tests, baut "Setup-bauen.bat --skip-tests" trotzdem.
goto ende

:gebaut
echo  Alles gebaut. Die Dateien liegen im Ordner "dist":
dir /b dist\PYT-Setup-*.exe dist\PYT-*-windows-portable.zip 2>nul
start "" explorer "%~dp0dist"
goto ende

:nur_tragbar
echo  Die tragbare Fassung liegt im Ordner "dist". Fuer die Setup-Datei fehlt NSIS.
start "" explorer "%~dp0dist"
goto ende

rem ---------------------------------------------------------------- Meldungen
:kein_python
echo  Auf diesem Computer wurde kein Python gefunden.
echo.
echo  So geht es weiter:
echo    1. Python 3.11 oder neuer installieren: von python.org oder aus dem
echo       Microsoft Store.
echo    2. Diese Datei noch einmal doppelklicken.
set "ERGEBNIS=1"
goto ende

:python_zu_alt
echo  Das gefundene Python ist zu alt. PYT braucht Python 3.11 oder neuer (python.org).
%PY% -VV
set "ERGEBNIS=1"
goto ende

:kein_tkinter
echo  Diesem Python fehlt "tkinter" (tcl/tk). Es zeichnet das Programmfenster.
echo  Installiere Python von python.org neu. Fragt der Installer nach Bestandteilen,
echo  bleibt "tcl/tk and IDLE" angekreuzt.
set "ERGEBNIS=1"
goto ende

:venv_fehler
echo  Die Python-Umgebung in build\venv liess sich nicht anlegen.
set "ERGEBNIS=1"
goto ende

:pip_fehler
echo.
echo  PyInstaller liess sich nicht laden. Besteht eine Internetverbindung?
echo  Hinter einer Firmen-Firewall hilft oft ein anderes Netz (z. B. zu Hause).
set "ERGEBNIS=1"
goto ende

:ende
echo.
pause
exit /b %ERGEBNIS%
