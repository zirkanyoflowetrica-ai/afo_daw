[Setup]
AppId={{F984FA05-9400-4EBA-9B61-81A0E0D62026}
AppName=AF Hub
AppVersion=0.5.0
AppPublisher=AllForOne
VersionInfoDescription=Tu biblioteca musical · Cantoria y AllForOne
DefaultDirName={localappdata}\Programs\AF Hub
DefaultGroupName=AF Hub
PrivilegesRequired=lowest
UsePreviousAppDir=yes
DisableProgramGroupPage=yes
DisableWelcomePage=no
WizardStyle=modern
WizardSizePercent=115,110
WizardImageFile=assets\wizard.bmp
WizardSmallImageFile=assets\wizard-small.bmp
WizardImageStretch=yes
WizardImageBackColor=$161110
SetupIconFile=assets\AFHub.ico
UninstallDisplayIcon={app}\AFHub.exe
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\release
OutputBaseFilename=AFHub-0.5.0-Setup
Compression=lzma2/fast
SolidCompression=no
LicenseFile=..\LICENSE
CloseApplications=yes
RestartApplications=no
[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
[Messages]
es.WelcomeLabel1=Tu música empieza aquí.
es.WelcomeLabel2=AF Hub reúne Cantoria y AllForOne en una biblioteca sencilla.%n%nInstala el launcher y elige después qué programa quieres instalar o abrir. Este paquete incluye ambos programas para instalarlos sin conexión.%n%nTus aplicaciones existentes, proyectos y ajustes se conservan.
es.FinishedHeadingLabel=Tu espacio musical está listo.
es.FinishedLabel=AF Hub se ha instalado. Abre tu biblioteca para empezar a cantar o producir música.
[Tasks]
Name: "desktopicon"; Description: "Añadir AF Hub al escritorio"; GroupDescription: "Accesos directos:"; Flags: unchecked
[Files]
Source: "..\AFHub.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\Programs\AFHub-0.5.0\*"; DestDir: "{app}\Programs\AFHub-0.5.0"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "..\HubCatalog\*"; DestDir: "{app}\HubCatalog"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "..\HubPackages\*"; DestDir: "{app}\HubPackages"; Flags: ignoreversion nocompression
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{autoprograms}\AF Hub"; Filename: "{app}\AFHub.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\AF Hub"; Filename: "{app}\AFHub.exe"; WorkingDir: "{app}"; Tasks: desktopicon
[Run]
Filename: "{app}\AFHub.exe"; Description: "Abrir mi biblioteca musical"; WorkingDir: "{app}"; Flags: nowait postinstall skipifsilent
