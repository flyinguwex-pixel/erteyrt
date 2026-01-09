"""
Скрипт для сборки exe файла приложения
"""
import PyInstaller.__main__
import sys
import os
from pathlib import Path

def build_exe():
    """Сборка exe файла"""
    # Путь к main.py
    main_script = Path(__file__).parent / "main.py"
    
    # Параметры для PyInstaller
    args = [
        str(main_script),
        '--name=BoostyBookUploader',
        '--onefile',  # Один exe файл
        '--windowed',  # Без консоли (GUI приложение)
        '--icon=NONE',  # Можно добавить иконку позже
        '--add-data=core;core',  # Включить папку core
        '--add-data=gui;gui',  # Включить папку gui
        '--add-data=database;database',  # Включить папку database
        '--add-data=utils;utils',  # Включить папку utils
        '--hidden-import=customtkinter',
        '--hidden-import=customtkinter.windows',
        '--hidden-import=customtkinter.windows.widgets',
        '--hidden-import=customtkinter.windows.ctk_tk',
        '--hidden-import=customtkinter.windows.ctk_frame',
        '--hidden-import=customtkinter.windows.ctk_button',
        '--hidden-import=customtkinter.windows.ctk_label',
        '--hidden-import=customtkinter.windows.ctk_entry',
        '--hidden-import=customtkinter.windows.ctk_textbox',
        '--hidden-import=customtkinter.windows.ctk_checkbox',
        '--hidden-import=customtkinter.windows.ctk_scrollable_frame',
        '--hidden-import=customtkinter.windows.ctk_progressbar',
        '--hidden-import=customtkinter.windows.ctk_toplevel',
        '--hidden-import=playwright',
        '--hidden-import=playwright.sync_api',
        '--hidden-import=peewee',
        '--hidden-import=docx',
        '--hidden-import=docx.oxml',
        '--hidden-import=PIL',
        '--hidden-import=PIL.Image',
        '--hidden-import=PIL.ImageTk',
        '--hidden-import=PIL._tkinter_finder',
        '--hidden-import=tkinter',
        '--hidden-import=tkinter.ttk',
        '--hidden-import=tkinter.filedialog',
        '--hidden-import=tkinter.messagebox',
        '--hidden-import=darkdetect',
        '--collect-all=customtkinter',
        '--collect-submodules=customtkinter',
        '--collect-all=PIL',
        '--noconfirm',  # Перезаписать без подтверждения
        '--clean',  # Очистить кеш перед сборкой
    ]
    
    print("Начало сборки exe файла...")
    print(f"Скрипт: {main_script}")
    print("Параметры:", ' '.join(args))
    
    try:
        PyInstaller.__main__.run(args)
        print("\n✓ Сборка завершена успешно!")
        print(f"exe файл находится в: dist\\BoostyBookUploader.exe")
    except Exception as e:
        print(f"\n✗ Ошибка при сборке: {e}")
        sys.exit(1)

if __name__ == "__main__":
    build_exe()

