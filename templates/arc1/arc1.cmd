@echo off
setlocal
set "PWVAR=%ARC1_PASSWORD_VAR%"
if "%PWVAR%"=="" (
  echo ARC1_PASSWORD_VAR is not set 1>&2
  exit /b 1
)
for /f "tokens=2,*" %%a in ('reg query HKCU\Environment /v "%PWVAR%" 2^>nul ^| findstr /i /b /c:"    %PWVAR% "') do set "SAP_PASSWORD=%%b"
npx -y arc-1@1.11.0 %*
