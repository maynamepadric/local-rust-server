; Pocket MCR PC kurulum sihirbazı (Inno Setup 6). Yönetici izni gerekmez; kullanıcı klasörüne kurulur.
#define AppName "Pocket MC R"
#define AppVer "1.4.2"
[Setup]
AppId={{6C1F2B7E-5D3A-4B8E-9A41-7E0C2B6D9F10}
AppName={#AppName}
AppVersion={#AppVer}
AppPublisher=Pocket MCR
DefaultDirName={localappdata}\Programs\Pocket MC R
DefaultGroupName=Pocket MC R
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\out
OutputBaseFilename=PocketMCR-{#AppVer}-Setup
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\PocketMCR-PC.exe
LicenseFile=terms-tr.txt
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes
[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"
[Tasks]
Name: "desktopicon"; Description: "Masaüstüne kısayol oluştur"; GroupDescription: "Ek görevler:"
[Files]
Source: "..\dist\PocketMCR-PC.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\pocketmc-tail.exe"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{autoprograms}\Pocket MC R"; Filename: "{app}\PocketMCR-PC.exe"
Name: "{autodesktop}\Pocket MC R"; Filename: "{app}\PocketMCR-PC.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\PocketMCR-PC.exe"; Description: "Pocket MCR PC'yi şimdi aç"; Flags: nowait postinstall skipifsilent
[Code]
procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    ForceDirectories(ExpandConstant('{localappdata}\PocketMCR'));
    SaveStringToFile(ExpandConstant('{localappdata}\PocketMCR\terms2.ok'), '1', False);
  end;
end;
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
    MsgBox('Sunucu dünyalarınız ve ayarlarınız silinmedi: ' + ExpandConstant('{localappdata}\PocketMCR') + #13#10 + 'Tamamen kaldırmak için o klasörü elle silebilirsiniz.', mbInformation, MB_OK);
end;
