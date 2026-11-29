[Setup]
AppId={{85A2C314-067C-456B-BDA2-F0B2156DB012}
AppName=Cantoria
AppVersion=0.2.0
AppPublisher=AllForOne
DefaultDirName=E:\AFO
DefaultGroupName=Cantoria
PrivilegesRequired=lowest
OutputDir=..\release
OutputBaseFilename=Cantoria-0.2.0-Setup
Compression=lzma2
SolidCompression=yes
UninstallDisplayIcon={app}\Cantoria.exe
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
[Files]
Source: "..\Programs\Cantoria-0.2.0\*"; DestDir: "{app}\Programs\Cantoria-0.2.0"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "..\Cantoria.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\TrainingM.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\Vocalis.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\AFHub.exe"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{group}\Cantoria"; Filename: "{app}\Cantoria.exe"
Name: "{group}\AF Hub"; Filename: "{app}\AFHub.exe"
[Run]
Filename: "{app}\Cantoria.exe"; Description: "Abrir Cantoria"; Flags: nowait postinstall skipifsilent
