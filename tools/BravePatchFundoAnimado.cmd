@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
  echo Python nao encontrado no PATH. Instale o Python 3 em https://www.python.org/downloads/
  echo.
  pause
  exit /b 1
)

python "%~dp0patch.py" %*
set "ERR=%ERRORLEVEL%"
echo.
if not "%BRAVEPATCH_NOPAUSE%"=="1" pause
exit /b %ERR%
