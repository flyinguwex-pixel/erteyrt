# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_submodules
from PyInstaller.utils.hooks import collect_all

datas = [('core', 'core'), ('gui', 'gui'), ('database', 'database'), ('utils', 'utils')]
binaries = []
hiddenimports = ['customtkinter', 'customtkinter.windows', 'customtkinter.windows.widgets', 'customtkinter.windows.ctk_tk', 'customtkinter.windows.ctk_frame', 'customtkinter.windows.ctk_button', 'customtkinter.windows.ctk_label', 'customtkinter.windows.ctk_entry', 'customtkinter.windows.ctk_textbox', 'customtkinter.windows.ctk_checkbox', 'customtkinter.windows.ctk_scrollable_frame', 'customtkinter.windows.ctk_progressbar', 'customtkinter.windows.ctk_toplevel', 'playwright', 'playwright.sync_api', 'peewee', 'docx', 'docx.oxml', 'PIL', 'PIL.Image', 'PIL.ImageTk', 'PIL._tkinter_finder', 'tkinter', 'tkinter.ttk', 'tkinter.filedialog', 'tkinter.messagebox', 'darkdetect']
hiddenimports += collect_submodules('customtkinter')
tmp_ret = collect_all('customtkinter')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('PIL')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('playwright.driver')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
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
    a.binaries,
    a.datas,
    [],
    name='BoostyBookUploader',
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
)
