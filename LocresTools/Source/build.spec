# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec — LocresTools v1.3  (onefile)
# Para compilar: pyinstaller build.spec  (ou usa o build.bat)

a = Analysis(
    ['Data\\locres_csv_importer.py'],
    pathex=['.'],
    hiddenimports=['pylocres', 'pypresence', 'PIL', 'PIL.Image', 'PIL.ImageTk'],
    binaries=[],
    datas=[
        ('Data\\banner.png',          'Data'),
        ('Data\\LocresToolsIcon.ico', 'Data'),
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='LocresTools',
    icon='Data\\LocresToolsIcon.ico',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
