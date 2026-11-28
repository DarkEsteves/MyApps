@echo off
cd /d "%~dp0"

:: ─────────────────────────────────────────────
:: MUDA AQUI O NOME DA APP:
set APP_NAME=TGAImagetoPNG
:: ─────────────────────────────────────────────

echo ========================================
echo  %APP_NAME% — Build
echo ========================================
echo.

echo [1/5] A limpar builds anteriores...
if exist "dist\%APP_NAME%" rmdir /s /q "dist\%APP_NAME%"
if exist build rmdir /s /q build

echo [2/5] A compilar com PyInstaller...
"G:\Python\python.exe" -m PyInstaller build.spec --noconfirm
if %errorlevel% neq 0 (
    echo.
    echo ERRO: PyInstaller falhou.
    pause
    exit /b 1
)

echo [3/5] A copiar pasta Data (sem icones)...
xcopy /e /i /y "Data" "dist\%APP_NAME%\Data" >nul
:: Apagar icones da pasta dist — ficam so dentro do exe
del /q "dist\%APP_NAME%\Data\%APP_NAME%.png" 2>nul
del /q "dist\%APP_NAME%\Data\%APP_NAME%.ico" 2>nul

echo [4/5] A criar TGAImagetoPNG.ini na raiz...
if not exist "dist\%APP_NAME%\%APP_NAME%.ini" (
    (
        echo [settings]
        echo last_src=
        echo last_dst=
        echo lang=pt
        echo style=Fusion
    ) > "dist\%APP_NAME%\%APP_NAME%.ini"
)

echo [5/5] Build concluido!
echo.
echo Output: dist\%APP_NAME%\%APP_NAME%.exe
echo.
pause
