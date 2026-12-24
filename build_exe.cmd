@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

python -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name "Brave Manager" ^
  --icon "assets\icon.ico" ^
  --add-data "assets;assets" ^
  --paths "." ^
  app_main.py

if errorlevel 1 (
  echo.
  echo Build falhou.
  pause
  exit /b 1
)

echo.
echo Pronto: dist\Brave Manager.exe
pause
