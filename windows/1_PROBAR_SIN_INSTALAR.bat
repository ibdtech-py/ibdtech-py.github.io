@echo off
title IBD-TECH - Probar
cd /d "%~dp0"
call :buscar_python
if not defined PY goto :sinpython
echo Preparando (solo la primera vez necesita Internet)...
%PY% -m pip install --quiet openpyxl reportlab
if errorlevel 1 (
  echo.
  echo No se pudieron instalar los componentes. Revisa tu conexion a Internet y vuelve a intentar.
  pause
  exit /b 1
)
start "" %PYW% app.py
exit /b 0

:buscar_python
set PY=
set PYW=
py -3 --version >nul 2>&1 && (set PY=py -3) && (set PYW=pyw -3)
if not defined PY python --version >nul 2>&1 && (set PY=python) && (set PYW=pythonw)
exit /b 0

:sinpython
echo No encuentro Python. Instalalo desde https://www.python.org/downloads/
echo IMPORTANTE: marca la casilla "Add python.exe to PATH" al instalar.
pause
exit /b 1
