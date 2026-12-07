@echo off
rem PYT - Punch Your Time
rem Startet PYT MIT Konsolenfenster und ausfuehrlichem Protokoll.
rem Nur zur Fehlersuche: Der Text in diesem Fenster hilft, ein Problem zu finden.

where py >nul 2>nul
if not errorlevel 1 goto mit_py
rem Ohne installiertes Python gibt es unter Windows trotzdem einen Befehl "python",
rem der nur auf den Microsoft Store verweist. Deshalb wird er hier ausprobiert.
python -c "import sys" >nul 2>nul
if not errorlevel 1 goto mit_python
echo.
echo  Auf diesem Computer wurde kein Python gefunden.
echo  Python 3.11 oder neuer gibt es auf python.org oder im Microsoft Store.
goto fertig

:mit_py
py -VV
py "%~dp0PYT.pyw" --verbose %*
goto fertig

:mit_python
python -VV
python "%~dp0PYT.pyw" --verbose %*

:fertig
echo.
echo  PYT wurde beendet. Dieses Fenster kann geschlossen werden.
pause
