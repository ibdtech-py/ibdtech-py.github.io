@echo off
title IBD-TECH - Crear instalador
cd /d "%~dp0"
if not exist "dist\IBD-TECH\IBD-TECH.exe" (
  echo Primero hay que crear el programa. Ejecuta 2_CREAR_EXE.bat y vuelve aqui.
  pause
  exit /b 1
)
set ISCC=
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe
if exist "%LocalAppData%\Programs\Inno Setup 6\ISCC.exe" set ISCC=%LocalAppData%\Programs\Inno Setup 6\ISCC.exe
if not defined ISCC (
  echo No encuentro Inno Setup. Descargalo gratis desde https://jrsoftware.org/isdl.php
  echo Instalalo con las opciones por defecto y vuelve a ejecutar este archivo.
  pause
  exit /b 1
)
"%ISCC%" instalador.iss
if errorlevel 1 (
  echo.
  echo Algo fallo al crear el instalador. Copia el mensaje de arriba y mandamelo.
  pause
  exit /b 1
)
echo.
echo Listo. El instalador esta en: %~dp0instalador\IBD-TECH-Instalador.exe
explorer "%~dp0instalador"
pause
