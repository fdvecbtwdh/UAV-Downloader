; UAV Downloader NSIS installer definition.
;
; Build from the repository root after PyInstaller:
;   makensis /DPRODUCT_VERSION=4.0.0 /DSOURCE_DIR=<repo>\dist ^
;     /DOUTPUT_FILE=<repo>\dist\UAV_Browser_Setup.exe packaging\windows\UAV_Browser.nsi
;
; The installer deploys the same onedir build as the portable zip
; (UAV_Browser\UAV_Browser.exe + UAV_Browser\_internal\) directly under
; %LOCALAPPDATA%\Programs\UAV Downloader (per-user, no admin rights needed),
; creates Start Menu and optional Desktop shortcuts, and registers an
; uninstaller. The install directory stays writable by the user, so the
; built-in auto-updater can replace the folder after a restart.

Unicode true
ManifestDPIAware true
RequestExecutionLevel user

!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "x64.nsh"

!ifndef PRODUCT_VERSION
  !define PRODUCT_VERSION "4.0.0"
!endif
!ifndef SOURCE_DIR
  !define SOURCE_DIR "dist"
!endif
!ifndef OUTPUT_FILE
  !define OUTPUT_FILE "${SOURCE_DIR}\UAV_Browser_Setup.exe"
!endif

!define PRODUCT_NAME "UAV Downloader"
!define PRODUCT_EXE "UAV_Browser.exe"
!define PRODUCT_PUBLISHER "ALOS (Alos21750)"
!define PRODUCT_WEB_SITE "https://github.com/fdvecbtwdh/UAV-Downloader"
!define UNINSTALL_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\UAVDownloader"
!define APP_KEY "Software\UAVDownloader"
!define SHORTCUT_DIR "$SMPROGRAMS\UAV Downloader"
!define SHORTCUT_LINK "$SMPROGRAMS\UAV Downloader\UAV Downloader.lnk"
!define UNINSTALL_LINK "$SMPROGRAMS\UAV Downloader\Uninstall UAV Downloader.lnk"
!define DESKTOP_LINK "$DESKTOP\UAV Downloader.lnk"

Name "${PRODUCT_NAME} ${PRODUCT_VERSION}"
OutFile "${OUTPUT_FILE}"
InstallDir "$LOCALAPPDATA\Programs\UAV Downloader"
InstallDirRegKey HKCU "${APP_KEY}" "InstallDir"
BrandingText "${PRODUCT_NAME}"
ShowInstDetails show
ShowUninstDetails show
SetCompressor /SOLID lzma

VIProductVersion "${PRODUCT_VERSION}.0"
VIAddVersionKey "ProductName" "${PRODUCT_NAME}"
VIAddVersionKey "FileDescription" "${PRODUCT_NAME} Setup"
VIAddVersionKey "FileVersion" "${PRODUCT_VERSION}.0"
VIAddVersionKey "ProductVersion" "${PRODUCT_VERSION}.0"
VIAddVersionKey "CompanyName" "${PRODUCT_PUBLISHER}"
VIAddVersionKey "LegalCopyright" "Apache-2.0; see LICENSE and THIRD_PARTY_NOTICES.md"

!define MUI_ABORTWARNING
; Paths are relative to this script's directory (packaging/windows).
!define MUI_ICON "UAV_Browser.ico"
!define MUI_UNICON "UAV_Browser.ico"
!define MUI_FINISHPAGE_RUN "$INSTDIR\${PRODUCT_EXE}"
!define MUI_FINISHPAGE_RUN_TEXT "Run ${PRODUCT_NAME}"
!define MUI_PAGE_CUSTOMFUNCTION_LEAVE ValidateInstallDir

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "English"

LangString DESC_SecMain ${LANG_ENGLISH} "Install ${PRODUCT_NAME} for the current user."
LangString DESC_SecDesktop ${LANG_ENGLISH} "Create a desktop shortcut for ${PRODUCT_NAME}."

; Stop only the copy running from $INSTDIR. A portable copy started from another
; folder must keep running. The path is passed through the environment variable
; so spaces and other odd characters in $INSTDIR cannot break quoting.
!macro StopInstalledCopy
  System::Call 'Kernel32::SetEnvironmentVariable(t "UAV_INSTALL_EXE", t "$INSTDIR\${PRODUCT_EXE}")'
  ; Use WMI's ExecutablePath: a 32-bit installer's Get-Process cannot read the
  ; Path of 64-bit processes.
  nsExec::ExecToLog "powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -Command $\"$$procs = @(Get-CimInstance Win32_Process -Filter 'Name=''UAV_Browser.exe''' -ErrorAction SilentlyContinue | Where-Object ExecutablePath -ieq $$env:UAV_INSTALL_EXE); $$procs | ForEach-Object { Stop-Process -Id $$_.ProcessId -Force -ErrorAction Stop }; exit 0$\""
  Pop $0
  ${If} $0 != 0
    IfSilent +2 0
    MessageBox MB_ICONSTOP|MB_OK "Could not close the running ${PRODUCT_NAME} from $INSTDIR. Close it and try again."
    Abort
  ${EndIf}
!macroend

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_OK|MB_ICONSTOP "${PRODUCT_NAME} requires 64-bit Windows."
    Abort
  ${EndIf}
FunctionEnd

Function ValidateInstallDir
  ; Refuse silently mixing the app with an unrelated non-empty folder.
  ${If} ${FileExists} "$INSTDIR\*.*"
  ${AndIfNot} ${FileExists} "$INSTDIR\Uninstall.exe"
    MessageBox MB_OKCANCEL|MB_ICONEXCLAMATION "$INSTDIR is not empty and does not look like an existing ${PRODUCT_NAME} installation. Installing here may overwrite existing files. Continue?" IDOK +2
    Abort
  ${EndIf}
FunctionEnd

Section "Application" SecMain
  SectionIn RO
  SetOutPath "$INSTDIR"
  !insertmacro StopInstalledCopy
  ; Replace the previous onedir payload so removed files from an older build
  ; cannot linger; user-created files outside _internal are left untouched.
  RMDir /r "$INSTDIR\_internal"
  File /r "${SOURCE_DIR}\UAV_Browser\*.*"
  File "${SOURCE_DIR}\..\LICENSE"
  File "${SOURCE_DIR}\..\THIRD_PARTY_NOTICES.md"
  WriteUninstaller "$INSTDIR\Uninstall.exe"

  ; Start shortcuts and the finish-page launch in the user's Downloads folder,
  ; so the app's default relative "download" folder does not end up inside the
  ; install directory.
  ReadRegStr $R1 HKCU "Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders" "{374DE290-123F-4565-9164-39C4925E467B}"
  ${If} $R1 == ""
    StrCpy $R1 "$PROFILE\Downloads"
  ${Else}
    ExpandEnvStrings $R0 "$R1"
    StrCpy $R1 $R0
  ${EndIf}
  SetOutPath "$R1"

  CreateDirectory "${SHORTCUT_DIR}"
  CreateShortcut "${SHORTCUT_LINK}" "$INSTDIR\${PRODUCT_EXE}"
  CreateShortcut "${UNINSTALL_LINK}" "$INSTDIR\Uninstall.exe"
  WriteRegStr HKCU "${APP_KEY}" "InstallDir" "$INSTDIR"
  WriteRegStr HKCU "${APP_KEY}" "Version" "${PRODUCT_VERSION}"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayName" "${PRODUCT_NAME}"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayVersion" "${PRODUCT_VERSION}"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "Publisher" "${PRODUCT_PUBLISHER}"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "URLInfoAbout" "${PRODUCT_WEB_SITE}"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayIcon" "$INSTDIR\${PRODUCT_EXE}"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKCU "${UNINSTALL_KEY}" "QuietUninstallString" '"$INSTDIR\Uninstall.exe" /S'
  WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoRepair" 1
  ; Size of the installed executable only; avoids scanning user downloads that
  ; may live beside the app in an older install.
  FileOpen $0 "$INSTDIR\${PRODUCT_EXE}" r
  FileSeek $0 0 END $1
  FileClose $0
  IntOp $1 $1 / 1024
  WriteRegDWORD HKCU "${UNINSTALL_KEY}" "EstimatedSize" $1
SectionEnd

Section /o "Desktop shortcut" SecDesktop
  CreateShortcut "${DESKTOP_LINK}" "$INSTDIR\${PRODUCT_EXE}"
  WriteRegDWORD HKCU "${APP_KEY}" "DesktopShortcut" 1
SectionEnd

Section "Uninstall"
  !insertmacro StopInstalledCopy
  ; Remove updater leftovers, the installed onedir payload (_internal) and
  ; the entry documents.
  Delete "$INSTDIR\${PRODUCT_EXE}.new.part"
  Delete "$INSTDIR\${PRODUCT_EXE}.new"
  RMDir /r "$INSTDIR\_internal"
  Delete "$INSTDIR\${PRODUCT_EXE}"
  Delete "$INSTDIR\LICENSE"
  Delete "$INSTDIR\THIRD_PARTY_NOTICES.md"
  Delete "$INSTDIR\Uninstall.exe"
  ; Non-recursive on $INSTDIR: leave user-created files (e.g. a .uav-watcher
  ; state folder or an older default download folder) in place. Settings live
  ; under %APPDATA%\UAV Downloader and are untouched.
  RMDir "$INSTDIR"
  Delete "${SHORTCUT_LINK}"
  Delete "${UNINSTALL_LINK}"
  RMDir "${SHORTCUT_DIR}"
  ReadRegDWORD $0 HKCU "${APP_KEY}" "DesktopShortcut"
  ${If} $0 == 1
    Delete "${DESKTOP_LINK}"
  ${EndIf}
  DeleteRegKey HKCU "${UNINSTALL_KEY}"
  DeleteRegKey HKCU "${APP_KEY}"
SectionEnd

; Clear a stale desktop shortcut when an upgrade deselects that option.
Function .onInstSuccess
  ReadRegDWORD $1 HKCU "${APP_KEY}" "DesktopShortcut"
  SectionGetFlags ${SecDesktop} $0
  IntOp $0 $0 & ${SF_SELECTED}
  ${If} $0 == 0
  ${AndIf} $1 == 1
    Delete "${DESKTOP_LINK}"
    WriteRegDWORD HKCU "${APP_KEY}" "DesktopShortcut" 0
  ${EndIf}
FunctionEnd

!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
  !insertmacro MUI_DESCRIPTION_TEXT ${SecMain} $(DESC_SecMain)
  !insertmacro MUI_DESCRIPTION_TEXT ${SecDesktop} $(DESC_SecDesktop)
!insertmacro MUI_FUNCTION_DESCRIPTION_END
