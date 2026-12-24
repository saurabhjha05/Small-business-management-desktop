[Setup]
AppId=SaurabhStationeryDesktop06
AppName=Saurabh Stationery
AppVersion=0.6.3
AppVerName=Saurabh Stationery 0.6.3
VersionInfoVersion=0.6.3.0
DefaultDirName={localappdata}\Programs\Saurabh Stationery 0.6
DefaultGroupName=Saurabh Stationery 0.6
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
SetupIconFile=dist\shop.ico
UninstallDisplayIcon={app}\stationery.ico
OutputDir=output
OutputBaseFilename=Saurabh-Stationery-Setup-0.6.3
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

Source: "dist\shop.ico"; DestDir: "{app}"; DestName: "stationery.ico"; Flags: ignoreversion
Source: "dist\shop.ico"; DestDir: "{app}"; DestName: "stationery-063.ico"; Flags: ignoreversion

[Icons]
Name: "{group}\Saurabh Stationery 0.6.3"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"""; WorkingDir: "{app}"; IconFilename: "{app}\stationery-063.ico"
Name: "{userdesktop}\Saurabh Stationery 0.6"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"""; WorkingDir: "{app}"; IconFilename: "{app}\stationery-063.ico"; Tasks: desktopicon
Name: "{group}\Practice 0.6.3"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"" --practice"; WorkingDir: "{app}"; IconFilename: "{app}\stationery-063.ico"
Name: "{group}\Stop shop service 0.6.3"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"" --stop"; WorkingDir: "{app}"
Name: "{group}\Stop practice 0.6.3"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"" --practice --stop"; WorkingDir: "{app}"
Name: "{userstartup}\Saurabh Stationery 0.6"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"" --quiet"; WorkingDir: "{app}"; Tasks: autostart

[Run]
Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"""; WorkingDir: "{app}"; Description: "Open Saurabh Stationery 0.6.3"; Flags: postinstall nowait skipifsilent

[Code]
function StopShop(Port, Practice: String): Boolean;
var
  Client: Variant;
  Base, Info: String;
begin
  Result := True;
  Base := 'http://127.0.0.1:' + Port;
  try
    Client := CreateOleObject('WinHttp.WinHttpRequest.5.1');
    Client.SetProxy(1);
    Client.SetTimeouts(1000, 1000, 2000, 3000);
    Client.Open('GET', Base + '/version', False);
    Client.Send('');
    if Client.Status <> 200 then Exit;
    Info := Client.ResponseText;
    if (Pos('{"version": "0.6', Info) <> 1) or
       (Pos('"installed": true, "practice": ' + Practice + '}', Info) = 0) then Exit;
    Result := False;
    Client.Open('POST', Base + '/stopDesktop', False);
    Client.SetRequestHeader('Origin', Base);
    Client.SetRequestHeader('X-Shop', 'local');
    Client.Send('{}');
    Result := Client.Status = 200;
    if Result then Sleep(1500);
  except
    Log(GetExceptionMessage);
  end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  if not FileExists(ExpandConstant('{app}\launcher.pyw')) then Exit;
  if not (StopShop('8741', 'false') and StopShop('8745', 'true')) then
    Result := 'Please stop the shop and practice services from the Start menu and try again.';
end;
