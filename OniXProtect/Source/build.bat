@echo off
REM ==========================================================================
REM  OniXProtect - BUILD
REM --------------------------------------------------------------------------
REM  Fonte unica dos plugins:  <projeto>\Data\Plugins\<nome>\
REM  Cada plugin e uma pasta completa e autonoma:
REM      plugin.json, api.py, ui.html (card+modal), ui.js
REM      + o modulo: <nome>.py (dev) / <nome>.exe
REM
REM  O PyInstaller escreve DIRECTAMENTE no destino:
REM      OniXProtect.exe          -> Bin\OniXProtect\
REM      shield.exe                -> Bin\OniXProtect\Data\Plugins\shield\
REM      watcher.exe               -> Bin\OniXProtect\Data\Plugins\watcher\
REM  O .exe do modulo fica EMBUTIDO dentro da pasta do plugin — o plugin
REM  distribui-se como pasta unica (UI + backend + executavel).
REM
REM  ANTES de compilar, o .exe de destino e APAGADO: o ficheiro que fica no Bin
REM  e sempre o NOVO. Sem isto o PyInstaller pode reutilizar o binario anterior
REM  (mantendo o carimbo antigo) e um build falhado deixa um .exe velho a
REM  passar por recente. So se apaga o que o alvo vai recompilar — um
REM  `build.bat gui` nunca toca nos modulos. Se a compilacao falhar, o :fail
REM  repoe o ultimo build bom a partir de Build\dist.
REM
REM  O Build\dist guarda copia do ultimo build BOM de cada executavel: serve
REM  de arquivo, de auto-reparo (se um .exe desaparecer do Bin — antivirus,
REM  limpeza manual — a build seguinte repoe-o dai) e de rollback (se um
REM  build falhar a meio e deixar o ficheiro truncado).
REM
REM  Uso:    build.bat [all^|gui^|shield^|watcher] [opcoes]
REM
REM  PYTHON: a build usa o Python do PROJETO (por omissao G:\Python\python.exe),
REM  nunca o `python` do PATH — neste host o do PATH e o venv do Hermes (3.11)
REM  e produziria exes com runtime errada. Outro interpretador:
REM      set PYEXE=C:\caminho\python.exe   ^(antes de correr o build.bat^)
REM  Verificacao rapida da runtime embutida num exe:
REM      findstr /c:"python314.dll" OniXProtect.exe
REM
REM  Opcoes:
REM    --run      arranca a app no fim da build
REM    --watch    vigia os fontes e recompila a cada alteracao (Ctrl+C sai)
REM    --no-stop  nao termina instancias da app em execucao
REM    --clean    limpa a cache do PyInstaller e espelha Data\ para o Bin
REM    --help     mostra esta ajuda
REM
REM  Exemplos:
REM    build.bat                    build completa (gui + shield + watcher)
REM    build.bat gui --run          so a GUI e arranca no fim
REM    build.bat gui --watch        recompila a GUI a cada gravacao
REM ==========================================================================
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"

set "ROOT=%CD%"
REM Destino da build =  D:\Projectos\MyApps\OniXProtect\Bin\OniXProtect
REM (%~dp0 e a pasta deste build.bat; se o projeto mudar de sitio, acompanha)
set "APPDIR=%ROOT%\Bin\OniXProtect"
REM Ultimo build bom (arquivo/auto-reparo)
set "DISTDIR=%ROOT%\Build\dist"
set "WORKDIR=%ROOT%\Build\work"
set "SPECDIR=%ROOT%\Build"
set "GUIPY=%ROOT%\onixprotect_gui.py"
set "GUIPYW=%ROOT%\onixprotect_gui.pyw"

REM Plugins: fonte no projeto e destino de cada executavel (Bin e fonte)
set "PLUGSRC=%ROOT%\Data\Plugins"
set "SHIELD_SRC=%PLUGSRC%\shield"
set "WATCHER_SRC=%PLUGSRC%\watcher"
set "SHIELD_BIN=%APPDIR%\Data\Plugins\shield"
set "WATCHER_BIN=%APPDIR%\Data\Plugins\watcher"

set "TARGET=all"
set "DO_RUN=0"
set "DO_WATCH=0"
set "DO_STOP=1"
set "DO_CLEAN=0"
set "FAILED=0"
set "PYI_EXTRA="

REM ---------------------------------------------------------------- argumentos
:args
if "%~1"=="" goto :args_done
set "A=%~1"
if /i "%A%"=="all"       ( set "TARGET=all"     & shift & goto :args )
if /i "%A%"=="gui"       ( set "TARGET=gui"     & shift & goto :args )
if /i "%A%"=="shield"    ( set "TARGET=shield"  & shift & goto :args )
if /i "%A%"=="watcher"   ( set "TARGET=watcher" & shift & goto :args )
if /i "%A%"=="--run"     ( set "DO_RUN=1"       & shift & goto :args )
if /i "%A%"=="--watch"   ( set "DO_WATCH=1"     & shift & goto :args )
if /i "%A%"=="--no-stop" ( set "DO_STOP=0"      & shift & goto :args )
if /i "%A%"=="--clean"   ( set "DO_CLEAN=1"     & shift & goto :args )
if /i "%A%"=="--help"    goto :usage
if /i "%A%"=="-h"        goto :usage
if /i "%A%"=="/?"        goto :usage
echo   [X] Argumento desconhecido: %A%
echo.
set "FAILED=1"
goto :usage

:usage
echo.
echo   OniXProtect - BUILD
echo.
echo   Uso:    build.bat [all^|gui^|shield^|watcher] [opcoes]
echo.
echo     all       compila os 3 executaveis (por omissao)
echo     gui       so a GUI (OniXProtect.exe)
echo     shield    so o modulo ShielD
echo     watcher   so o modulo WatCher
echo.
echo     --run       arranca a app no fim da build
echo     --watch     vigia os fontes e recompila a cada alteracao
echo     --no-stop   nao termina instancias da app em execucao
echo     --clean     limpa a cache do PyInstaller e espelha Data\ para o Bin
echo     --help      esta ajuda
echo.
if "!FAILED!"=="1" exit /b 1
exit /b 0

:args_done
if "%DO_CLEAN%"=="1" set "PYI_EXTRA=--clean"

echo.
echo ==========================================================================
echo   OniXProtect - BUILD
echo   Projeto : %ROOT%
echo   Destino : %APPDIR%
echo   Plugins : %PLUGSRC%
echo   Alvo    : %TARGET%
echo ==========================================================================
echo.

REM ------------------------------------------------------------- 1) ferramentas
echo [1/8] Ferramentas
REM O python do PATH pode ser OUTRO (neste host e o venv do Hermes, 3.11) e
REM produziria exes com runtime errada. O projeto tem o seu proprio Python:
REM e esse que valida e compila. `python313.dll`/`python314.dll` no exe final
REM e a prova de qual foi usado.
if not defined PYEXE set "PYEXE=G:\Python\python.exe"
if not exist "%PYEXE%" (
  echo   [X] Python do projeto nao encontrado: %PYEXE%
  echo   [i] Define outro com:  set PYEXE=C:\caminho\python.exe  ^(antes de build.bat^)
  set "FAILED=1" & goto :fail
)
for /f "delims=" %%V in ('"%PYEXE%" --version 2^>^&1') do echo   python      %%V   %PYEXE%
"%PYEXE%" -c "import PyInstaller" 2>nul
if errorlevel 1 ( echo   [X] PyInstaller nao esta instalado em %PYEXE% & set "FAILED=1" & goto :fail )
for /f "delims=" %%V in ('"%PYEXE%" -m PyInstaller --version 2^>^&1') do echo   pyinstaller %%V
where node >nul 2>nul
if errorlevel 1 ( echo   node        nao encontrado ^(validacao de JS ignorada^) ) else ( echo   node        presente )

REM ------------------------------------------------------------- 2) validar fontes
echo.
echo [2/8] Validar fontes
REM Valida TODOS os .py que a app carrega: os compilados (gui/plugins/modulos),
REM os importados (header/updater/system) e os lidos do disco em RUNTIME
REM (api.py dos plugins -- o loader le-os a cada arranque e nunca sao
REM compilados, logo um erro neles so aparecia ao clicar no card).
"%PYEXE%" -c "import py_compile,glob;fs=['onixprotect_gui.py','onixprotect_plugins.py','onixprotect_header.py','onixprotect_updater.py','onixprotect_system.py','Data/Plugins/shield/shield.py','Data/Plugins/watcher/watcher.py']+sorted(glob.glob('Data/Plugins/*/api.py'))+sorted(glob.glob('Data/Plugins/*/backend.py'));[py_compile.compile(f,doraise=True) for f in fs];print('  .py             sintaxe OK (' + str(len(fs)) + ' ficheiros)')"
if errorlevel 1 ( echo   [X] Erro de sintaxe nos .py - build cancelada. & set "FAILED=1" & goto :fail )
"%PYEXE%" -c "import json,glob,sys;fs=sorted(glob.glob('Data/Plugins/*/plugin.json'));[json.load(open(f,encoding='utf-8')) for f in fs];print('  plugin.json     ' + str(len(fs)) + ' manifesto(s) OK');sys.exit(0 if fs else 1)"
if errorlevel 1 ( echo   [X] plugin.json invalido ou nenhum plugin encontrado. & set "FAILED=1" & goto :fail )
where node >nul 2>nul
if not errorlevel 1 (
  set "JSBAD=0"
  for /d %%D in ("%PLUGSRC%\*") do (
    if exist "%%~fD\ui.js" (
      node --check "%%~fD\ui.js" >nul 2>nul
      if errorlevel 1 ( echo   [X] JS invalido: %%~fD\ui.js & set "JSBAD=1" )
    ) else (
      if exist "%%~fD\script.js" (
        node --check "%%~fD\script.js" >nul 2>nul
        if errorlevel 1 ( echo   [X] JS invalido: %%~fD\script.js & set "JSBAD=1" )
      )
    )
  )
  if "!JSBAD!"=="1" ( echo   [X] Corrige o JavaScript dos plugins antes de compilar. & set "FAILED=1" & goto :fail )
  echo   ui.js            sintaxe OK
)

REM ------------------------------------------------------------- 3) parar a app
echo.
echo [3/8] Parar instancias da app
if "%DO_STOP%"=="1" (
  call :stop_one OniXProtect.exe
  call :stop_one shield.exe
  call :stop_one watcher.exe
  call :stop_one onixprotect_shield.exe
  call :stop_one onixprotect_watcher.exe
) else (
  echo   [i] --no-stop: instancias deixadas a correr
)

REM Restos de builds anteriores no sitio ERRADO (raiz do Bin): os modulos vivem
REM dentro dos plugins, nunca soltos ao lado do OniXProtect.exe.
if exist "%APPDIR%\shield.exe"               ( del /q "%APPDIR%\shield.exe" 2>nul & echo   - resto removido da raiz do Bin: shield.exe )
if exist "%APPDIR%\onixprotect_shield.exe"  ( del /q "%APPDIR%\onixprotect_shield.exe" 2>nul & echo   - resto removido da raiz do Bin: onixprotect_shield.exe )
if exist "%APPDIR%\watcher.exe"              ( del /q "%APPDIR%\watcher.exe" 2>nul & echo   - resto removido da raiz do Bin: watcher.exe )
if exist "%APPDIR%\onixprotect_watcher.exe" ( del /q "%APPDIR%\onixprotect_watcher.exe" 2>nul & echo   - resto removido da raiz do Bin: onixprotect_watcher.exe )
REM Pasta Plugins\ legada (anterior a Data\Plugins) — ja nada a le
if exist "%APPDIR%\Plugins" ( rmdir /s /q "%APPDIR%\Plugins" 2>nul & echo   - pasta legada removida: %APPDIR%\Plugins )

REM O .exe de destino e APAGADO antes de compilar: garante que o ficheiro que
REM fica no Bin e o NOVO -- sem isto o PyInstaller pode reutilizar o binario
REM anterior (mantendo o carimbo antigo) e um build falhado deixa um .exe velho
REM a passar por recente. So se apaga o que o alvo vai recompilar: um
REM `build.bat gui` nunca toca nos modulos. Em falha, o :fail repoe do arquivo.
if /i "%TARGET%"=="all" (
  call :drop_exe OniXProtect.exe "%APPDIR%"
  call :drop_exe shield.exe "%SHIELD_BIN%"
  call :drop_exe watcher.exe "%WATCHER_BIN%"
)
if /i "%TARGET%"=="gui"     call :drop_exe OniXProtect.exe "%APPDIR%"
if /i "%TARGET%"=="shield"  call :drop_exe shield.exe "%SHIELD_BIN%"
if /i "%TARGET%"=="watcher" call :drop_exe watcher.exe "%WATCHER_BIN%"

REM modal.html orfao: o modal passou a viver DENTRO do card.html (marcador
REM <!--PLUGIN_MODAL-->). O robocopy /E do passo [7] nao apaga o ficheiro
REM antigo que ficou no Bin -- remove-se aqui para nao sobrar lixo do formato
REM antigo ao lado do novo.
for /d %%D in ("%PLUGSRC%\*") do (
  if exist "%%~fD\ui.html" (
    "%SystemRoot%\System32\findstr.exe" /c:"PLUGIN_MODAL" "%%~fD\ui.html" >nul 2>nul
    if not errorlevel 1 (
      if exist "%APPDIR%\Data\Plugins\%%~nxD\modal.html" (
        del /q "%APPDIR%\Data\Plugins\%%~nxD\modal.html" 2>nul
        echo   - modal.html orfao removido do Bin: %%~nxD
      )
    )
  )
)

REM ------------------------------------------------------------- 4) .py -^> .pyw
echo.
echo [4/8] Sincronizar onixprotect_gui.py com o .pyw
fc /b "%GUIPY%" "%GUIPYW%" >nul 2>nul
if errorlevel 1 (
  copy /y "%GUIPY%" "%GUIPYW%" >nul
  if errorlevel 1 ( echo   [X] Falha ao actualizar o .pyw & set "FAILED=1" & goto :fail )
  echo   .pyw actualizado a partir do .py
) else (
  echo   .pyw ja estava actualizado
)

REM ------------------------------------------------------------- 5) compilar
echo.
echo [5/8] Compilar (PyInstaller)
if /i "%TARGET%"=="all"     goto :build_all
if /i "%TARGET%"=="gui"     goto :build_gui
if /i "%TARGET%"=="shield"  goto :build_shield
if /i "%TARGET%"=="watcher" goto :build_watcher
goto :fail

:build_all
call :pyi OniXProtect.spec OniXProtect.exe "%APPDIR%"
if "!FAILED!"=="1" goto :fail
call :pyi shield.spec shield.exe "%SHIELD_BIN%"
if "!FAILED!"=="1" goto :fail
call :place_module_exe shield.exe shield
if "!FAILED!"=="1" goto :fail
call :pyi watcher.spec watcher.exe "%WATCHER_BIN%"
if "!FAILED!"=="1" goto :fail
call :place_module_exe watcher.exe watcher
goto :after_build

:build_gui
call :pyi OniXProtect.spec OniXProtect.exe "%APPDIR%"
goto :after_build

:build_shield
call :pyi shield.spec shield.exe "%SHIELD_BIN%"
if "!FAILED!"=="1" goto :fail
call :place_module_exe shield.exe shield
goto :after_build

:build_watcher
call :pyi watcher.spec watcher.exe "%WATCHER_BIN%"
if "!FAILED!"=="1" goto :fail
call :place_module_exe watcher.exe watcher
goto :after_build

:place_module_exe
REM Embute o executavel do modulo na pasta FONTE do plugin (Data\Plugins\<nome>\):
REM o plugin fica autossuficiente e o sync de Data\ leva-o para o Bin.
REM %1=exe  %2=nome da pasta do plugin
copy /y "%APPDIR%\Data\Plugins\%~2\%~1" "%PLUGSRC%\%~2\%~1" >nul 2>nul
if errorlevel 1 (
  echo   [X] Falha a embutir %~1 em Data\Plugins\%~2\
  set "FAILED=1"
) else (
  for %%S in ("%PLUGSRC%\%~2\%~1") do echo   +   %~1 embutido em Data\Plugins\%~2\   %%~zS bytes
)
exit /b 0

:after_build
if "!FAILED!"=="1" goto :fail

REM ------------------------------------- 6) arquivar build de seguranca
echo.
echo [6/8] Arquivar ultimo build bom (Build\dist)
if not exist "%APPDIR%" mkdir "%APPDIR%"
if not exist "%DISTDIR%" mkdir "%DISTDIR%"
if /i "%TARGET%"=="all" (
  call :archive_exe OniXProtect.exe "%APPDIR%"
  call :archive_exe shield.exe "%SHIELD_BIN%"
  call :archive_exe watcher.exe "%WATCHER_BIN%"
)
if /i "%TARGET%"=="gui"     call :archive_exe OniXProtect.exe "%APPDIR%"
if /i "%TARGET%"=="shield"  call :archive_exe shield.exe "%SHIELD_BIN%"
if /i "%TARGET%"=="watcher" call :archive_exe watcher.exe "%WATCHER_BIN%"
if "!FAILED!"=="1" goto :fail

REM Auto-reparacao: se algum dos executaveis desapareceu do Bin (antivirus,
REM limpeza manual, copia interrompida) mas existe no arquivo, repoe-se.
call :ensure_exe OniXProtect.exe "%APPDIR%"
call :ensure_exe shield.exe "%SHIELD_BIN%"
call :ensure_exe watcher.exe "%WATCHER_BIN%"
if "!FAILED!"=="1" goto :fail


REM ------------------------------------------------------------- 7) sincronizar
echo.
echo [7/8] Sincronizar Data\ para o Bin (Data\Plugins\ incluidos)
if not exist "%APPDIR%\Data" mkdir "%APPDIR%\Data"
if not exist "%SHIELD_BIN%" mkdir "%SHIELD_BIN%"
if not exist "%WATCHER_BIN%" mkdir "%WATCHER_BIN%"
if "%DO_CLEAN%"=="1" (
  robocopy "%ROOT%\Data" "%APPDIR%\Data" /MIR /R:1 /W:1 /NFL /NDL /NJH /NJS /NP /XD __pycache__
) else (
  robocopy "%ROOT%\Data" "%APPDIR%\Data" /E /R:1 /W:1 /NFL /NDL /NJH /NJS /NP /XD __pycache__
)
if errorlevel 8 ( echo   [X] Falha a sincronizar Data ^(robocopy !ERRORLEVEL!^) & set "FAILED=1" )
if "!FAILED!"=="1" goto :fail
echo   Data\ e Data\Plugins\ sincronizados

REM ------------------------------------------------------------- 8) integridade
echo.
echo [8/8] Verificar integridade da build
set "MISSING="
if not exist "%APPDIR%\OniXProtect.exe" set "MISSING=!MISSING! OniXProtect.exe"
if not exist "%SHIELD_BIN%\shield.exe" set "MISSING=!MISSING! Data\Plugins\shield\shield.exe"
if not exist "%WATCHER_BIN%\watcher.exe" set "MISSING=!MISSING! Data\Plugins\watcher\watcher.exe"
if defined MISSING (
  echo   [X] Faltam no Bin:!MISSING!
  echo   [i] Compila tudo com:  build.bat all --clean
  echo   [i] Se voltarem a desaparecer, adiciona %APPDIR% as exclusoes do antivirus.
  set "FAILED=1"
  goto :fail
)
echo   binarios       3/3 presentes (modulos embutidos nos plugins)
set "PLUGBAD="
for /d %%F in ("%PLUGSRC%\*") do (
  if exist "%%~fF\plugin.json" if not exist "%APPDIR%\Data\Plugins\%%~nxF\plugin.json" set "PLUGBAD=!PLUGBAD! %%~nxF"
)
if defined PLUGBAD (
  echo   [X] Plugins nao sincronizados para o Bin:!PLUGBAD!
  set "FAILED=1"
  goto :fail
)
echo   plugins        sincronizados


REM ------------------------------------------------------------- resumo
for /f %%C in ('dir /b /ad "%PLUGSRC%" 2^>nul ^| "%SystemRoot%\System32\find.exe" /c /v ""') do set "NPLUG=%%C"
for /f %%C in ('dir /b /ad "%APPDIR%\Data\Plugins" 2^>nul ^| "%SystemRoot%\System32\find.exe" /c /v ""') do set "NPLUGBIN=%%C"
echo.
echo ==========================================================================
echo   BUILD CONCLUIDA
echo ==========================================================================
echo.
echo   Bin\OniXProtect\
echo     OniXProtect.exe
for %%F in ("%APPDIR%\OniXProtect.exe") do if exist "%%~fF" echo       %%~zF bytes   %%~tF
echo     Data\Plugins\shield\shield.exe
for %%F in ("%SHIELD_BIN%\shield.exe") do if exist "%%~fF" echo       %%~zF bytes   %%~tF
echo     Data\Plugins\watcher\watcher.exe
for %%F in ("%WATCHER_BIN%\watcher.exe") do if exist "%%~fF" echo       %%~zF bytes   %%~tF
echo.
echo   Plugins : %NPLUG% na fonte / %NPLUGBIN% no Bin
echo   Arquivo : %DISTDIR%  ^(ultimo build bom de cada exe^)
echo   Destino : %APPDIR%
echo   App     : %APPDIR%\OniXProtect.exe
echo.

if "%DO_RUN%"=="1" (
  echo   A arrancar a app...
  start "" /d "%APPDIR%" "%APPDIR%\OniXProtect.exe"
  echo.
)

if "%DO_WATCH%"=="1" (
  if not exist "%SPECDIR%\watch.ps1" ( echo   [X] Falta %SPECDIR%\watch.ps1 & exit /b 1 )
  echo   Modo watch activo - Ctrl+C para sair.
  powershell -NoProfile -ExecutionPolicy Bypass -File "%SPECDIR%\watch.ps1" -Root "%ROOT%" -Target "%TARGET%"
)
exit /b 0

REM --------------------------------------------------------- falha
:fail
REM Se um build falhou a meio, o ficheiro do destino pode ter ficado truncado —
REM repoe o anterior a partir do rollback e garante que nenhum .exe falta no Bin.
if defined BROKEN_EXE call :restore_exe %BROKEN_EXE% "%BROKEN_DIR%"
call :ensure_exe OniXProtect.exe "%APPDIR%"
call :ensure_exe shield.exe "%SHIELD_BIN%"
call :ensure_exe watcher.exe "%WATCHER_BIN%"
echo.
echo ==========================================================================
echo   BUILD FALHOU
echo ==========================================================================
echo   Corrige o erro acima e volta a correr:  build.bat %TARGET%
echo   Destino : %APPDIR%
echo.
exit /b 1

REM --------------------------------------------------------- sub-rotinas
:stop_one
REM find/tasklist/taskkill com caminho completo: o PATH pode apanhar o `find`
REM do MSYS (git-bash) em vez do do Windows, e a rotina falha em silencio.
"%SystemRoot%\System32\tasklist.exe" /fi "imagename eq %~1" 2>nul | "%SystemRoot%\System32\find.exe" /i "%~1" >nul
if not errorlevel 1 (
  "%SystemRoot%\System32\taskkill.exe" /f /t /im "%~1" >nul 2>nul
  echo   - %~1 terminado
)
exit /b 0

:drop_exe
REM Apaga o .exe de destino antes de compilar, para o que ficar no Bin ser
REM sempre o NOVO. %1=exe  %2=pasta onde ele vive
if not exist "%~2\%~1" exit /b 0
del /q "%~2\%~1" 2>nul
if exist "%~2\%~1" (
  echo   [!] nao consegui apagar %~1 ^(ficheiro em uso? fecha a app^)
) else (
  echo   - exe anterior apagado: %~1
)
exit /b 0

:pyi
REM %1=spec  %2=exe  %3=distpath (por omissao: raiz do Bin)
set "PYIDIST=%~3"
if "%PYIDIST%"=="" set "PYIDIST=%APPDIR%"
echo.
echo   --- %~1 ---
if not exist "%PYIDIST%" mkdir "%PYIDIST%"
if not exist "%DISTDIR%" mkdir "%DISTDIR%"
"%PYEXE%" -m PyInstaller --noconfirm %PYI_EXTRA% --distpath "%PYIDIST%" --workpath "%WORKDIR%" "%SPECDIR%\%~1"
if errorlevel 1 (
  echo   [X] PyInstaller falhou em %~1
  set "FAILED=1"
  set "BROKEN_EXE=%~2"
  set "BROKEN_DIR=%PYIDIST%"
) else (
  if not exist "%PYIDIST%\%~2" (
    echo   [X] PyInstaller terminou mas %PYIDIST%\%~2 nao existe
    set "FAILED=1"
    set "BROKEN_EXE=%~2"
    set "BROKEN_DIR=%PYIDIST%"
  ) else (
    for %%S in ("%PYIDIST%\%~2") do echo   OK  %~2   %%~zS bytes   %%~tS
  )
)
exit /b 0

:restore_exe
REM Repoe o ultimo build BOM do executavel (Build\dist\X.exe) no destino. Usado
REM quando o PyInstaller falha a meio e deixa o ficheiro truncado/parcial.
REM A fonte e o arquivo do ultimo build bem sucedido — nunca o estado do Bin,
REM que pode ele proprio estar corrompido.   %1=exe  %2=pasta de destino
if not exist "%DISTDIR%\%~1" exit /b 0
set "RDIR=%~2"
if "%RDIR%"=="" set "RDIR=%APPDIR%"
if not exist "%RDIR%" mkdir "%RDIR%" >nul 2>nul
copy /y "%DISTDIR%\%~1" "%RDIR%\%~1" >nul 2>nul
if errorlevel 1 (
  echo   [X] Falha ao repor %~1 a partir do arquivo
  exit /b 0
)
for %%S in ("%RDIR%\%~1") do echo   ^<   %~1 reposto do ultimo build bom   %%~zS bytes
exit /b 0

:archive_exe
REM O executavel ja foi escrito pelo PyInstaller directamente no destino; aqui
REM guardamos copia em Build\dist (arquivo do ultimo build bom).
REM %1=exe  %2=pasta onde ele esta
if not exist "%~2\%~1" (
  echo   [X] Falta %~2\%~1  ^(PyInstaller nao gerou o executavel^)
  set "FAILED=1"
  exit /b 0
)
copy /y "%~2\%~1" "%DISTDIR%\%~1" >nul 2>nul
if errorlevel 1 (
  echo   [i] %~1 nao foi arquivado ^(segue na mesma^)
) else (
  echo   OK  %~1    %~2\%~1
)
exit /b 0

:ensure_exe
REM Garante que o executavel existe no destino. Se faltar mas houver copia no
REM arquivo (Build\dist), repoe-a (auto-reparacao) — evita uma build "meio feita".
REM %1=exe  %2=pasta de destino
if exist "%~2\%~1" exit /b 0
if not exist "%DISTDIR%\%~1" (
  echo   [i] %~1 ausente do Bin ^(compila-o com: build.bat all^)
  exit /b 0
)
if not exist "%~2" mkdir "%~2" >nul 2>nul
copy /y "%DISTDIR%\%~1" "%~2\%~1" >nul
if errorlevel 1 ( echo   [X] Falha ao repor %~1 no Bin & set "FAILED=1" & exit /b 0 )
echo   +   %~1 reposto no Bin ^(faltava^)
REM Um modulo restaurado volta tambem a fonte (Data\Plugins\<nome>\): senao o
REM proximo --clean (robocopy /MIR) apagava-o do Bin por nao existir na fonte.
if /i "%~1"=="shield.exe"  if not exist "%SHIELD_SRC%\%~1"  copy /y "%DISTDIR%\%~1" "%SHIELD_SRC%\%~1" >nul 2>nul
if /i "%~1"=="watcher.exe" if not exist "%WATCHER_SRC%\%~1" copy /y "%DISTDIR%\%~1" "%WATCHER_SRC%\%~1" >nul 2>nul
exit /b 0
