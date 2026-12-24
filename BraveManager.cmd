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

python "%~dp0tools\manager.py" %*
set "ERR=%ERRORLEVEL%"

rem Sem argumentos: menu interativo -> pausa para ler a saida.
if "%~1"=="" (
  echo.
  pause
)
exit /b %ERR%
