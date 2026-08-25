; pos_installer.iss
; Inno Setup script. Produces a single POS_Setup.exe that installs the
; app with no Python/dependencies required on the target machine.
;
; Requires Inno Setup (free): https://jrsoftware.org/isdl.php
; Compile with build_installer.bat, or open this file in the Inno Setup
; Compiler and click Build.
;
; Data location note: the app stores its database/logs/backups under
; %APPDATA%\MyCompany\POS (see app/utilities/config.py), NOT under the
; install folder. That means:
;   - Uninstalling this app does NOT delete business data.
;   - Reinstalling/upgrading does NOT touch existing business data.
; This matches feature-spec section 19 (never lose data during upgrade).

#define MyAppName "POS"
#define MyAppVersion "1.0"
#define MyAppPublisher "MyCompany"
#define MyAppExeName "POS.exe"

[Setup]
AppId={{8F3B6C2E-4A6D-4B7E-9C1A-POS0001APPID}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=installer_output
OutputBaseFilename=POS_Setup
Compression=lzma
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\{#MyAppExeName}
PrivilegesRequired=admin

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop icon"; GroupDescription: "Additional icons:"

[Files]
Source: "dist\POS\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent

; Business data intentionally lives outside {app} (see header note), so
; there is no [UninstallDelete] entry removing it - uninstalling only
; removes the installed program files, never the database/logs/backups.
