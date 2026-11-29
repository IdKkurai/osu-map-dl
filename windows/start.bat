@echo off
cd /d "%~dp0.."
where py >nul 2>nul && (py osu_map_dl.py %*) || (python osu_map_dl.py %*)
pause
