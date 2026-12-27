@echo off
rem Three looks of one street. Keys 1 2 3 switch the look, Esc to stop or quit.
set "G="
set "N=Godot_v4.7.2-stable_win64.exe"
if exist "%~dp0%N%" set "G=%~dp0%N%"
if not defined G for /d %%d in ("%~dp0..\..\..\*" "%USERPROFILE%\DesktopStaging\*" "%USERPROFILE%\Desktop\*") do if exist "%%d\clau\%N%" set "G=%%d\clau\%N%"
if not defined G for %%p in (%N%) do if not "%%~$PATH:p"=="" set "G=%%~$PATH:p"
if not defined G (
  echo %N% not found. Put it next to this file and try again.
  pause
  exit /b 1
)
rem Import first, so a fresh copy or an update always starts with current files.
echo Preparing, a few seconds...
"%G%" --headless --path "%~dp0." --import >nul 2>&1
start "" "%G%" --path "%~dp0." -- --room=street
