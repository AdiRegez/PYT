@echo off
rem PYT - Punch Your Time
rem Startet PYT ohne schwarzes Konsolenfenster.

rem "pyw" und "pythonw" starten Python ohne Konsole. Beide bringt die
rem Python-Installation von python.org oder aus dem Microsoft Store mit.
where pyw >nul 2>nul
if not errorlevel 1 goto mit_pyw
where pythonw >nul 2>nul
if not errorlevel 1 goto mit_pythonw
goto kein_python

:mit_pyw
start "" pyw "%~dp0PYT.pyw" %*
exit /b 0

:mit_pythonw
start "" pythonw "%~dp0PYT.pyw" %*
exit /b 0

:kein_python
echo.
echo  PYT braucht Python 3.11 oder neuer.
echo  Auf diesem Computer wurde kein Python gefunden.
echo.
echo  So geht es weiter:
echo    1. Python installieren: von python.org oder aus dem Microsoft Store.
echo    2. Diese Datei noch einmal doppelklicken.
echo.
pause
exit /b 1
