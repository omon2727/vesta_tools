@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

where pyinstaller >nul 2>&1
if errorlevel 1 (
    echo [ОШИБКА] PyInstaller не найден. Установи:
    echo pip install pyinstaller
    pause
    exit /b 1
)

if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo Сборка VestaTools.exe...
pyinstaller --noconfirm VestaTools.spec

if errorlevel 1 (
    echo [ОШИБКА] Сборка не удалась!
    pause
    exit /b 1
)

echo Готово: dist\VestaTools.exe
pause