# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[('icon.ico', '.'), ('ui/checkmark.svg', 'ui'), ('assets/sounds', 'assets/sounds'), ('internal_proxy.json', '.')],
    hiddenimports=['PyQt6.QtCore', 'PyQt6.QtGui', 'PyQt6.QtWidgets'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # PyQt5 conflict
        'PyQt5',

        # Unused PyQt6 modules (only keep Core, Gui, Widgets)
        'PyQt6.Qt3DCore', 'PyQt6.Qt3DAnimation', 'PyQt6.Qt3DExtras',
        'PyQt6.Qt3DInput', 'PyQt6.Qt3DLogic', 'PyQt6.Qt3DRender',
        'PyQt6.QtBluetooth', 'PyQt6.QtDBus', 'PyQt6.QtDesigner',
        'PyQt6.QtHelp', 'PyQt6.QtHttpServer',
        'PyQt6.QtLocation', 'PyQt6.QtMultimedia', 'PyQt6.QtMultimediaWidgets',
        'PyQt6.QtNfc', 'PyQt6.QtOpenGL', 'PyQt6.QtOpenGLWidgets',
        'PyQt6.QtPdf', 'PyQt6.QtPdfWidgets',
        'PyQt6.QtPositioning', 'PyQt6.QtQuick', 'PyQt6.QtQuick3D',
        'PyQt6.QtQuickWidgets', 'PyQt6.QtRemoteObjects',
        'PyQt6.QtSensors', 'PyQt6.QtSerialBus', 'PyQt6.QtSerialPort',
        'PyQt6.QtSpatialAudio', 'PyQt6.QtSql', 'PyQt6.QtSvg',
        'PyQt6.QtSvgWidgets', 'PyQt6.QtTest', 'PyQt6.QtTextToSpeech',
        'PyQt6.QtWebChannel', 'PyQt6.QtWebEngine', 'PyQt6.QtWebEngineCore',
        'PyQt6.QtWebEngineWidgets', 'PyQt6.QtWebSockets',
        'PyQt6.QtQuick3D', 'PyQt6.QtQuick3DRuntimeRender',
        'PyQt6.QtQuick3DPhysics', 'PyQt6.QtQuick3DParticles',
        'PyQt6.QtQuick3DHelpers', 'PyQt6.QtQuick3DXr',
        'PyQt6.QtQuickControls2', 'PyQt6.QtQuickDialogs',
        'PyQt6.QtQuickEffects', 'PyQt6.QtQuickLayouts',
        'PyQt6.QtQuickParticles', 'PyQt6.QtQuickTemplates',
        'PyQt6.QtQuickTimeline', 'PyQt6.QtShaderTools',

        # Heavy packages NOT used by app or its dependencies
        'pandas', 'matplotlib', 'lxml',
        'IPython', 'jupyter', 'notebook', 'nbconvert',
        'pytest', 'hypothesis', '_pytest',
        'cv2', 'opencv',
        'torch', 'torchvision', 'torchaudio',
        'tensorflow', 'keras',
        'sklearn', 'scikit-learn', 'skimage',
        'sympy', 'networkx', 'dask',

    ],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='GeminiVoiceWriter',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    onefile=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['icon.ico'],
    version='version_info.txt',
)
