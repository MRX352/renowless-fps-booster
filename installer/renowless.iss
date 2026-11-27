[Setup]
AppId=Renowless.FPSBooster
AppName=Renowless FPS Booster
AppVersion=1.1
AppPublisher=Renowless
DefaultDirName={localappdata}\Programs\Renowless FPS Booster
DefaultGroupName=Renowless FPS Booster
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist
OutputBaseFilename=RenowlessFPSBooster_Setup
SetupIconFile=..\assets\renowless.ico
UninstallDisplayIcon={app}\RenowlessFPSBooster.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na área de trabalho"; Flags: unchecked

[Files]
Source: "..\dist\RenowlessFPSBooster.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Renowless FPS Booster"; Filename: "{app}\RenowlessFPSBooster.exe"
Name: "{group}\Desinstalar Renowless FPS Booster"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Renowless FPS Booster"; Filename: "{app}\RenowlessFPSBooster.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\RenowlessFPSBooster.exe"; Description: "Abrir Renowless FPS Booster"; Flags: nowait postinstall skipifsilent
