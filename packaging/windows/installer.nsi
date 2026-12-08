; Installer für PYT – Punch Your Time (Windows).
;
; Diese Datei ist UTF-8 mit BOM gespeichert: Ohne BOM liest makensis unter Windows sie in der
; alten Windows-Zeichentabelle, und aus «für» würde «fÃ¼r». build.py sagt es zusätzlich mit
; /INPUTCHARSET UTF8. Bitte beim Bearbeiten so speichern lassen.
;
; Gebaut wird er von build.py mit dem Programm NSIS (makensis). Der Installer
; - braucht keine Administratorrechte: Er richtet PYT nur für das eigene Benutzerkonto ein,
; - legt einen Eintrag im Startmenü an, auf Wunsch auch auf dem Desktop und im Autostart,
; - trägt PYT unter «Apps» ein, damit es sich dort wieder entfernen lässt,
; - rührt die erfassten Zeiten (Ordner PYT-Daten) nie an.
;
; Aufruf von Hand:
;   makensis -DVERSION=<Versionsnummer> -DPAYLOAD=<Ordner mit PYT.exe> -DOUTFILE=<Zieldatei> -DASSETS=<Ordner mit Bildern> installer.nsi

Unicode true
ManifestDPIAware true
SetCompressor /SOLID lzma

!ifndef VERSION
  !error "VERSION fehlt (z. B. -DVERSION=1.2.3)"
!endif
; Windows verlangt für die Dateiangaben eine rein numerische Version. Bei einer Beta wie «2.1.0b3»
; übergibt das Bauskript zusätzlich VERSION_NUMBER=2.1.0; sonst ist sie gleich VERSION.
!ifndef VERSION_NUMBER
  !define VERSION_NUMBER "${VERSION}"
!endif
!ifndef PAYLOAD
  !error "PAYLOAD fehlt: der Ordner, in dem PYT.exe liegt"
!endif
!ifndef OUTFILE
  !define OUTFILE "PYT-Setup-${VERSION}.exe"
!endif
!ifndef ASSETS
  !define ASSETS "."
!endif

!define APP "PYT"
!define TITLE "PYT – Punch Your Time"
!define PUBLISHER "Adrian Regez"
!define UNINSTALL_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\PYT"
!define SETTINGS_KEY "Software\PYT"

Name "${TITLE}"
OutFile "${OUTFILE}"
RequestExecutionLevel user
InstallDir "$LOCALAPPDATA\Programs\PYT"
InstallDirRegKey HKCU "${SETTINGS_KEY}" "InstallDir"
BrandingText "PYT ${VERSION}"
ShowInstDetails nevershow
ShowUninstDetails nevershow

VIProductVersion "${VERSION_NUMBER}.0"
VIAddVersionKey "ProductName" "${TITLE}"
VIAddVersionKey "CompanyName" "${PUBLISHER}"
VIAddVersionKey "LegalCopyright" "© 2026 ${PUBLISHER}, MIT-Lizenz"
VIAddVersionKey "FileDescription" "Installation von ${TITLE}"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "ProductVersion" "${VERSION}"

!include "MUI2.nsh"
!include "FileFunc.nsh"
!include "Sections.nsh"

!define MUI_ICON "${ASSETS}\pyt.ico"
!define MUI_UNICON "${ASSETS}\pyt.ico"
!define MUI_ABORTWARNING
!define MUI_ABORTWARNING_TEXT "Die Installation von PYT abbrechen?"
!ifdef WIZARD_IMAGE
  !define MUI_WELCOMEFINISHPAGE_BITMAP "${WIZARD_IMAGE}"
  !define MUI_UNWELCOMEFINISHPAGE_BITMAP "${WIZARD_IMAGE}"
!endif
!ifdef HEADER_IMAGE
  !define MUI_HEADERIMAGE
  !define MUI_HEADERIMAGE_RIGHT
  !define MUI_HEADERIMAGE_BITMAP "${HEADER_IMAGE}"
  !define MUI_HEADERIMAGE_UNBITMAP "${HEADER_IMAGE}"
!endif

!define MUI_WELCOMEPAGE_TITLE "PYT einrichten"
!define MUI_WELCOMEPAGE_TEXT "PYT ist eine Stempeluhr für deinen Computer: ein Klick, ein Tastenkürzel oder ein Pedal, und die Zeit läuft.$\r$\n$\r$\nDie Einrichtung braucht keine Administratorrechte. PYT wird nur für dein Benutzerkonto installiert und sendet keine Daten ins Internet.$\r$\n$\r$\nLäuft PYT gerade, wird es für die Einrichtung beendet und stempelt dabei aus."
!insertmacro MUI_PAGE_WELCOME

!define MUI_COMPONENTSPAGE_NODESC
!define MUI_PAGE_HEADER_TEXT "Was soll eingerichtet werden?"
!define MUI_PAGE_HEADER_SUBTEXT "Der Eintrag im Startmenü kommt immer dazu."
!define MUI_COMPONENTSPAGE_TEXT_TOP "Kreuz an, was du zusätzlich möchtest. Beides lässt sich später ändern, indem du diese Einrichtung noch einmal startest."
!define MUI_COMPONENTSPAGE_TEXT_COMPLIST "Einrichten:"
!insertmacro MUI_PAGE_COMPONENTS

!define MUI_PAGE_HEADER_TEXT "Wohin soll PYT?"
!define MUI_PAGE_HEADER_SUBTEXT "Der vorgeschlagene Ordner passt in aller Regel."
!define MUI_DIRECTORYPAGE_TEXT_TOP "PYT wird in den folgenden Ordner gelegt. Er gehört zu deinem Benutzerkonto, darum braucht es keine Administratorrechte. Deine Zeiten liegen getrennt davon im Ordner «PYT-Daten»."
!define MUI_DIRECTORYPAGE_TEXT_DESTINATION "Ordner für das Programm"
!insertmacro MUI_PAGE_DIRECTORY

!define MUI_PAGE_HEADER_TEXT "PYT wird eingerichtet"
!define MUI_PAGE_HEADER_SUBTEXT "Das dauert nur einen Augenblick."
!define MUI_INSTFILESPAGE_FINISHHEADER_TEXT "Fertig"
!define MUI_INSTFILESPAGE_FINISHHEADER_SUBTEXT "PYT ist eingerichtet."
!insertmacro MUI_PAGE_INSTFILES

!define MUI_FINISHPAGE_TITLE "PYT ist eingerichtet"
!define MUI_FINISHPAGE_TEXT "Du findest PYT im Startmenü. Solange das kleine Programmfenster offen ist, funktionieren die Seite im Browser, das Pedal und die Erinnerungen.$\r$\n$\r$\nDeine Zeiten speichert PYT im Ordner «PYT-Daten» in deinem Benutzerordner."
!define MUI_FINISHPAGE_RUN "$INSTDIR\PYT.exe"
!define MUI_FINISHPAGE_RUN_TEXT "PYT jetzt starten"
!insertmacro MUI_PAGE_FINISH

!define MUI_PAGE_HEADER_TEXT "PYT entfernen"
!define MUI_PAGE_HEADER_SUBTEXT "Deine erfassten Zeiten bleiben erhalten."
!define MUI_UNCONFIRMPAGE_TEXT_TOP "PYT wird von diesem Computer entfernt: das Programm, die Einträge im Startmenü, auf dem Desktop und im Autostart.$\r$\n$\r$\nDer Ordner «PYT-Daten» mit deinen Zeiten bleibt, wo er ist. Läuft PYT gerade, wird es vorher beendet und stempelt dabei aus."
!define MUI_UNCONFIRMPAGE_TEXT_LOCATION "PYT liegt in:"
!insertmacro MUI_UNPAGE_CONFIRM
!define MUI_PAGE_HEADER_TEXT "PYT wird entfernt"
!define MUI_PAGE_HEADER_SUBTEXT "Das dauert nur einen Augenblick."
!define MUI_UNINSTFILESPAGE_FINISHHEADER_TEXT "Fertig"
!define MUI_UNINSTFILESPAGE_FINISHHEADER_SUBTEXT "PYT ist entfernt. Deine Zeiten liegen weiterhin im Ordner «PYT-Daten»."
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "German"

; ---------------------------------------------------------------------------

; Beendet ein laufendes PYT, damit seine Dateien ersetzt oder gelöscht werden können.
!macro StopRunning
  IfFileExists "$INSTDIR\PYT.exe" 0 +3
    ExecWait '"$INSTDIR\PYT.exe" --quit'
    Sleep 1200
!macroend

Section "PYT (Programm und Eintrag im Startmenü)" SecMain
  SectionIn RO
  !insertmacro StopRunning

  ; Reste einer älteren Version entfernen, damit nichts Veraltetes liegen bleibt.
  RMDir /r "$INSTDIR\_internal"
  RMDir /r "$INSTDIR\lizenzen"

  SetOutPath "$INSTDIR"
  ; Rückwärtsstrich: makensis unter Windows findet mit «/» vor dem Sternchen keine Dateien; unter Linux wandelt es «\» selbst um.
  File /r "${PAYLOAD}\*.*"
  WriteUninstaller "$INSTDIR\PYT-entfernen.exe"

  CreateShortCut "$SMPROGRAMS\PYT.lnk" "$INSTDIR\PYT.exe" "" "$INSTDIR\PYT.exe" 0 "" "" "PYT – Punch Your Time"

  WriteRegStr HKCU "${SETTINGS_KEY}" "InstallDir" "$INSTDIR"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayName" "${TITLE}"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "Publisher" "${PUBLISHER}"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayIcon" "$INSTDIR\PYT.exe"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "UninstallString" '"$INSTDIR\PYT-entfernen.exe"'
  WriteRegStr HKCU "${UNINSTALL_KEY}" "QuietUninstallString" '"$INSTDIR\PYT-entfernen.exe" /S'
  WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoRepair" 1
  ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
  IntFmt $0 "0x%08X" $0
  WriteRegDWORD HKCU "${UNINSTALL_KEY}" "EstimatedSize" "$0"
SectionEnd

Section "Verknüpfung auf dem Desktop" SecDesktop
  CreateShortCut "$DESKTOP\PYT.lnk" "$INSTDIR\PYT.exe" "" "$INSTDIR\PYT.exe" 0 "" "" "PYT – Punch Your Time"
SectionEnd

Section /o "PYT bei der Anmeldung an Windows starten" SecAutostart
  ; Startet ohne Browser-Tab und verkleinert: PYT wartet in der Taskleiste auf das Pedal.
  CreateShortCut "$SMSTARTUP\PYT.lnk" "$INSTDIR\PYT.exe" "--no-browser --minimized" "$INSTDIR\PYT.exe" 0 SW_SHOWMINIMIZED "" "PYT – Punch Your Time"
SectionEnd

; Wer das Häkchen beim Autostart bei einer erneuten Installation entfernt, will ihn nicht mehr.
Section "-AutostartAufräumen"
  SectionGetFlags ${SecAutostart} $0
  IntOp $0 $0 & ${SF_SELECTED}
  StrCmp $0 ${SF_SELECTED} +2
    Delete "$SMSTARTUP\PYT.lnk"
SectionEnd

Function .onInit
  ; Bei einer erneuten Installation bleibt ein vorhandener Autostart angekreuzt.
  IfFileExists "$SMSTARTUP\PYT.lnk" 0 +2
    SectionSetFlags ${SecAutostart} ${SF_SELECTED}

  ; Für die stille Einrichtung auf vielen Computern (PYT-Setup.exe /S ...):
  ;   /AUTOSTART=1  PYT bei der Anmeldung starten      /AUTOSTART=0  nicht
  ;   /DESKTOP=0    keine Verknüpfung auf dem Desktop  /DESKTOP=1    mit
  ${GetParameters} $R0
  ClearErrors
  ${GetOptions} $R0 "/AUTOSTART=" $R1
  IfErrors autostart_done
    StrCmp $R1 "1" 0 +3
      SectionSetFlags ${SecAutostart} ${SF_SELECTED}
      Goto autostart_done
    SectionSetFlags ${SecAutostart} 0
  autostart_done:
  ClearErrors
  ${GetOptions} $R0 "/DESKTOP=" $R1
  IfErrors desktop_done
    StrCmp $R1 "0" 0 +3
      SectionSetFlags ${SecDesktop} 0
      Goto desktop_done
    SectionSetFlags ${SecDesktop} ${SF_SELECTED}
  desktop_done:
FunctionEnd

Section "Uninstall"
  !insertmacro StopRunning

  Delete "$SMPROGRAMS\PYT.lnk"
  Delete "$DESKTOP\PYT.lnk"
  Delete "$SMSTARTUP\PYT.lnk"

  ; Nur entfernen, was der Installer selbst angelegt hat.
  Delete "$INSTDIR\PYT.exe"
  Delete "$INSTDIR\LIZENZ.txt"
  Delete "$INSTDIR\LIZENZEN-DRITTER.txt"
  Delete "$INSTDIR\PYT-entfernen.exe"
  RMDir /r "$INSTDIR\_internal"
  RMDir /r "$INSTDIR\lizenzen"
  RMDir "$INSTDIR"

  DeleteRegKey HKCU "${UNINSTALL_KEY}"
  DeleteRegKey HKCU "${SETTINGS_KEY}"
SectionEnd
