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
# Сначала пытаемся использовать collect_all
try:
    tmp_ret = collect_all('customtkinter')
    if tmp_ret and len(tmp_ret) >= 3:
        if tmp_ret[0]:  # datas
            datas.extend(tmp_ret[0])
        if tmp_ret[1]:  # binaries
            binaries.extend(tmp_ret[1])
        if tmp_ret[2]:  # hiddenimports
            hiddenimports.extend(tmp_ret[2])
except Exception as e:
    print(f"Warning: collect_all('customtkinter') failed: {e}")

# Дополнительно добавляем ресурсы customtkinter вручную
# ВАЖНО: Не добавляем theme файлы вручную - collect_all делает это автоматически
# Ручное добавление приводит к дублированию путей и ошибкам извлечения
try:
    import customtkinter
    ctk_path = os.path.dirname(customtkinter.__file__)
    print(f"Found customtkinter at: {ctk_path}")
    
    # НЕ добавляем theme файлы вручную - они уже включены через collect_all
    # Только добавляем дополнительные ресурсы, если они не включены
    
except ImportError as e:
    print(f"ERROR: Cannot import customtkinter: {e}")
    print("Make sure customtkinter is installed: pip install customtkinter")
except Exception as e:
    print(f"Warning: Failed to check customtkinter path: {e}")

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
    a.zipfiles,
    a.datas,
    [],
    name='BoostyBookUploader',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,  # Отключаем UPX для избежания проблем с распаковкой
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # windowed mode
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
