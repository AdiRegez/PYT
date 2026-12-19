<#
Prüft die fertige Setup-Datei unter Windows: still einrichten, das eingerichtete Programm
selbst prüfen lassen, erneut einrichten, wieder entfernen.

Läuft auf GitHub nach jedem Bau. Von Hand (nur auf einem Computer, auf dem PYT nicht eingerichtet ist):
    powershell -ExecutionPolicy Bypass -File packaging\windows\installer-test.ps1

Deine Zeitdaten (Ordner PYT-Daten) fasst der Test nicht an.
#>

$ErrorActionPreference = 'Stop'

$root = Resolve-Path (Join-Path $PSScriptRoot '..\..')
$init = Get-Content (Join-Path $root 'pyt\__init__.py') -Raw
$version = [regex]::Match($init, '__version__ = "([^"]+)"').Groups[1].Value
$setup = Join-Path $root "dist\PYT-Setup-$version.exe"
if (-not (Test-Path $setup)) { throw "Die Setup-Datei $setup fehlt. Zuerst bauen." }

$app = Join-Path $env:LOCALAPPDATA 'Programs\PYT'
$programs = [Environment]::GetFolderPath('Programs')
$menu = Join-Path $programs 'PYT.lnk'
$startup = Join-Path ([Environment]::GetFolderPath('Startup')) 'PYT.lnk'
$desktop = Join-Path ([Environment]::GetFolderPath('Desktop')) 'PYT.lnk'
$key = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\PYT'

if ((Test-Path $app) -and -not $env:CI) {
    throw "PYT ist auf diesem Computer eingerichtet ($app). Der Test würde es entfernen; er bricht deshalb ab."
}

$script:failed = 0
function Check([string]$label, [scriptblock]$test) {
    if (& $test) { Write-Host "  ok   $label" }
    else { Write-Host "  FEHL $label"; $script:failed++ }
}
function Start-AndWait([string]$file, [string[]]$arguments) {
    $process = Start-Process -FilePath $file -ArgumentList $arguments -Wait -PassThru
    return $process.ExitCode
}

Write-Host "PYT ${version}: Setup-Datei prüfen"
Write-Host "1. Stille Einrichtung mit Autostart, ohne Desktop-Symbol"
$code = Start-AndWait $setup @('/S', '/AUTOSTART=1', '/DESKTOP=0')
Check "Setup endet ohne Fehler (Rückgabewert $code)" { $code -eq 0 }
Check "Programm liegt im Benutzerordner" { (Test-Path "$app\PYT.exe") -and (Test-Path "$app\_internal") }
Check "Lizenz von PYT und Übersicht der fremden Lizenzen" { (Test-Path "$app\LIZENZ.txt") -and (Test-Path "$app\LIZENZEN-DRITTER.txt") }
Check "vollständige Lizenztexte im Ordner lizenzen" {
    (Test-Path "$app\lizenzen\python-LICENSE.txt") -and (Test-Path "$app\lizenzen\Figtree-OFL.txt") -and (Test-Path "$app\lizenzen\Lilita-OFL.txt")
}
Check "Startmenü-Eintrag" { Test-Path $menu }
Check "Autostart-Eintrag" { Test-Path $startup }
Check "kein Desktop-Symbol" { -not (Test-Path $desktop) }
Check "Eintrag unter «Installierte Apps» mit Version $version" {
    (Get-ItemProperty -Path $key -ErrorAction SilentlyContinue).DisplayVersion -eq $version
}
# Den Gedankenstrich als Zeichencode schreiben, damit dieser Test nicht selbst von einer Zeichenkodierung abhängt.
$title = "PYT $([char]0x2013) Punch Your Time"
$entry = Get-ItemProperty -Path $key -ErrorAction SilentlyContinue
Check "Name unter «Installierte Apps» ohne verdorbene Zeichen: $($entry.DisplayName)" { $entry.DisplayName -ceq $title }
Check "Herausgeber Adrian Regez" { $entry.Publisher -ceq 'Adrian Regez' }

Write-Host "2. Selbstprüfung des eingerichteten Programms"
$report = Join-Path ([IO.Path]::GetTempPath()) "pyt-selbstpruefung-$PID.txt"
$code = Start-AndWait "$app\PYT.exe" @('--self-check', "`"$report`"")
if (Test-Path $report) { Get-Content $report -Encoding UTF8 | ForEach-Object { Write-Host "       $_" } }
Check "Selbstprüfung bestanden (Rückgabewert $code)" { ($code -eq 0) -and (Test-Path $report) }
Remove-Item $report -ErrorAction SilentlyContinue

Write-Host "3. Erneute Einrichtung über die bestehende, ohne Autostart, mit Desktop-Symbol"
Set-Content -Path "$app\_internal\veraltet.txt" -Value 'alt'
$started = Get-Date
$code = Start-AndWait $setup @('/S', '/AUTOSTART=0', '/DESKTOP=1')
Check "Setup endet ohne Fehler (Rückgabewert $code)" { $code -eq 0 }
Check "Reste der alten Fassung sind weg" { -not (Test-Path "$app\_internal\veraltet.txt") }
Check "Autostart entfernt" { -not (Test-Path $startup) }
if (Test-Path $startup) {
    # Für die Fehlersuche: Ist es die alte Verknüpfung (nie gelöscht) oder wurde sie neu angelegt?
    $item = Get-Item $startup
    Write-Host ("       Verknüpfung noch da: angelegt {0:HH:mm:ss.fff}, geändert {1:HH:mm:ss.fff}; Einrichtung begann {2:HH:mm:ss.fff}" -f $item.CreationTime, $item.LastWriteTime, $started)
}
Check "Desktop-Symbol angelegt" { Test-Path $desktop }

Write-Host "4. Entfernen"
# Der Deinstaller kopiert sich sonst in den Temp-Ordner und kehrt sofort zurück; mit _?= wartet er.
$code = Start-AndWait "$app\PYT-entfernen.exe" @('/S', "_?=$app")
Check "Entfernen endet ohne Fehler (Rückgabewert $code)" { $code -eq 0 }
Check "Programm entfernt" { -not (Test-Path "$app\PYT.exe") -and -not (Test-Path "$app\_internal") -and -not (Test-Path "$app\lizenzen") }
Check "Verknüpfungen entfernt" { -not (Test-Path $menu) -and -not (Test-Path $desktop) -and -not (Test-Path $startup) }
Check "Eintrag unter «Installierte Apps» entfernt" { -not (Test-Path $key) }
# Mit _?= bleibt der Deinstaller selbst liegen; aufräumen.
Remove-Item $app -Recurse -Force -ErrorAction SilentlyContinue

if ($script:failed -gt 0) {
    Write-Host "Setup-Datei FEHLERHAFT: $($script:failed) Prüfung(en) gescheitert."
    exit 1
}
Write-Host "Setup-Datei in Ordnung."
exit 0
