@echo off
REM ---------------------------------------------------------------------------
REM  Arranca o OniXProtect.
REM    run.bat        usa a build em Bin\OniXProtect (senao o codigo-fonte)
REM    run.bat dev    forca o modo dev  (pythonw onixprotect_gui.pyw)
REM    run.bat bin    forca a build     (Bin\OniXProtect\OniXProtect.exe)
REM ---------------------------------------------------------------------------
setlocal EnableExtensions
cd /d "%~dp0"

set "BINEXE=%CD%\Bin\OniXProtect\OniXProtect.exe"

if /i "%~1"=="dev" goto :dev
if /i "%~1"=="bin" goto :bin
if exist "%BINEXE%" goto :bin
goto :dev

:bin
if not exist "%BINEXE%" (
  echo [X] Ainda nao ha build em Bin\OniXProtect. Corre:  build.bat
  pause
  exit /b 1
)
echo A arrancar a build: %BINEXE%
start "" /d "%CD%\Bin\OniXProtect" "%BINEXE%"
exit /b 0

:dev
where pythonw >nul 2>nul
if errorlevel 1 (
  echo [X] pythonw nao encontrado no PATH.
  pause
  exit /b 1
)
echo A arrancar em modo dev: onixprotect_gui.pyw
start "" /d "%CD%" pythonw "%CD%\onixprotect_gui.pyw"
exit /b 0

