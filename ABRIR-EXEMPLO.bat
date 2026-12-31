@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (py -3 abrir.py --exemplo) else (python abrir.py --exemplo)
if errorlevel 1 (
  echo.
  echo Se apareceu que o Python nao foi encontrado, abra esta pasta no Claude e diga: instale o Python.
  pause
)
