# pos.spec
# PyInstaller build spec. Build with:  pyinstaller pos.spec
#
# Explicit hiddenimports below cover libraries PyInstaller's automatic
# analysis sometimes misses: python-barcode picks writer backends by
# string name at runtime (not a normal import PyInstaller can trace),
# and fpdf2's font subsystem does the same for some encodings.

import sys
from PyInstaller.utils.hooks import collect_submodules, collect_data_files

hiddenimports = []
hiddenimports += collect_submodules("barcode")
hiddenimports += collect_submodules("PIL")
hiddenimports += collect_submodules("fpdf")

datas = []
datas += collect_data_files("fpdf")  # bundled core fonts

block_cipher = None

a = Analysis(
    ["main.py"],
    pathex=["."],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="POS",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,       # windowed - no console window on launch
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,            # set to "assets/icon.ico" once you have one
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="POS",
)
