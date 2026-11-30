#ifndef SourceRoot
  #error Falta SourceRoot
#endif
#ifndef OutputDir
  #define OutputDir "."
#endif
[Setup]
AppId={{AF0A11F0-2026-4020-AF02-0123456789AB}
AppName=Training M y AF Hub
AppVersion=0.2.1
AppPublisher=AllForOne
PrivilegesRequired=lowest
DefaultDirName={userpf}\AllForOne Ecosystem
DefaultGroupName=AllForOne
DisableProgramGroupPage=yes
UsePreviousAppDir=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#OutputDir}
OutputBaseFilename=TrainingM-AFHub-0.2.1-Setup
Compression=lzma2/fast
SolidCompression=no
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
UninstallDisplayIcon={app}\TrainingM.exe
LicenseFile={#SourceRoot}\LICENSE
[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
[Tasks]
Name: "desktopicon"; Description: "Crear accesos directos en el escritorio"; GroupDescription: "Accesos directos:"
[Files]
Source: "{#SourceRoot}\TrainingM.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#SourceRoot}\AFHub.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#SourceRoot}\Programs\AFRuntime-0.2.1\*"; DestDir: "{app}\Programs\AFRuntime-0.2.1"; Excludes: "datos\*,data\*"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#SourceRoot}\Documentation\*"; DestDir: "{app}\Documentation"; Flags: ignoreversion recursesubdirs
Source: "{#SourceRoot}\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#SourceRoot}\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{autoprograms}\Training M"; Filename: "{app}\TrainingM.exe"; WorkingDir: "{app}"
Name: "{autoprograms}\AF Hub"; Filename: "{app}\AFHub.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\Training M"; Filename: "{app}\TrainingM.exe"; WorkingDir: "{app}"; Tasks: desktopicon
Name: "{autodesktop}\AF Hub"; Filename: "{app}\AFHub.exe"; WorkingDir: "{app}"; Tasks: desktopicon
[Run]
Filename: "{app}\TrainingM.exe"; Description: "Abrir Training M"; Flags: nowait postinstall skipifsilent
; No se incluye UninstallDelete: se conservan data/ y los datos creados por el usuario.
