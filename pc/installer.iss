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
UninstallDisplayIcon={app}\PocketMCR.exe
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
Source: "..\dist\PocketMCR.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\pocketmc-tail.exe"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{autoprograms}\Pocket MC R"; Filename: "{app}\PocketMCR.exe"
Name: "{autodesktop}\Pocket MC R"; Filename: "{app}\PocketMCR.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\PocketMCR.exe"; Flags: nowait runasoriginaluser skipifnotsilent
Filename: "{app}\PocketMCR.exe"; Description: "Pocket MCR PC'yi şimdi aç"; Flags: nowait postinstall skipifsilent
[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/f /im pocketmc-tail.exe"; Flags: runhidden; RunOnceId: "StopSide"
Filename: "{sys}\taskkill.exe"; Parameters: "/f /im PocketMCR.exe"; Flags: runhidden; RunOnceId: "StopApp"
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
var D: String;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    D := ExpandConstant('{localappdata}\PocketMCR');
    if DirExists(D) then
      if MsgBox('Pocket MC R kaldırıldı.' + #13#10 + #13#10 + 'Sunucu dünyalarınız, ayarlarınız, indirilen Java ve oyun dosyaları da silinsin mi?' + #13#10 + D + #13#10 + #13#10 + 'EVET: her şey silinir (dünyalar dahil, geri alınamaz)' + #13#10 + 'HAYIR: veriler kalır, yeniden kurunca devam edersiniz', mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
        DelTree(D, True, True, True);
  end;
end;
