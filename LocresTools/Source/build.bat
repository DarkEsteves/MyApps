@echo off
title Compilar Aplicação Python (.spec)
REM Ir para a pasta onde está este ficheiro .bat
cd /d "%~dp0"
REM Ativar ambiente virtual (opcional)
REM call venv\Scripts\activate
REM Compilar usando o ficheiro .spec
pyinstaller build.spec

echo.
echo ========================================
echo Compilação terminada.
echo ========================================
echo.
echo A copiar ficheiros de suporte para dist\...

xcopy /E /I /Y "Themes"  "dist\Themes"
xcopy /E /I /Y "Lang"    "dist\Lang"

if exist "Settings.ini" (
    copy /Y "Settings.ini" "dist\Settings.ini"
) else (
    (echo [app]& echo lang = pt& echo theme = catppuccin) > "dist\Settings.ini"
)

echo.
echo Pronto! Conteudo de dist\:
dir /b dist\
echo.
pause
