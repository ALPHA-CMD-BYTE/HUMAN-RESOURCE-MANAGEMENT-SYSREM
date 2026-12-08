# PyInstaller specification for LU-HRMS Windows desktop executable.
from PyInstaller.utils.hooks import collect_all

pyside_datas, pyside_binaries, pyside_hidden = collect_all('PySide6')
sqlalchemy_datas, sqlalchemy_binaries, sqlalchemy_hidden = collect_all('sqlalchemy')

all_datas = pyside_datas + sqlalchemy_datas + [('assets', 'assets')]
all_binaries = pyside_binaries + sqlalchemy_binaries
all_hidden = pyside_hidden + sqlalchemy_hidden + [
    'sqlalchemy.dialects.sqlite',
    'sqlalchemy.sql.default_comparator',
    'PySide6.QtCore', 'PySide6.QtGui', 'PySide6.QtWidgets',
]

a = Analysis(
    ['run.py'],
    pathex=['.'],
    binaries=all_binaries,
    datas=all_datas,
    hiddenimports=all_hidden,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'test', 'unittest'],
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='LU-HRMS',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/LU_HRMS.ico',
)
