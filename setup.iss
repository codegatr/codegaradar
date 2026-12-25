#define AppName "CODEGA RADAR - BOT"
#ifndef Version
#define Version "4.16.0"
#endif
#define Program "CODEGA-RADAR-BOT-" + Version + ".exe"
#ifndef Payload
#define Payload "..\..\outputs"
#endif

[Setup]
AppId={{219E0069-03DE-45DC-A50D-E48B79BC5E02}
AppName={#AppName}
AppVersion={#Version}
AppVerName={#AppName} {#Version}
AppPublisher=CODEGA
AppPublisherURL=https://github.com/codegatr/codegaradar
AppSupportURL=https://github.com/codegatr/codegaradar/issues
AppUpdatesURL=https://github.com/codegatr/codegaradar/releases/latest
VersionInfoVersion={#Version}.0
VersionInfoDescription=CODEGA RADAR - BOT Kurulum Sihirbazı
VersionInfoCompany=CODEGA
VersionInfoProductName={#AppName}
DefaultDirName={localappdata}\Programs\CodegaRadar
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
DisableDirPage=no
DisableWelcomePage=no
DisableReadyPage=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
MinVersion=10.0
WizardStyle=modern dark polar includetitlebar
WizardSizePercent=116
WizardImageFile=setup-side.png
WizardSmallImageFile=setup-small.png
SetupIconFile=codega.ico
UninstallDisplayIcon={app}\codega.ico
UninstallDisplayName={#AppName}
CloseApplications=no
RestartApplications=no
OutputDir={#Payload}
OutputBaseFilename=CODEGA-RADAR-BOT-Kurulum-{#Version}
Compression=lzma2/fast
SolidCompression=yes
SetupLogging=no
UsePreviousTasks=yes
AllowNoIcons=no

[Languages]
Name: "tr"; MessagesFile: "compiler:Languages\Turkish.isl"

[Messages]
SetupWindowTitle=%1 Kurulum Sihirbazı
WelcomeLabel1=CODEGA RADAR - BOT
WelcomeLabel2=Windows için Spot işlem terminali   •   {#Version}%n%nPiyasa hareketlerini, emir defterini ve işlem sonuçlarını aynı ekranda izleyin.%n%nPiyasayı izlemek için API anahtarı gerekmez. Kurulum mevcut ayarlarınızı korur ve gerçek işlem başlatmaz.
ClickNext=Devam etmek için İleri düğmesine tıklayın.
ButtonNext=İ&leri
ButtonBack=&Geri
ButtonInstall=&Yükle
ButtonFinish=&Bitir
SelectDirLabel3=Program dosyaları aşağıdaki klasöre yüklenecek.
SelectDirBrowseLabel=Klasörü değiştirmek için Göz at düğmesini kullanın.
SelectTasksDesc=Kısayolları seçin
SelectTasksLabel2=Başlat menüsüne uygulama ve kullanım kılavuzu eklenir. İsterseniz aşağıdaki kısayolları da oluşturabilirsiniz.
ReadyLabel1=CODEGA RADAR - BOT yüklemeye hazır.
ReadyLabel2a=Ayarları değiştirmek için Geri, kurulumu başlatmak için Yükle düğmesine tıklayın.
ReadyLabel2b=Kurulumu başlatmak için Yükle düğmesine tıklayın.
FinishedHeadingLabel=Kurulum tamamlandı
FinishedLabel=CODEGA RADAR - BOT artık Başlat menüsünde.%n%nUygulama izleme modunda açılır. Gerçek emirler yalnızca işlem oturumunu başlattığınızda gönderilir.%n%nBaşka bir sürüm çalışıyorsa mevcut takibi tamamladıktan sonra yeni sürümü açın.

[Tasks]
Name: "desktopicon"; Description: "Masaüstüne CODEGA RADAR - BOT kısayolu ekle"
Name: "report"; Description: "Başlat menüsüne 24 saatlik kâr ve zarar raporunu ekle"

[Files]
Source: "{#Payload}\Dogrulama.html"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Payload}\{#Program}"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Payload}\Kilavuz.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "codega.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Sanal Strateji Raporu"; Filename: "{app}\Dogrulama.html"
Name: "{group}\Spot Cüzdan"; Filename: "{app}\{#Program}"; Parameters: "--wallet"; WorkingDir: "{app}"; IconFilename: "{app}\codega.ico"
Name: "{group}\{#AppName}"; Filename: "{app}\{#Program}"; WorkingDir: "{app}"; IconFilename: "{app}\codega.ico"
Name: "{group}\24 Saatlik Kâr ve Zarar"; Filename: "{app}\{#Program}"; Parameters: "--report"; WorkingDir: "{app}"; IconFilename: "{app}\codega.ico"; Tasks: report
Name: "{group}\Kullanım Kılavuzu"; Filename: "{app}\Kilavuz.txt"
Name: "{userdesktop}\{#AppName}"; Filename: "{app}\{#Program}"; WorkingDir: "{app}"; IconFilename: "{app}\codega.ico"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "CODEGA RADAR - BOT"; Flags: uninsdeletevalue

[Run]
Filename: "{app}\{#Program}"; WorkingDir: "{app}"; Description: "CODEGA RADAR - BOT uygulamasını aç"; Flags: nowait postinstall skipifsilent; Check: CanLaunch

[Code]
function CanLaunch: Boolean;
begin
  Result := not FileExists(ExpandConstant('{localappdata}\AksoyRadar\terminal.lock'));
end;
