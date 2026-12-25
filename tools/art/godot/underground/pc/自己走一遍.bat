@echo off
rem Walk through the rooms in stage.pck. Opens in a window, F toggles full screen. Left / Right to run, hold Shift to go slower, Esc to quit.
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
start "" "%G%" --main-pack "%~dp0stage.pck"
