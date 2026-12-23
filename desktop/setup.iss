[Setup]
AppId=SaurabhStationeryDesktop06
AppName=Saurabh Stationery
AppVersion=0.6.1
AppVerName=Saurabh Stationery 0.6.1
VersionInfoVersion=0.6.1.0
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
OutputBaseFilename=Saurabh-Stationery-Setup-0.6.1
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

Source: "dist\shop.ico"; DestDir: "{app}"; DestName: "stationery.ico"; Flags: onlyifdoesntexist
Source: "{code:IconSource}"; DestDir: "{app}"; DestName: "stationery.ico"; Flags: external ignoreversion; Check: ImportLogo

[Icons]
Name: "{group}\Saurabh Stationery 0.6.1"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"""; WorkingDir: "{app}"; IconFilename: "{app}\stationery.ico"
Name: "{userdesktop}\Saurabh Stationery 0.6"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"""; WorkingDir: "{app}"; IconFilename: "{app}\stationery.ico"; Tasks: desktopicon
Name: "{group}\Practice 0.6.1"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"" --practice"; WorkingDir: "{app}"; IconFilename: "{app}\stationery.ico"
Name: "{group}\Stop shop service 0.6.1"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"" --stop"; WorkingDir: "{app}"
Name: "{group}\Stop practice 0.6.1"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"" --practice --stop"; WorkingDir: "{app}"
Name: "{userstartup}\Saurabh Stationery 0.6"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"" --quiet"; WorkingDir: "{app}"; Tasks: autostart

[Run]
Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"""; WorkingDir: "{app}"; Description: "Open Saurabh Stationery 0.6.1"; Flags: postinstall nowait skipifsilent

[Code]
var
  LogoPage: TInputFileWizardPage;

function ValidLogo(Path: String): Boolean;
var
  Bytes: AnsiString;
  LengthOnDisk: Integer;
begin
  Result := False;
  if (Path = '') or (CompareText(ExtractFileExt(Path), '.ico') <> 0) then Exit;
  if not FileSize(Path, LengthOnDisk) then Exit;
  if (LengthOnDisk < 22) or (LengthOnDisk > 4194304) then Exit;
  if not LoadStringFromFile(Path, Bytes) then Exit;
  Result := Copy(Bytes, 1, 4) = #0#0#1#0;
end;

procedure TryLogo(Path: String);
begin
  if LogoPage.Values[0] <> '' then Exit;
  if ValidLogo(Path) then LogoPage.Values[0] := Path;
end;

procedure FindLogo(Dir: String);
begin
  TryLogo(Dir + '\Saurabh-Stationery(1).ico');
  TryLogo(Dir + '\Saurabh-Stationery (1).ico');
  TryLogo(Dir + '\Saurabh-Stationery.ico');
end;

procedure InitializeWizard;
begin
  LogoPage := CreateInputFilePage(wpSelectDir, 'Original shop logo',
    'Choose the icon for Saurabh Stationery',
    'Select your original Saurabh Stationery .ico file. The app will keep a copy for the sidebar, browser tab and Windows shortcuts. Leave blank to keep the existing icon.');
  LogoPage.Add('Shop logo (.ico)', 'Windows icons (*.ico)|*.ico', '.ico');
  FindLogo(ExpandConstant('{src}'));
  FindLogo(ExpandConstant('{%USERPROFILE}\Downloads'));
  FindLogo(ExpandConstant('{userdesktop}'));
  FindLogo(ExpandConstant('{localappdata}\Programs\Saurabh Stationery'));
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if CurPageID <> LogoPage.ID then Exit;
  if LogoPage.Values[0] = '' then Exit;
  Result := ValidLogo(LogoPage.Values[0]);
  if not Result then MsgBox('Please select a valid .ico file, or clear the box to keep the current logo.', mbError, MB_OK);
end;

function IconSource(Param: String): String;
begin
  Result := LogoPage.Values[0];
  if Result = '' then Result := ExpandConstant('{src}\Saurabh-Stationery.ico');
end;

function ImportLogo: Boolean;
begin
  Result := ValidLogo(LogoPage.Values[0]) and
    (CompareText(LogoPage.Values[0], ExpandConstant('{app}\stationery.ico')) <> 0);
end;
