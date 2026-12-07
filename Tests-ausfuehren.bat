@echo off
rem PYT - Punch Your Time
rem Fuehrt die automatischen Tests aus. Am Ende muss "OK" stehen.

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
py -m unittest discover -s "%~dp0." -t "%~dp0."
goto fertig

:mit_python
python -VV
python -m unittest discover -s "%~dp0." -t "%~dp0."

:fertig
echo.
pause
