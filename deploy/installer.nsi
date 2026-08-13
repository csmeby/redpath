; RedPath Agent Installer with Configuration Wizard

Name "RedPath Agent"
OutFile "RedPathAgent-Setup.exe"
InstallDir "$PROGRAMFILES\RedPathAgent"
RequestExecutionLevel admin

; Modern UI Settings
!include "MUI2.nsh"
!include "FileFunc.nsh"
!include "LogicLib.nsh"

; Installer Pages
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "LICENSE.txt"

; Custom Configuration Page
Page custom ConfigPageCreate ConfigPageLeave

!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

; Uninstaller Pages
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "English"

; Variables for configuration
Var APIKey
Var ScanInterval

; Custom Page Controls
Var hwndAPIKey
Var hwndScanInterval

Function ConfigPageCreate
    !insertmacro MUI_HEADER_TEXT "RedPath Agent Configuration" "Enter your agent settings"
    
    nsDialogs::Create 1018
    Pop $0
    
    ${If} $0 == error
        Abort
    ${EndIf}
    
    ; API Key Label and Input
    ${NSD_CreateLabel} 0 0 100% 12u "API Key (required):"
    Pop $0
    ${NSD_CreateText} 0 13u 100% 12u ""
    Pop $hwndAPIKey
    ${NSD_SetText} $hwndAPIKey "rp_"
    
    ; Scan Interval Label and Dropdown
    ${NSD_CreateLabel} 0 35u 100% 12u "Scan Interval (seconds):"
    Pop $0
    ${NSD_CreateDropList} 0 48u 100% 12u ""
    Pop $hwndScanInterval
    
    ; Add scan interval options
    ${NSD_CB_AddString} $hwndScanInterval "300 (5 minutes)"
    ${NSD_CB_AddString} $hwndScanInterval "1800 (30 minutes)"
    ${NSD_CB_AddString} $hwndScanInterval "3600 (1 hour)"
    ${NSD_CB_AddString} $hwndScanInterval "10800 seconds (3 hours)"
    ${NSD_CB_AddString} $hwndScanInterval "21600 seconds (6 hours)"
    ${NSD_CB_AddString} $hwndScanInterval "43200 seconds (12 hours)"
    ${NSD_CB_AddString} $hwndScanInterval "86400 seconds (24 hours)"
    ${NSD_CB_SelectString} $hwndScanInterval "300 (5 minutes)"
    
    ; Info text
    ${NSD_CreateLabel} 0 105u 100% 20u "Note: The API key can be obtained from your RedPath admin dashboard.$\nThe agent will run as a Windows service and start automatically."
    Pop $0
    SetCtlColors $0 "" "${MUI_BGCOLOR}"
    
    nsDialogs::Show
FunctionEnd

Function ConfigPageLeave
    ; Get values from form
    ${NSD_GetText} $hwndAPIKey $APIKey
    ${NSD_GetText} $hwndScanInterval $ScanInterval
    
    ; Validate API key
    ${If} $APIKey == ""
        MessageBox MB_OK|MB_ICONEXCLAMATION "API Key is required!"
        Abort
    ${EndIf}
    
    ; Extract numeric value from dropdown selection
    ${Select} $ScanInterval
        ${Case} "60 (1 minute)"
            StrCpy $ScanInterval "60"
        ${Case} "300 (5 minutes)"
            StrCpy $ScanInterval "300"
        ${Case} "600 (10 minutes)"
            StrCpy $ScanInterval "600"
        ${Case} "1800 (30 minutes)"
            StrCpy $ScanInterval "1800"
        ${Case} "3600 (1 hour)"
            StrCpy $ScanInterval "3600"
    ${EndSelect}
    
FunctionEnd

Section "Install"
    SetOutPath "$INSTDIR"
    
    ; Copy agent executable
    File "redpath-agent.exe"
    
    ; Generate config.json with user input
    DetailPrint "Creating configuration file..."
    
    ; Generate unique agent ID
    ${GetTime} "" "" "" $0 $1 $2 $3 $4 $5 $6
    ${GetUUID} $7
    StrCpy $AgentID $7
    
    ; Write config.json
    FileOpen $0 "$INSTDIR\config.json" w
    FileWrite $0 "{$\n"
    FileWrite $0 '  "scan_interval": $ScanInterval,$\n'
    FileWrite $0 '  "agent_id": "$AgentID",$\n'
    FileWrite $0 '  "api_key": "$APIKey"$\n'
    FileWrite $0 "}$\n"
    FileClose $0
    
    DetailPrint "Configuration saved"
    
    ; Create logs directory
    CreateDirectory "$APPDATA\RedPathAgent\logs"
    
    ; Install as Windows Service
    DetailPrint "Installing Windows Service..."
    nsExec::ExecToLog 'sc.exe create "RedPathAgent" binPath= "$INSTDIR\redpath-agent.exe" start= auto DisplayName= "RedPath Security Agent"'
    nsExec::ExecToLog 'sc.exe description "RedPathAgent" "RedPath Security Monitoring Agent"'
    nsExec::ExecToLog 'sc.exe failure "RedPathAgent" reset= 86400 actions= restart/5000/restart/10000/restart/30000'
    
    ; Add to startup (fallback)
    WriteRegStr HKLM "SOFTWARE\Microsoft\Windows\CurrentVersion\Run" "RedPathAgent" "$INSTDIR\redpath-agent.exe"
    
    ; Start the service
    DetailPrint "Starting RedPath Agent service..."
    nsExec::ExecToLog 'net start RedPathAgent'
    
    ; Create uninstaller
    WriteUninstaller "$INSTDIR\Uninstall.exe"
    
    ; Add to Add/Remove Programs
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\RedPathAgent" "DisplayName" "RedPath Agent"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\RedPathAgent" "UninstallString" "$INSTDIR\Uninstall.exe"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\RedPathAgent" "DisplayIcon" "$INSTDIR\redpath-agent.exe"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\RedPathAgent" "DisplayVersion" "1.0.0"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\RedPathAgent" "Publisher" "RedPath Security"
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\RedPathAgent" "NoModify" 1
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\RedPathAgent" "NoRepair" 1
    
    ; Calculate install size
    ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
    IntFmt $0 "0x%08X" $0
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\RedPathAgent" "EstimatedSize" "$0"
    
SectionEnd

Section "Uninstall"
    ; Stop and remove service
    DetailPrint "Stopping RedPath Agent service..."
    nsExec::ExecToLog 'net stop RedPathAgent'
    Sleep 2000
    nsExec::ExecToLog 'sc.exe delete "RedPathAgent"'
    
    ; Remove startup registry
    DeleteRegValue HKLM "SOFTWARE\Microsoft\Windows\CurrentVersion\Run" "RedPathAgent"
    
    ; Remove files
    Delete "$INSTDIR\redpath-agent.exe"
    Delete "$INSTDIR\config.json"
    Delete "$INSTDIR\Uninstall.exe"
    RMDir "$INSTDIR"
    
    ; Remove logs
    RMDir /r "$APPDATA\RedPathAgent"
    
    ; Remove uninstall registry
    DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\RedPathAgent"
SectionEnd

; Helper function to generate UUID
!macro GetUUID OUTPUT
    !define UUID_SYSTEM "uuidgen"
    !define UUID_TEMP_FILE "$PLUGINSDIR\uuid.tmp"
    
    CreateDirectory "$PLUGINSDIR"
    nsExec::ExecToLog '"${UUID_SYSTEM}" > "${UUID_TEMP_FILE}"'
    FileOpen $0 "${UUID_TEMP_FILE}" r
    FileRead $0 ${OUTPUT}
    FileClose $0
    Delete "${UUID_TEMP_FILE}"
    
    ; Trim whitespace
    ${Trim} ${OUTPUT} ${OUTPUT}
!macroend
!define GetUUID "!insertmacro GetUUID"