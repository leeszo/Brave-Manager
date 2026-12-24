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

python "%~dp0fundo.py" %*
set "ERR=%ERRORLEVEL%"

rem Se foi usado com arquivo/argumentos (ex.: arrastar e soltar), pausa para ler a mensagem.
if not "%~1"=="" (
  echo.
  pause
)
exit /b %ERR%
