[Setup]
AppId=SaurabhStationeryDesktop06
AppName=Saurabh Stationery
AppVersion=0.6
AppVerName=Saurabh Stationery 0.6
VersionInfoVersion=0.6.0.0
DefaultDirName={localappdata}\Programs\Saurabh Stationery 0.6
DefaultGroupName=Saurabh Stationery 0.6
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
SetupIconFile=dist\shop.ico
UninstallDisplayIcon={app}\shop.ico
OutputDir=output
OutputBaseFilename=Saurabh-Stationery-Setup-0.6
Compression=lzma2/fast
SolidCompression=yes
CloseApplications=no
RestartApplications=no
InfoBeforeFile=upgrade.txt

[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"
Name: autostart; Description: "Start the shop service when I sign in"; Flags: unchecked

[Files]
Source: "dist\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Saurabh Stationery 0.6"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"""; WorkingDir: "{app}"; IconFilename: "{app}\shop.ico"
Name: "{userdesktop}\Saurabh Stationery 0.6"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"""; WorkingDir: "{app}"; IconFilename: "{app}\shop.ico"; Tasks: desktopicon
Name: "{group}\Practice 0.6"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"" --practice"; WorkingDir: "{app}"; IconFilename: "{app}\shop.ico"
Name: "{group}\Stop shop service 0.6"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"" --stop"; WorkingDir: "{app}"
Name: "{group}\Stop practice 0.6"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"" --practice --stop"; WorkingDir: "{app}"
Name: "{userstartup}\Saurabh Stationery 0.6"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"" --quiet"; WorkingDir: "{app}"; Tasks: autostart

[Run]
Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"""; WorkingDir: "{app}"; Description: "Open Saurabh Stationery 0.6"; Flags: postinstall nowait skipifsilent
