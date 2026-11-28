# -*- mode: python ; coding: utf-8 -*-
# ─────────────────────────────────────────────
# MUDA AQUI O NOME DA APP:
APP_NAME = 'TGAImagetoPNG'
# ─────────────────────────────────────────────

block_cipher = None

a = Analysis(
    ['TGAImagetoPNG.py'],
    pathex=['.'],
    binaries=[],
    datas=[
        ('Data\\TGAImagetoPNG.png', 'Data'),   # ícone PNG — embutido no exe
        ('Data\\TGAImagetoPNG.ico', 'Data'),   # ícone ICO — embutido no exe
    ],
    hiddenimports=[
        'PIL', 'PIL.Image', 'PIL.ImageCms', 'PIL.ImageDraw',
        'numpy', 'scipy', 'scipy.ndimage', 'scipy.spatial',
        'PySide6', 'PySide6.QtWidgets', 'PySide6.QtCore',
        'PySide6.QtGui', 'PySide6.QtUiTools',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=APP_NAME,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='Data\\TGAImagetoPNG.ico',   # ícone do exe no Windows Explorer
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name=APP_NAME,
)
