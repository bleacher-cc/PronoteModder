@echo off
chcp 65001 >nul <nul
color 0A
cls
echo    ___                     __        __  ___        __   __
echo   / _ \_______  ___  ___  / /____   /  ^|/  /__  ___/ /__/ /__ ____
echo  / ___/ __/ _ \/ _ \/ _ \/ __/ -_) / / ^|_/ / _ \/ _  / _  / -_) __/
echo /_/  /_/  \___/_//_/\___/\__/\__/ /_/  /_/\___/\_,_/\_,_/\__/_/
echo.
echo  Pronote Modder - Build a theme
echo.
echo  Choose a theme:
echo   1) Gray
echo   2) Pink
echo   3) Blue
echo   4) Green
echo   5) Purple
echo   6) OLED Black
echo   7) Electric Blue
echo   8) Red
echo   9) Orange
echo  10) Cyan
echo   0) Launch GUI
echo.
set /p choice="Enter number: "

if "%choice%"=="1" set theme=gray
if "%choice%"=="2" set theme=pink
if "%choice%"=="3" set theme=blue
if "%choice%"=="4" set theme=green
if "%choice%"=="5" set theme=purple
if "%choice%"=="6" set theme=oled
if "%choice%"=="7" set theme=electric_blue
if "%choice%"=="8" set theme=red
if "%choice%"=="9" set theme=orange
if "%choice%"=="10" set theme=cyan

if "%choice%"=="0" (
    python scripts\pronote_modder.py
    goto end
)

if not defined theme (
    echo Invalid choice.
    pause
    goto end
)

python scripts\build_theme.py %theme%

:end
pause