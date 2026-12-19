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
; - rührt die erfassten Zeiten (Ordner PYT-Daten) nie an,
; - spricht Deutsch und Englisch: Er nimmt die Anzeigesprache von Windows; alles ausser Deutsch
;   bekommt Englisch. Mit /LANGUAGE=de oder /LANGUAGE=en lässt sich die Sprache vorgeben.
;
; Alle sichtbaren Texte stehen unten bei «Texte» je einmal pro Sprache (LangString). Die Seiten
; verweisen mit $(NAME) darauf.
;
; Aufruf von Hand:
;   makensis -DVERSION=<Versionsnummer> -DPAYLOAD=<Ordner mit PYT.exe> -DOUTFILE=<Zieldatei> -DASSETS=<Ordner mit Bildern> installer.nsi
; Auf Wunsch dazu -DWEBSITE=<Adresse der Webseite>; build.py nimmt sie aus pyt/links.py.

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

!include "MUI2.nsh"
!include "FileFunc.nsh"
!include "Sections.nsh"
!include "LogicLib.nsh"

!define MUI_ICON "${ASSETS}\pyt.ico"
!define MUI_UNICON "${ASSETS}\pyt.ico"
!define MUI_ABORTWARNING
!define MUI_ABORTWARNING_TEXT "$(TEXT_ABORT)"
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

!define MUI_WELCOMEPAGE_TITLE "$(TEXT_WELCOME_TITLE)"
!define MUI_WELCOMEPAGE_TEXT "$(TEXT_WELCOME)"
!insertmacro MUI_PAGE_WELCOME

!define MUI_COMPONENTSPAGE_NODESC
!define MUI_PAGE_HEADER_TEXT "$(TEXT_COMPONENTS_HEADER)"
!define MUI_PAGE_HEADER_SUBTEXT "$(TEXT_COMPONENTS_SUB)"
!define MUI_COMPONENTSPAGE_TEXT_TOP "$(TEXT_COMPONENTS_TOP)"
!define MUI_COMPONENTSPAGE_TEXT_COMPLIST "$(TEXT_COMPONENTS_LIST)"
!insertmacro MUI_PAGE_COMPONENTS

!define MUI_PAGE_HEADER_TEXT "$(TEXT_DIRECTORY_HEADER)"
!define MUI_PAGE_HEADER_SUBTEXT "$(TEXT_DIRECTORY_SUB)"
!define MUI_DIRECTORYPAGE_TEXT_TOP "$(TEXT_DIRECTORY_TOP)"
!define MUI_DIRECTORYPAGE_TEXT_DESTINATION "$(TEXT_DIRECTORY_BOX)"
!insertmacro MUI_PAGE_DIRECTORY

!define MUI_PAGE_HEADER_TEXT "$(TEXT_INSTALL_HEADER)"
!define MUI_PAGE_HEADER_SUBTEXT "$(TEXT_MOMENT)"
!define MUI_INSTFILESPAGE_FINISHHEADER_TEXT "$(TEXT_DONE)"
!define MUI_INSTFILESPAGE_FINISHHEADER_SUBTEXT "$(TEXT_INSTALL_DONE)"
!insertmacro MUI_PAGE_INSTFILES

!define MUI_FINISHPAGE_TITLE "$(TEXT_FINISH_TITLE)"
; Mehr Platz für den Text: Sonst schneidet das Häkchen «jetzt starten» den zweiten Absatz ab.
!define MUI_FINISHPAGE_TEXT_LARGE
!define MUI_FINISHPAGE_TEXT "$(TEXT_FINISH)"
!define MUI_FINISHPAGE_RUN "$INSTDIR\PYT.exe"
!define MUI_FINISHPAGE_RUN_TEXT "$(TEXT_FINISH_RUN)"
!insertmacro MUI_PAGE_FINISH

!define MUI_PAGE_HEADER_TEXT "$(TEXT_REMOVE_HEADER)"
!define MUI_PAGE_HEADER_SUBTEXT "$(TEXT_REMOVE_SUB)"
!define MUI_UNCONFIRMPAGE_TEXT_TOP "$(TEXT_REMOVE_TOP)"
!define MUI_UNCONFIRMPAGE_TEXT_LOCATION "$(TEXT_REMOVE_BOX)"
!insertmacro MUI_UNPAGE_CONFIRM
!define MUI_PAGE_HEADER_TEXT "$(TEXT_REMOVING_HEADER)"
!define MUI_PAGE_HEADER_SUBTEXT "$(TEXT_MOMENT)"
; Auch beim Entfernen heissen diese beiden Angaben MUI_INSTFILESPAGE_… (ohne «UN»); sonst erscheint der Standardtext.
!define MUI_INSTFILESPAGE_FINISHHEADER_TEXT "$(TEXT_DONE)"
!define MUI_INSTFILESPAGE_FINISHHEADER_SUBTEXT "$(TEXT_REMOVED)"
!insertmacro MUI_UNPAGE_INSTFILES

; Die erste Sprache gilt für alle, deren Windows weder Deutsch noch Englisch spricht.
!insertmacro MUI_LANGUAGE "English"
!insertmacro MUI_LANGUAGE "German"

; ---------------------------------------------------------------------------
; Texte

!macro Text NAME ENGLISH GERMAN
  LangString ${NAME} ${LANG_ENGLISH} "${ENGLISH}"
  LangString ${NAME} ${LANG_GERMAN} "${GERMAN}"
!macroend

!insertmacro Text TEXT_ABORT \
  "Cancel the installation of PYT?" \
  "Die Installation von PYT abbrechen?"
!insertmacro Text TEXT_WELCOME_TITLE \
  "Set up PYT" \
  "PYT einrichten"
!insertmacro Text TEXT_WELCOME \
  "PYT is a punch clock for your computer: a click, a keyboard shortcut or a pedal, and the time is running.$\r$\n$\r$\nSetup needs no administrator rights. PYT is installed for your user account only and sends no data to the internet.$\r$\n$\r$\nIf PYT is running right now, it is closed for the setup and punches you out." \
  "PYT ist eine Stempeluhr für deinen Computer: ein Klick, ein Tastenkürzel oder ein Pedal, und die Zeit läuft.$\r$\n$\r$\nDie Einrichtung braucht keine Administratorrechte. PYT wird nur für dein Benutzerkonto installiert und sendet keine Daten ins Internet.$\r$\n$\r$\nLäuft PYT gerade, wird es für die Einrichtung beendet und stempelt dabei aus."
!insertmacro Text TEXT_COMPONENTS_HEADER \
  "What should be set up?" \
  "Was soll eingerichtet werden?"
!insertmacro Text TEXT_COMPONENTS_SUB \
  "The Start menu entry is always included." \
  "Der Eintrag im Startmenü kommt immer dazu."
!insertmacro Text TEXT_COMPONENTS_TOP \
  "Tick what you want in addition. You can change both later by running this setup again." \
  "Kreuz an, was du zusätzlich möchtest. Beides lässt sich später ändern, indem du diese Einrichtung noch einmal startest."
!insertmacro Text TEXT_COMPONENTS_LIST \
  "Set up:" \
  "Einrichten:"
!insertmacro Text TEXT_SECTION_MAIN \
  "PYT (program and Start menu entry)" \
  "PYT (Programm und Eintrag im Startmenü)"
!insertmacro Text TEXT_SECTION_DESKTOP \
  "Shortcut on the desktop" \
  "Verknüpfung auf dem Desktop"
!insertmacro Text TEXT_SECTION_AUTOSTART \
  "Start PYT when I sign in to Windows" \
  "PYT bei der Anmeldung an Windows starten"
!insertmacro Text TEXT_DIRECTORY_HEADER \
  "Where should PYT go?" \
  "Wohin soll PYT?"
!insertmacro Text TEXT_DIRECTORY_SUB \
  "The suggested folder is fine in almost every case." \
  "Der vorgeschlagene Ordner passt in aller Regel."
!insertmacro Text TEXT_DIRECTORY_TOP \
  "PYT will be placed in the following folder. It belongs to your user account, which is why no administrator rights are needed. Your times are kept separately in the “PYT-Daten” folder." \
  "PYT wird in den folgenden Ordner gelegt. Er gehört zu deinem Benutzerkonto, darum braucht es keine Administratorrechte. Deine Zeiten liegen getrennt davon im Ordner «PYT-Daten»."
!insertmacro Text TEXT_DIRECTORY_BOX \
  "Folder for the program" \
  "Ordner für das Programm"
!insertmacro Text TEXT_INSTALL_HEADER \
  "Setting up PYT" \
  "PYT wird eingerichtet"
!insertmacro Text TEXT_MOMENT \
  "This only takes a moment." \
  "Das dauert nur einen Augenblick."
!insertmacro Text TEXT_DONE \
  "Done" \
  "Fertig"
!insertmacro Text TEXT_INSTALL_DONE \
  "PYT is set up." \
  "PYT ist eingerichtet."
!insertmacro Text TEXT_FINISH_TITLE \
  "PYT is set up" \
  "PYT ist eingerichtet"
!insertmacro Text TEXT_FINISH \
  "You will find PYT in the Start menu. As long as the small program window is open, the page in the browser, the pedal and the reminders work.$\r$\n$\r$\nPYT stores your times in the “PYT-Daten” folder in your user folder." \
  "Du findest PYT im Startmenü. Solange das kleine Programmfenster offen ist, funktionieren die Seite im Browser, das Pedal und die Erinnerungen.$\r$\n$\r$\nDeine Zeiten speichert PYT im Ordner «PYT-Daten» in deinem Benutzerordner."
!insertmacro Text TEXT_FINISH_RUN \
  "Start PYT now" \
  "PYT jetzt starten"
!insertmacro Text TEXT_REMOVE_HEADER \
  "Remove PYT" \
  "PYT entfernen"
!insertmacro Text TEXT_REMOVE_SUB \
  "Your recorded times are kept." \
  "Deine erfassten Zeiten bleiben erhalten."
; Höchstens zwei Zeilen: Mehr zeigt diese Seite nicht an.
!insertmacro Text TEXT_REMOVE_TOP \
  "PYT will be removed from this computer; your times in the “PYT-Daten” folder stay. If PYT is running, it is closed first and punches you out." \
  "PYT wird von diesem Computer entfernt; deine Zeiten im Ordner «PYT-Daten» bleiben. Ein laufendes PYT wird vorher beendet und stempelt aus."
!insertmacro Text TEXT_REMOVE_BOX \
  "PYT is located in:" \
  "PYT liegt in:"
!insertmacro Text TEXT_REMOVING_HEADER \
  "Removing PYT" \
  "PYT wird entfernt"
!insertmacro Text TEXT_REMOVED \
  "PYT has been removed. Your times are still in the “PYT-Daten” folder." \
  "PYT ist entfernt. Deine Zeiten liegen weiterhin im Ordner «PYT-Daten»."

; Angaben, die Windows unter «Eigenschaften» der Setup-Datei zeigt.
!macro FileInfo LANG DESCRIPTION LICENSE
  VIAddVersionKey /LANG=${LANG} "ProductName" "${TITLE}"
  VIAddVersionKey /LANG=${LANG} "CompanyName" "${PUBLISHER}"
  VIAddVersionKey /LANG=${LANG} "LegalCopyright" "© 2026 ${PUBLISHER}, ${LICENSE}"
  VIAddVersionKey /LANG=${LANG} "FileDescription" "${DESCRIPTION}"
  VIAddVersionKey /LANG=${LANG} "FileVersion" "${VERSION}"
  VIAddVersionKey /LANG=${LANG} "ProductVersion" "${VERSION}"
!macroend
!insertmacro FileInfo ${LANG_ENGLISH} "Setup of ${TITLE}" "MIT License"
!insertmacro FileInfo ${LANG_GERMAN} "Installation von ${TITLE}" "MIT-Lizenz"

; ---------------------------------------------------------------------------

; Löscht eine Datei und prüft, dass sie wirklich weg ist. Ein Virenschutz oder Windows selbst hält eine
; Verknüpfung manchmal kurz offen; dann schlägt das Löschen fehl. Darum bis zu 15 Sekunden lang wiederholen.
!macro DeleteSurely FILE
  Push $R9
  StrCpy $R9 0
  ${DoWhile} ${FileExists} "${FILE}"
    ClearErrors
    Delete "${FILE}"
    ${IfNot} ${FileExists} "${FILE}"
      ${Break}
    ${EndIf}
    IntOp $R9 $R9 + 1
    ${If} $R9 >= 60
      ; Gibt Windows die Datei gar nicht frei, verschwindet sie beim nächsten Neustart.
      Delete /REBOOTOK "${FILE}"
      ${Break}
    ${EndIf}
    Sleep 250
  ${Loop}
  Pop $R9
!macroend

; Beendet ein laufendes PYT, damit seine Dateien ersetzt oder gelöscht werden können.
!macro StopRunning
  IfFileExists "$INSTDIR\PYT.exe" 0 +3
    ExecWait '"$INSTDIR\PYT.exe" --quit'
    Sleep 1200
!macroend

Section "$(TEXT_SECTION_MAIN)" SecMain
  SectionIn RO
  !insertmacro StopRunning

  ; Autostart nicht mehr gewünscht: gleich zu Beginn entfernen, bevor die neuen Dateien kommen,
  ; die ein Virenschutz womöglich gerade prüft.
  Call AutostartAufraeumen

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
!ifdef WEBSITE
  ; Die Webseite von PYT beim Eintrag unter «Apps». Windows zeigt sie nur an; abgerufen wird nichts.
  WriteRegStr HKCU "${UNINSTALL_KEY}" "URLInfoAbout" "${WEBSITE}"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "HelpLink" "${WEBSITE}"
!endif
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

Section "$(TEXT_SECTION_DESKTOP)" SecDesktop
  CreateShortCut "$DESKTOP\PYT.lnk" "$INSTDIR\PYT.exe" "" "$INSTDIR\PYT.exe" 0 "" "" "PYT – Punch Your Time"
SectionEnd

Section /o "$(TEXT_SECTION_AUTOSTART)" SecAutostart
  ; Startet ohne Browser-Tab und verkleinert: PYT wartet in der Taskleiste auf das Pedal.
  CreateShortCut "$SMSTARTUP\PYT.lnk" "$INSTDIR\PYT.exe" "--no-browser --minimized" "$INSTDIR\PYT.exe" 0 SW_SHOWMINIMIZED "" "PYT – Punch Your Time"
SectionEnd

; Wer das Häkchen beim Autostart bei einer erneuten Installation entfernt, will ihn nicht mehr.
; Zur Sicherheit am Schluss noch einmal nachsehen.
Section "-AutostartAufräumen"
  Call AutostartAufraeumen
SectionEnd

Function AutostartAufraeumen
  ${IfNot} ${SectionIsSelected} ${SecAutostart}
    !insertmacro DeleteSurely "$SMSTARTUP\PYT.lnk"
  ${EndIf}
FunctionEnd

Function .onInit
  ; Bei einer erneuten Installation bleibt ein vorhandener Autostart angekreuzt.
  IfFileExists "$SMSTARTUP\PYT.lnk" 0 +2
    SectionSetFlags ${SecAutostart} ${SF_SELECTED}

  ; Für die stille Einrichtung auf vielen Computern (PYT-Setup.exe /S ...):
  ;   /AUTOSTART=1  PYT bei der Anmeldung starten      /AUTOSTART=0  nicht
  ;   /DESKTOP=0    keine Verknüpfung auf dem Desktop  /DESKTOP=1    mit
  ;   /LANGUAGE=de  Einrichtung auf Deutsch           /LANGUAGE=en  auf Englisch
  ${GetParameters} $R0
  ClearErrors
  ${GetOptions} $R0 "/LANGUAGE=" $R1
  IfErrors language_done
    StrCmp $R1 "de" 0 +2
      StrCpy $LANGUAGE ${LANG_GERMAN}
    StrCmp $R1 "en" 0 +2
      StrCpy $LANGUAGE ${LANG_ENGLISH}
  language_done:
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

  !insertmacro DeleteSurely "$SMPROGRAMS\PYT.lnk"
  !insertmacro DeleteSurely "$DESKTOP\PYT.lnk"
  !insertmacro DeleteSurely "$SMSTARTUP\PYT.lnk"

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
