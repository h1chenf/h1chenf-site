@echo off
rem Real frame rate, shown in the window. Keys are listed at the bottom of the picture.
set "G="
for /d %%d in ("%~dp0..\..\..\*") do if exist "%%d\clau\Godot_v4.7.2-stable_win64.exe" set "G=%%d\clau\Godot_v4.7.2-stable_win64.exe"
if not defined G (
  echo Godot_v4.7.2-stable_win64.exe not found
  pause
  exit /b 1
)
start "" "%G%" --main-pack "%~dp0stage.pck" res://bench.tscn -- --orig "%~dp0orig.pck"
