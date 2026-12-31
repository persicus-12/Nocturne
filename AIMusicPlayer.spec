# -*- mode: python ; coding: utf-8 -*-


import matplotlib
import sys
from PyInstaller.utils.hooks import collect_submodules

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        # فایل‌های ترجمه
        ('app/i18n/strings.fa.json', 'app/i18n'),
        ('app/i18n/strings.en.json', 'app/i18n'),

        # مدل و لیبل‌ها برای هوش مصنوعی
        ('models/efficientnet_b3_full/best_model_full.pth', 'models/efficientnet_b3_full'),
        ('data/label_classes_full.npy', 'data'),
        (matplotlib.get_data_path(), 'matplotlib/mpl-data'),

    ],

    hiddenimports=[
        'matplotlib',
        'matplotlib.backends.backend_agg',
        'matplotlib.pyplot',
        'matplotlib.figure',
        'librosa.display',
        ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='AIMusicPlayerYADOL',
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
    icon=['assets\\icon.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='AIMusicPlayerYADOL',
)
