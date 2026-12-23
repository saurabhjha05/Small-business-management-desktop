[Setup]
AppId=SaurabhStationeryDesktop06
AppName=Saurabh Stationery
AppVersion=0.6.2
AppVerName=Saurabh Stationery 0.6.2
VersionInfoVersion=0.6.2.0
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
OutputBaseFilename=Saurabh-Stationery-Setup-0.6.2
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

Source: "{code:IconSource}"; DestDir: "{app}"; DestName: "stationery-062.ico"; Flags: external ignoreversion; Check: ImportLogo

[Icons]
Name: "{group}\Saurabh Stationery 0.6.2"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"""; WorkingDir: "{app}"; IconFilename: "{code:ShortcutLogo}"
Name: "{userdesktop}\Saurabh Stationery 0.6"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"""; WorkingDir: "{app}"; IconFilename: "{code:ShortcutLogo}"; Tasks: desktopicon
Name: "{group}\Practice 0.6.2"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"" --practice"; WorkingDir: "{app}"; IconFilename: "{code:ShortcutLogo}"
Name: "{group}\Stop shop service 0.6.2"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"" --stop"; WorkingDir: "{app}"
Name: "{group}\Stop practice 0.6.2"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"" --practice --stop"; WorkingDir: "{app}"
Name: "{userstartup}\Saurabh Stationery 0.6"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"" --quiet"; WorkingDir: "{app}"; Tasks: autostart

[Run]
Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\launcher.pyw"""; WorkingDir: "{app}"; Description: "Open Saurabh Stationery 0.6.2"; Flags: postinstall nowait skipifsilent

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
  Result := (Copy(Bytes, 1, 4) = #0#0#1#0) and
    (Ord(Bytes[5]) + 256 * Ord(Bytes[6]) > 0) and
    (6 + 16 * (Ord(Bytes[5]) + 256 * Ord(Bytes[6])) < LengthOnDisk);
end;

procedure TryLogo(Path: String);
begin
  if LogoPage.Values[0] <> '' then Exit;
  if ValidLogo(Path) then LogoPage.Values[0] := Path;
end;

procedure FindAttachment(Dir: String);
begin
  TryLogo(Dir + '\Saurabh-Stationery(2).ico');
  TryLogo(Dir + '\Saurabh-Stationery (2).ico');
end;

procedure InitializeWizard;
begin
  LogoPage := CreateInputFilePage(wpSelectDir, 'Original shop logo',
    'Choose the icon for Saurabh Stationery',
    'Check that the box shows Saurabh-Stationery(2).ico. If it is blank or the file was renamed, click Browse to select your icon. A blank box keeps the current logo.');
  LogoPage.Add('Shop logo (.ico)', 'Windows icons (*.ico)|*.ico', '.ico');
  FindAttachment(ExpandConstant('{src}'));
  FindAttachment(ExpandConstant('{%USERPROFILE}\Downloads'));
  FindAttachment(ExpandConstant('{userdesktop}'));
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
  Result := (CompareText(LogoPage.Values[0], ExpandConstant('{app}\stationery-062.ico')) <> 0) and
    ValidLogo(LogoPage.Values[0]) and
    (CompareText(LogoPage.Values[0], ExpandConstant('{app}\stationery.ico')) <> 0);
end;


function ShortcutLogo(Param: String): String;
begin
  { A new icon path also refreshes the Windows shell cache on upgrades. }
  Result := ExpandConstant('{app}\stationery-062.ico');
  if not FileExists(Result) then Result := ExpandConstant('{app}\stationery.ico');
end;
