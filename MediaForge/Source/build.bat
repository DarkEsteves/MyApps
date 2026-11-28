@echo off
setlocal
cd /d "%~dp0"
set "PYEXE=G:\Python\python.exe"
set "APP=MediaForge"

if not exist "%PYEXE%" (
  echo [ERRO] Python do projecto nao encontrado: %PYEXE%
  exit /b 1
)

"%PYEXE%" -c "import PyInstaller, webview, yt_dlp" || exit /b 1
"%PYEXE%" -m py_compile app.py || exit /b 1

if exist "dist\%APP%.exe" del /q "dist\%APP%.exe"

"%PYEXE%" -m PyInstaller ^
  --noconfirm ^
  --onefile ^
  --windowed ^
  --name "%APP%" ^
  --add-data "index.html;." ^
  --collect-all yt_dlp ^
  --hidden-import webview.platforms.edgechromium ^
  --hidden-import clr_loader ^
  app.py
if errorlevel 1 exit /b 1

if not exist "dist\tools" mkdir "dist\tools"
if exist "dist\tools\ffprobe.exe" del /q "dist\tools\ffprobe.exe"
for /f "delims=" %%F in ('where ffmpeg.exe') do if not exist "dist\tools\ffmpeg.exe" copy /y "%%F" "dist\tools\ffmpeg.exe" >nul

if not exist "dist\tools\ffmpeg.exe" (
  echo [ERRO] ffmpeg.exe nao foi copiado.
  exit /b 1
)
echo.
echo Build concluido: %CD%\dist\%APP%.exe
exit /b 0
