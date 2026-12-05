@echo off
title Pronote Modder
chcp 65001 >nul <nul
:start
cls
powershell -NoProfile -Command "Get-Content 'scripts\banner.txt' | ForEach-Object { Write-Host $_ -ForegroundColor Green }"
echo.
powershell -NoProfile -Command "Write-Host '  Choose a theme ' -NoNewline; Write-Host ([char]0x2193)"
echo.
python scripts\build.py
pause
goto start