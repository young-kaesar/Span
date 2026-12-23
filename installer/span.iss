; Makes dist\Span-Setup.exe out of dist\Span, with Inno Setup 6. From the project's root folder:
;     iscc /DVersion=1.0.0 installer\span.iss

[Setup]
; Never change it: it's how a new version finds the one to replace
AppId={{14D32F90-D68C-4977-B69E-B26E5CB16897}
AppName=Span
AppVersion={#Version}
AppPublisher=young-kaesar
AppPublisherURL=https://github.com/young-kaesar/Span
; For the current user only, so it doesn't ask for an administrator
PrivilegesRequired=lowest
DefaultDirName={autopf}\Span
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; Span hides in the tray when it's asked to close, which would leave its files in use during an update
CloseApplications=force
SetupIconFile=span.ico
UninstallDisplayIcon={app}\Span.exe
WizardStyle=modern
SolidCompression=yes
OutputDir=..\dist
OutputBaseFilename=Span-Setup

[InstallDelete]
; Leftovers of the previous version
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\Span\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; Flags: unchecked

[Icons]
Name: "{autoprograms}\Span"; Filename: "{app}\Span.exe"
Name: "{autodesktop}\Span"; Filename: "{app}\Span.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Span.exe"; Description: "{cm:LaunchProgram,Span}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/F /IM Span.exe"; Flags: runhidden; RunOnceId: "CloseSpan"
