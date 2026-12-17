@echo off
title IBD-TECH - Crear programa (.exe)
cd /d "%~dp0"
set PY=
py -3 --version >nul 2>&1 && set PY=py -3
if not defined PY python --version >nul 2>&1 && set PY=python
if not defined PY (
  echo No encuentro Python. Instalalo desde https://www.python.org/downloads/
  echo IMPORTANTE: marca la casilla "Add python.exe to PATH" al instalar.
  pause
  exit /b 1
)
echo [1/3] Instalando herramientas (necesita Internet esta vez)...
%PY% -m pip install --upgrade pip >nul 2>&1
%PY% -m pip install pyinstaller openpyxl reportlab
if errorlevel 1 goto :error
echo.
echo [2/3] Creando el programa...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
%PY% -m PyInstaller --noconfirm --clean --windowed --name IBD-TECH --icon web\favicon.ico --add-data "web;web" --collect-submodules reportlab --hidden-import openpyxl app.py
if errorlevel 1 goto :error
echo.
echo [3/3] Listo.
echo El programa esta en: %~dp0dist\IBD-TECH\IBD-TECH.exe
echo Para crear el instalador, ahora ejecuta 3_CREAR_INSTALADOR.bat
pause
exit /b 0

:error
echo.
echo Algo fallo. Copia el mensaje de arriba y mandamelo para ayudarte.
pause
exit /b 1
