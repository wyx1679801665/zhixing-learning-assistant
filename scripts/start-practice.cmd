@echo off
setlocal
set "APP=%LOCALAPPDATA%\Programs\ZhixingAI"
if not "%~1"=="" set "APP=%~1"
if not exist "%APP%\scripts\ZhixingAI.marker" (
 echo Please specify the installed ZhixingAI folder as the first argument.
 pause
 exit /b 1
)
set "ZHIXING_OPEN_RUBRIC_BINDINGS=1"
set "ZHIXING_OPEN_RUBRIC_PUBLICATION=1"
powershell.exe -NoProfile -Command "$exe = Join-Path $env:APP (([string][char]0x77e5)+[char]0x884c+[char]0x542f+[char]0x52a8+'.exe'); Start-Process -FilePath $exe -WorkingDirectory $env:APP -WindowStyle Hidden"
endlocal
