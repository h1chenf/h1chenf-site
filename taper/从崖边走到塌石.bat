@echo off
rem Five film-look test rooms joined end to end: cliff edge, stairs, foot of the cliff (two rooms), ruined pavilion, rockfall. Walk right to the end; you can walk back too. Runs with the Forward+ renderer for this launch only; project settings are not changed.
rem Between rooms a black rock sweeps across the screen, a different rock at each door; going down the stairs it cuts straight over. Change --chain in the last line to --chain=black for the plain fade to black.
rem Keys are shown on screen. 0 render switches and frame cost, 5 6 pick, 7 toggle, 8 quality tier, 9 measure. Esc pause and quit.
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
echo Preparing, the first time takes a minute or two...
"%G%" --headless --path "%~dp0." --import >nul 2>&1
start "" "%G%" --path "%~dp0." --rendering-method forward_plus -- --room=edge --chain --film-tier=1
