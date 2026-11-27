; installer.iss
; Inno Setup script for MicroIntegrated_ObjectDetector
; Compile with:  ISCC.exe installer.iss
; Or open this file in the Inno Setup IDE and press Build.

[Setup]
AppName=MicroIntegrated ObjectDetector
AppVersion=1.0.0
AppPublisher=Micro Integrated Semiconductor Systems Pvt. Ltd.
AppPublisherURL=https://www.microintegrated.in
DefaultDirName={autopf}\MicroIntegrated_ObjectDetector
DefaultGroupName=MicroIntegrated ObjectDetector
OutputDir=installer_output
OutputBaseFilename=MicroIntegrated_ObjectDetector_Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
SetupIconFile=assets\logo.png

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Include the full PyInstaller one-dir output
Source: "dist\MicroIntegrated_ObjectDetector\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\MicroIntegrated ObjectDetector"; Filename: "{app}\MicroIntegrated_ObjectDetector.exe"
Name: "{group}\{cm:UninstallProgram,MicroIntegrated ObjectDetector}"; Filename: "{uninstallexe}"
Name: "{commondesktop}\MicroIntegrated ObjectDetector"; Filename: "{app}\MicroIntegrated_ObjectDetector.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\MicroIntegrated_ObjectDetector.exe"; Description: "{cm:LaunchProgram,MicroIntegrated ObjectDetector}"; Flags: nowait postinstall skipifsilent
