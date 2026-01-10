# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_submodules
from PyInstaller.utils.hooks import collect_all
import os
import sys

datas = [('core', 'core'), ('gui', 'gui'), ('database', 'database'), ('utils', 'utils')]
binaries = []

# Критично для customtkinter - собираем все подмодули и данные
hiddenimports = [
    'customtkinter',
    'customtkinter.windows',
    'customtkinter.windows.widgets',
    'customtkinter.windows.ctk_tk',
    'customtkinter.windows.ctk_frame',
    'customtkinter.windows.ctk_button',
    'customtkinter.windows.ctk_label',
    'customtkinter.windows.ctk_entry',
    'customtkinter.windows.ctk_textbox',
    'customtkinter.windows.ctk_checkbox',
    'customtkinter.windows.ctk_scrollable_frame',
    'customtkinter.windows.ctk_progressbar',
    'customtkinter.windows.ctk_toplevel',
    'customtkinter.windows.ctk_comboBox',
    'playwright',
    'playwright.sync_api',
    'peewee',
    'docx',
    'docx.oxml',
    'PIL',
    'PIL.Image',
    'PIL.ImageTk',
    'PIL._tkinter_finder',
    'tkinter',
    'tkinter.ttk',
    'tkinter.filedialog',
    'tkinter.messagebox',
    'darkdetect',
]

# Собираем все подмодули customtkinter
try:
    hiddenimports += collect_submodules('customtkinter')
except:
    pass

# КРИТИЧНО: Собираем все данные, бинарники и модули customtkinter
# collect_all может вернуть None, поэтому проверяем
try:
    import customtkinter
    ctk_path = os.path.dirname(customtkinter.__file__)
    # Добавляем все файлы customtkinter в datas
    if os.path.exists(ctk_path):
        # Добавляем папку assets если она есть
        assets_path = os.path.join(ctk_path, 'assets')
        if os.path.exists(assets_path):
            datas.append((assets_path, 'customtkinter/assets'))
        # Добавляем папку fonts если она есть
        fonts_path = os.path.join(ctk_path, 'fonts')
        if os.path.exists(fonts_path):
            datas.append((fonts_path, 'customtkinter/fonts'))
except:
    pass

# Пытаемся использовать collect_all для customtkinter
try:
    tmp_ret = collect_all('customtkinter')
    if tmp_ret and len(tmp_ret) >= 3:
        if tmp_ret[0]:  # datas
            datas.extend(tmp_ret[0])
        if tmp_ret[1]:  # binaries
            binaries.extend(tmp_ret[1])
        if tmp_ret[2]:  # hiddenimports
            hiddenimports.extend(tmp_ret[2])
except:
    pass

# PIL
try:
    tmp_ret = collect_all('PIL')
    if tmp_ret and len(tmp_ret) >= 3:
        if tmp_ret[0]:
            datas.extend(tmp_ret[0])
        if tmp_ret[1]:
            binaries.extend(tmp_ret[1])
        if tmp_ret[2]:
            hiddenimports.extend(tmp_ret[2])
except:
    pass

# playwright.driver
try:
    tmp_ret = collect_all('playwright.driver')
    if tmp_ret and len(tmp_ret) >= 3:
        if tmp_ret[0]:
            datas.extend(tmp_ret[0])
        if tmp_ret[1]:
            binaries.extend(tmp_ret[1])
        if tmp_ret[2]:
            hiddenimports.extend(tmp_ret[2])
except:
    pass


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
