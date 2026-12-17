;-- Instalador de IBD-TECH Gestion de Ventas (Inno Setup 6) --
[Setup]
AppId={{B7C0D1E2-4F5A-4A6B-9C3D-1BD7EC400001}
AppName=IBD-TECH Gestión de Ventas
AppVersion=1.4.1
AppPublisher=IBD-TECH
DefaultDirName={autopf}\IBD-TECH
DefaultGroupName=IBD-TECH
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=instalador
OutputBaseFilename=IBD-TECH-Instalador
SetupIconFile=web\favicon.ico
UninstallDisplayIcon={app}\IBD-TECH.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear un acceso directo en el Escritorio"; GroupDescription: "Accesos directos:"

[Files]
Source: "dist\IBD-TECH\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\IBD-TECH Gestión de Ventas"; Filename: "{app}\IBD-TECH.exe"
Name: "{autodesktop}\IBD-TECH Gestión de Ventas"; Filename: "{app}\IBD-TECH.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\IBD-TECH.exe"; Description: "Abrir IBD-TECH Gestión de Ventas"; Flags: nowait postinstall skipifsilent
