; Instalador Inno Setup para LQO - Little- Química Orgánica
[Setup]
AppId={{9A7B5E2C-4F1D-4C8A-8E3B-6D2F9A1C5E01}}
AppName=LQO - Química Orgánica Didáctica
AppVersion=2.0.0
AppPublisher=kevin ramirez
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
DefaultDirName={autopf}\LQO
UsePreviousAppDir=no
DisableDirPage=no
DefaultGroupName=LQO
SetupIconFile=assets\icon.ico
WizardImageFile=assets\wizard.bmp
WizardSmallImageFile=assets\wizard_small.bmp
OutputDir=Output
OutputBaseFilename=LQO-Setup
Compression=lzma2
SolidCompression=yes
ChangesAssociations=yes
UninstallDisplayIcon={app}\assets\icon.ico

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear acceso directo en el Escritorio"; GroupDescription: "Accesos directos:"

[Dirs]
Name: "{app}\libros_pdf"; Permissions: users-modify

[Files]
Source: "dist\LQO\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; Copia explícita de icon.ico en {app}\assets\ (PyInstaller 6 guarda datas en _internal\assets\)
Source: "assets\icon.ico"; DestDir: "{app}\assets"; Flags: ignoreversion

[Icons]
Name: "{group}\LQO - Química Orgánica"; Filename: "{app}\LQO.exe"; WorkingDir: "{app}"; IconFilename: "{app}\assets\icon.ico"
Name: "{group}\Desinstalar LQO"; Filename: "{uninstallexe}"
Name: "{autodesktop}\LQO"; Filename: "{app}\LQO.exe"; WorkingDir: "{app}"; IconFilename: "{app}\assets\icon.ico"; Tasks: desktopicon

[Registry]
; Asociar archivos .lqo para abrir con doble clic
Root: HKA; Subkey: "Software\Classes\.lqo"; ValueType: string; ValueName: ""; ValueData: "LQO.Project"; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\LQO.Project"; ValueType: string; ValueName: ""; ValueData: "Proyecto LQO de Química Orgánica"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\LQO.Project\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\assets\icon.ico,0"
Root: HKA; Subkey: "Software\Classes\LQO.Project\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\LQO.exe"" ""%1"""

[Run]
Filename: "{app}\LQO.exe"; WorkingDir: "{app}"; Description: "Iniciar LQO ahora"; Flags: nowait postinstall skipifsilent
