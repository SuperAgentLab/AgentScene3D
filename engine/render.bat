@echo off
setlocal
cd /d "%~dp0"
if not defined BLENDER set "BLENDER=C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
if not exist "%BLENDER%" (
  echo Blender not found: "%BLENDER%"
  echo Install Blender 5.3, or set BLENDER to the full path of blender.exe
  if not defined NOPAUSE pause
  exit /b 1
)
for %%F in (*.blend) do "%BLENDER%" -b --factory-startup "%%F" --python-exit-code 3 -P render.py -- %*
set "RC=%ERRORLEVEL%"
if not defined NOPAUSE pause
exit /b %RC%
