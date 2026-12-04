; Kutu's installer (Inno Setup 6). build_exe.bat runs it; by hand:
;   ISCC /DAppVersion=1.0.0 installer\kutu.iss
;
; - Installs for the current user only: no admin prompt (%LOCALAPPDATA%\Programs\Kutu).
; - As few clicks as possible: one page (desktop shortcut, ticked), the progress bar, Finish (Launch Kutu, ticked).
; - Uninstalling removes everything Kutu made: the app, its helpers, history, logs and settings.
;   Only the videos/music people downloaded stay (Downloads\Kutu by default): those are theirs.
; - Kutu's own updater runs this with /SILENT /SUPPRESSMSGBOXES /NORESTART /UPDATE: a progress window only,
;   waits for Kutu to close, installs, starts Kutu again.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
; Never change AppId: Windows uses it to recognise an existing Kutu (updates, uninstall entry)
AppId={{5C80F45D-18EE-433F-9815-93ECAFFC7809}
AppName=Kutu
AppVersion={#AppVersion}
AppVerName=Kutu {#AppVersion}
AppPublisher=Kutu contributors
AppPublisherURL=https://github.com/MMT-ElectriX/kutu
AppSupportURL=https://github.com/MMT-ElectriX/kutu/issues
AppUpdatesURL=https://github.com/MMT-ElectriX/kutu/releases
VersionInfoVersion={#AppVersion}
PrivilegesRequired=lowest
DefaultDirName={autopf}\Kutu
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableWelcomePage=yes
DisableReadyPage=yes
UsePreviousTasks=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
WizardStyle=modern
SetupIconFile=..\assets\kutu.ico
UninstallDisplayIcon={app}\Kutu.exe
UninstallDisplayName=Kutu
OutputDir=..\dist
OutputBaseFilename=Kutu-Setup-{#AppVersion}
Compression=lzma2/max
SolidCompression=yes
ShowLanguageDialog=auto

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "portuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"

[CustomMessages]
english.KutuOpen=Kutu is open. Quit it first (tray icon, right-click, Quit Kutu), then click OK.
turkish.KutuOpen=Kutu açık. Önce kapat (bildirim alanındaki simge, sağ tık, Kutu'dan çık), sonra Tamam'a tıkla.
spanish.KutuOpen=Kutu está abierto. Ciérralo primero (icono de la bandeja, clic derecho, Salir de Kutu) y luego haz clic en Aceptar.
portuguese.KutuOpen=O Kutu está aberto. Feche-o primeiro (ícone da bandeja, botão direito, Sair do Kutu) e clique em OK.
french.KutuOpen=Kutu est ouvert. Quittez-le d'abord (icône de la zone de notification, clic droit, Quitter Kutu), puis cliquez sur OK.
russian.KutuOpen=Kutu открыт. Сначала закройте его (значок в трее, правая кнопка, Выйти из Kutu), затем нажмите OK.

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[InstallDelete]
; each version replaces the previous one's files completely (nothing stale left behind)
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\Kutu\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Kutu"; Filename: "{app}\Kutu.exe"
Name: "{autodesktop}\Kutu"; Filename: "{app}\Kutu.exe"; Tasks: desktopicon

[Registry]
; Kutu's settings live here; created empty so the uninstaller knows to remove it
Root: HKCU; Subkey: "Software\Kutu"; Flags: uninsdeletekey

[Run]
Filename: "{app}\Kutu.exe"; Description: "{cm:LaunchProgram,Kutu}"; Flags: nowait postinstall skipifsilent
; after an update from inside Kutu, Kutu comes back by itself
Filename: "{app}\Kutu.exe"; Flags: nowait; Check: IsUpdate

[UninstallDelete]
; everything Kutu created at runtime: helpers (yt-dlp, FFmpeg, Deno), history, thumbnails, logs, temp work
Type: filesandordirs; Name: "{localappdata}\Kutu"
Type: filesandordirs; Name: "{app}"

[Code]
function IsUpdate(): Boolean;
var
  i: Integer;
begin
  Result := False;
  for i := 1 to ParamCount do
    if CompareText(ParamStr(i), '/UPDATE') = 0 then
      Result := True;
end;

{ Kutu holds this mutex while it runs. An update waits for Kutu to finish closing; otherwise ask. }
function KutuClosed(): Boolean;
var
  waited: Integer;
begin
  waited := 0;
  while CheckForMutexes('KutuAppMutex') do
  begin
    if IsUpdate() and (waited < 30000) then
    begin
      Sleep(250);
      waited := waited + 250;
    end
    else if SuppressibleMsgBox(CustomMessage('KutuOpen'), mbInformation, MB_OKCANCEL, IDCANCEL) = IDCANCEL then
    begin
      Result := False;
      exit;
    end;
  end;
  Result := True;
end;

function InitializeSetup(): Boolean;
begin
  Result := KutuClosed();
end;

function InitializeUninstall(): Boolean;
begin
  Result := KutuClosed();
end;
