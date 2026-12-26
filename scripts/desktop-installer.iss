; Compile with ISCC /DPayloadDir="absolute candidate directory" desktop-installer.iss
#ifndef PayloadDir
  #error PayloadDir is required
#endif
#ifndef Launcher
  #define Launcher "desktop-launch.pyw"
#endif
#ifndef InstallerName
  #define InstallerName "Zhixing-Setup-Trial"
#endif
#ifndef AppReleaseVersion
  #define AppReleaseVersion "0.1.0"
#endif
[Setup]
#ifdef AIRelease
AppId={{43231A90-D1CA-4D43-8482-46C3A8B8A863}
AppName=知行学习平台
Uninstallable=not IsVerification
DefaultDirName={localappdata}\Programs\ZhixingAI
DefaultGroupName=知行学习平台
#else
AppId={{B907DB65-AF61-4913-9B94-46BD6B916F95}
AppName=知行学习助手（试用版）
DefaultDirName={localappdata}\Programs\Zhixing
DefaultGroupName=知行
#endif
AppVersion={#AppReleaseVersion}
PrivilegesRequired=lowest
ArchitecturesAllowed=x64os
ArchitecturesInstallIn64BitMode=x64os
DisableDirPage=no
OutputDir=..\output\installer
OutputBaseFilename={#InstallerName}
Compression=zip/1
SolidCompression=no
WizardStyle=modern
UninstallDisplayIcon={app}\runtime\pythonw.exe
CloseApplications=yes

#ifdef AIRelease
[Types]
Name: "standard"; Description: "推荐安装（含本机模型）"
Name: "light"; Description: "轻量安装（使用云端或已有 Ollama）"
Name: "custom"; Description: "自定义安装"; Flags: iscustom
[Components]
Name: "base"; Description: "知行基础服务、课程、测验、文档处理和 AI 管理"; Types: standard light custom; Flags: fixed
Name: "localai"; Description: "本地答疑体验组件（Ollama 与 Qwen3 0.6B）"; Types: standard
Name: "speech"; Description: "本地语音转写模型（Whisper tiny）"; Types: standard
Name: "embedding"; Description: "中文语义检索模型（BGE small）"; Types: standard
#endif
[Tasks]
#ifdef AIRelease
Name: lan; Description: "额外创建局域网服务器快捷方式（仅可信专用网络）"; Flags: unchecked
#endif
Name: desktopicon; Description: "创建桌面快捷方式"

[Files]
#ifdef AIRelease
Source: "{#PayloadDir}\知行启动.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PayloadDir}\local-ai\*"; DestDir: "{app}\local-ai"; Flags: ignoreversion recursesubdirs; Components: localai
Source: "{#PayloadDir}\models\whisper-tiny\*"; DestDir: "{app}\models\whisper-tiny"; Flags: ignoreversion recursesubdirs; Components: speech
Source: "{#PayloadDir}\models\embeddings\*"; DestDir: "{app}\models\embeddings"; Flags: ignoreversion recursesubdirs; Components: embedding
#endif
Source: "{#PayloadDir}\runtime\*"; Excludes: "*.pyc,__pycache__\*"; DestDir: "{app}\runtime"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#PayloadDir}\backend\*"; DestDir: "{app}\backend"; Excludes: "data\*,__pycache__\*,*.pyc"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#PayloadDir}\frontend\*"; DestDir: "{app}\frontend"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#PayloadDir}\docs\*"; DestDir: "{app}\docs"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#PayloadDir}\scripts\*"; DestDir: "{app}\scripts"; Excludes: "__pycache__\*,*.pyc"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#PayloadDir}\release.json"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
#ifdef AIRelease
Name: "{group}\知行"; Filename: "{app}\知行启动.exe"; WorkingDir: "{app}"; Check: not IsVerification
Name: "{autodesktop}\知行学习平台"; Filename: "{app}\知行启动.exe"; Check: not IsVerification; WorkingDir: "{app}"; Tasks: desktopicon
Name: "{group}\知行局域网服务"; Filename: "{app}\知行启动.exe"; Parameters: "--lan"; Tasks: lan; Check: not IsVerification
[Run]
Filename: "{app}\知行启动.exe"; Description: "启动知行"; Flags: postinstall nowait skipifsilent
#else
Name: "{group}\知行"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\scripts\{#Launcher}"""; WorkingDir: "{app}"
Name: "{autodesktop}\知行"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\scripts\{#Launcher}"""; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\scripts\{#Launcher}"""; Description: "启动知行"; Flags: postinstall nowait skipifsilent

#endif
; User data is outside {app}. No UninstallDelete entries for user data.

[Languages]
Name: "chinesesimplified"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"

#ifdef AIRelease
[Code]
function IsVerification: Boolean;
begin
  Result := ExpandConstant('{param:VERIFY|0}') = '1';
end;
#endif
