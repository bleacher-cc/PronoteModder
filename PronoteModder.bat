@echo off
chcp 65001 >nul <nul
cls
echo.
echo.
echo [92m    ___                     __        __  ___        __   __
echo   / _ \_______  ___  ___  / /____   /  ^|/  /__  ___/ /__/ /__ ____
echo  / ___/ __/ _ \/ _ \/ _ \/ __/ -_) / / ^|_/ / _ \/ _  / _  / -_) __/
echo /_/  /_/  \___/_//_/\___/\__/\__/ /_/  /_/\___/\_,_/\_,_/\__/_/[0m
echo.
echo  Choose a theme:
echo.
echo   1) Gray            6) OLED Black
echo   2) Pink           7) Electric Blue
echo   3) Blue           8) Red
echo   4) Green          9) Orange
echo   5) Purple        10) Cyan
echo.
set /p choice="[?] Enter a number -> "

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

if not defined theme (
    echo Invalid choice.
    pause
    goto end
)

python scripts\build.py %theme%

:end
pause