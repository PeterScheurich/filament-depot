; Saved as UTF-8 with a byte order mark, so the compiler reads the German
; umlauts of the texts below correctly on every PC.
;
; Installer of Filament Depot for Windows (E-269), built with
; Inno Setup by installer/build.py:  ISCC /DAppVersion=0.9.0 /DQuelle=<bundle>
;
; One file that contains everything: the app, a Python of its own and the
; libraries. Nothing is fetched from anywhere while installing.
; Program:  {autopf}\Filament Depot          (replaced by every update)
; Data:     {commonappdata}\Filament Depot   (never touched; kept on uninstall)

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#ifndef Quelle
  #define Quelle "build\bundle"
#endif

[Setup]
AppId={{38580170-2593-4B2D-B39B-D846481C4548}
AppName=Filament Depot
AppVersion={#AppVersion}
AppPublisher=Filament Depot
DefaultDirName={autopf}\Filament Depot
DisableDirPage=yes
DefaultGroupName=Filament Depot
DisableProgramGroupPage=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=dist
OutputBaseFilename=Filament-Depot-{#AppVersion}-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName=Filament Depot {#AppVersion}
; the app icon (E-110) for the setup file, the list of apps and the start
; menu (O-93: the installed app had none). filament-depot.ico is made
; from app/static/icons/icon-512.png (16-256 px).
SetupIconFile=filament-depot.ico
UninstallDisplayIcon={app}\filament-depot.ico
CloseApplications=no

[Languages]
Name: "de"; MessagesFile: "compiler:Languages\German.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
de.ModusTitel=Wer soll die App nutzen?
de.ModusText=Das lässt sich später ändern, indem dieses Programm noch einmal ausgeführt wird.%n%nIm Heimnetz erreichen die App alle Geräte im selben Netz wie dieser PC – das Internet nicht. Geöffnet wird nur der Zugang zur App (ein Port), nicht deine Dateien oder andere Programme. Ein Laptop, der auch in fremde Netze geht (Hotel, Café), ist dort ebenso für andere Gäste erreichbar; dann besser „Nur an diesem PC“ wählen oder die Anmeldung einschalten.
de.NurPC=Nur an diesem PC
de.Heimnetz=Auch andere Geräte im Heimnetz (z. B. das Smartphone)
de.PortText=Port (nur ändern, wenn 8000 schon belegt ist):
de.PortFehler=Bitte eine Zahl zwischen 1024 und 65535 eintragen.
de.Oeffnen=Filament Depot öffnen
de.JetztOeffnen=Filament Depot jetzt im Browser öffnen
de.Einrichten=Die App wird eingerichtet und gestartet. Das kann beim ersten Mal eine Minute dauern …
de.EinrichtenFehler=Das Programm ist kopiert, aber die App ließ sich nicht einrichten oder starten.%n%nDer Grund steht in:%n%1
en.ModusTitel=Who is going to use the app?
en.ModusText=This can be changed later by running this program again.%n%nIn the home network every device in the same network as this PC can reach the app – the internet cannot. Only the way to the app (one port) is opened, not your files or other programs. A laptop that also joins other networks (hotel, café) can be reached there by other guests as well; then better choose "Only on this PC" or switch the login on.
en.NurPC=Only on this PC
en.Heimnetz=Other devices in the home network as well (e.g. the phone)
en.PortText=Port (only change it if 8000 is already taken):
en.PortFehler=Please enter a number between 1024 and 65535.
en.Oeffnen=Open Filament Depot
en.JetztOeffnen=Open Filament Depot in the browser now
en.Einrichten=Setting up and starting the app. The first time this can take a minute …
en.EinrichtenFehler=The program has been copied, but the app could not be set up or started.%n%nThe reason is in:%n%1

[Files]
Source: "{#Quelle}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "filament-depot.ico"; DestDir: "{app}"; Flags: ignoreversion

[InstallDelete]
; an update must not leave files of the old version behind
Type: filesandordirs; Name: "{app}\app"
Type: filesandordirs; Name: "{app}\python"

[INI]
Filename: "{commonappdata}\Filament Depot\einstellungen.ini"; Section: "server"; Key: "host"; String: "{code:Host}"
Filename: "{commonappdata}\Filament Depot\einstellungen.ini"; Section: "server"; Key: "port"; String: "{code:Port}"
Filename: "{app}\Filament Depot.url"; Section: "InternetShortcut"; Key: "URL"; String: "http://localhost:{code:Port}/"
Filename: "{app}\Filament Depot.url"; Section: "InternetShortcut"; Key: "IconFile"; String: "{app}\filament-depot.ico"
Filename: "{app}\Filament Depot.url"; Section: "InternetShortcut"; Key: "IconIndex"; String: "0"

[Icons]
Name: "{group}\{cm:Oeffnen}"; Filename: "{app}\Filament Depot.url"; IconFilename: "{app}\filament-depot.ico"

[Run]
; setting up and starting happens in [Code] (Einrichten), which notices a failure
; the address itself, not the .url file: opening the shortcut made Windows
; write into the Favorites folder in the setup's name, which Defender's
; controlled folder access reports as blocked (O-93)
Filename: "http://localhost:{code:Port}/"; Description: "{cm:JetztOeffnen}"; Flags: postinstall shellexec nowait skipifsilent

[UninstallRun]
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\aufgabe.ps1"" -Aktion entfernen"; Flags: runhidden waituntilterminated; RunOnceId: "AufgabeEntfernen"

[UninstallDelete]
Type: files; Name: "{app}\Filament Depot.url"
Type: files; Name: "{app}\filament-depot.ico"
Type: filesandordirs; Name: "{app}\app"
Type: filesandordirs; Name: "{app}\python"

[Code]
var
  ModusSeite: TInputOptionWizardPage;
  PortSeite: TInputQueryWizardPage;

function Vorhanden(Schluessel, Vorgabe: String): String;
begin
  { what the installation chose last time - an update keeps it }
  Result := GetIniString('server', Schluessel, Vorgabe,
    ExpandConstant('{commonappdata}\Filament Depot\einstellungen.ini'));
end;

procedure InitializeWizard;
begin
  ModusSeite := CreateInputOptionPage(wpWelcome, CustomMessage('ModusTitel'), '',
    CustomMessage('ModusText'), True, False);
  ModusSeite.Add(CustomMessage('NurPC'));
  ModusSeite.Add(CustomMessage('Heimnetz'));
  if Vorhanden('host', '127.0.0.1') = '0.0.0.0' then
    ModusSeite.SelectedValueIndex := 1
  else
    ModusSeite.SelectedValueIndex := 0;
  PortSeite := CreateInputQueryPage(ModusSeite.ID, CustomMessage('ModusTitel'), '', '');
  PortSeite.Add(CustomMessage('PortText'), False);
  PortSeite.Values[0] := Vorhanden('port', '8000');
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  Zahl: Integer;
begin
  Result := True;
  if CurPageID = PortSeite.ID then
  begin
    Zahl := StrToIntDef(Trim(PortSeite.Values[0]), 0);
    if (Zahl < 1024) or (Zahl > 65535) then
    begin
      MsgBox(CustomMessage('PortFehler'), mbError, MB_OK);
      Result := False;
    end;
  end;
end;

function Host(Param: String): String;
begin
  if ModusSeite.SelectedValueIndex = 1 then Result := '0.0.0.0' else Result := '127.0.0.1';
end;

function Port(Param: String): String;
begin
  Result := Trim(PortSeite.Values[0]);
end;

function HeimnetzSchalter(Param: String): String;
begin
  if ModusSeite.SelectedValueIndex = 1 then Result := '-Heimnetz' else Result := '';
end;

function Aufgabe(Parameter: String): Boolean;
var
  Code: Integer;
begin
  Result := Exec('powershell.exe', '-NoProfile -ExecutionPolicy Bypass -File "' + ExpandConstant('{app}\aufgabe.ps1') + '" ' + Parameter,
    '', SW_HIDE, ewWaitUntilTerminated, Code) and (Code = 0);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  { after the files are copied: set up the task (and the firewall rule),
    start the app - and say so if that did not work, instead of ending
    with a browser that finds nothing }
  if CurStep = ssPostInstall then
  begin
    WizardForm.StatusLabel.Caption := CustomMessage('Einrichten');
    if not (Aufgabe('-Aktion einrichten -Port ' + Port('') + ' ' + HeimnetzSchalter('')) and Aufgabe('-Aktion starten -Port ' + Port(''))) then
      { one line: a line that begins with a bracket would be read as a section }
      MsgBox(FmtMessage(CustomMessage('EinrichtenFehler'), [ExpandConstant('{commonappdata}\Filament Depot\einrichtung.log')]), mbError, MB_OK);
  end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
begin
  { an update: stop the running app first, otherwise its files are in use }
  Result := '';
  if FileExists(ExpandConstant('{app}\aufgabe.ps1')) then
    Exec('powershell.exe', '-NoProfile -ExecutionPolicy Bypass -File "' + ExpandConstant('{app}\aufgabe.ps1') + '" -Aktion stoppen',
      '', SW_HIDE, ewWaitUntilTerminated, Code);
end;
