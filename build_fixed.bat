@echo off
chcp 65001 >nul
echo ========================================
echo Сборка Boosty Book Uploader в exe файл
echo (Исправленная версия)
echo ========================================
echo.

REM Проверка и установка PyInstaller
python -c "import PyInstaller" 2>nul
if errorlevel 1 (
    echo Установка PyInstaller...
    pip install pyinstaller
    if errorlevel 1 (
        echo Ошибка установки PyInstaller
        pause
        exit /b 1
    )
)

echo.
echo Начало сборки exe файла...
echo Это может занять несколько минут...
echo.

REM Сборка с полным включением всех модулей
pyinstaller --name=BoostyBookUploader ^
    --onefile ^
    --windowed ^
    --add-data="core;core" ^
    --add-data="gui;gui" ^
    --add-data="database;database" ^
    --add-data="utils;utils" ^
    --hidden-import=customtkinter ^
    --hidden-import=customtkinter.windows ^
    --hidden-import=customtkinter.windows.widgets ^
    --hidden-import=customtkinter.windows.ctk_tk ^
    --hidden-import=customtkinter.windows.ctk_frame ^
    --hidden-import=customtkinter.windows.ctk_button ^
    --hidden-import=customtkinter.windows.ctk_label ^
    --hidden-import=customtkinter.windows.ctk_entry ^
    --hidden-import=customtkinter.windows.ctk_textbox ^
    --hidden-import=customtkinter.windows.ctk_checkbox ^
    --hidden-import=customtkinter.windows.ctk_scrollable_frame ^
    --hidden-import=customtkinter.windows.ctk_progressbar ^
    --hidden-import=customtkinter.windows.ctk_toplevel ^
    --hidden-import=playwright ^
    --hidden-import=playwright.sync_api ^
    --hidden-import=peewee ^
    --hidden-import=docx ^
    --hidden-import=docx.oxml ^
    --hidden-import=PIL ^
    --hidden-import=PIL.Image ^
    --hidden-import=PIL.ImageTk ^
    --hidden-import=PIL._tkinter_finder ^
    --hidden-import=tkinter ^
    --hidden-import=tkinter.ttk ^
    --hidden-import=tkinter.filedialog ^
    --hidden-import=tkinter.messagebox ^
    --hidden-import=darkdetect ^
    --collect-all=customtkinter ^
    --collect-submodules=customtkinter ^
    --collect-all=PIL ^
    --collect-all=playwright.driver ^
    --noconfirm ^
    --clean ^
    main.py

if errorlevel 1 (
    echo.
    echo ========================================
    echo ОШИБКА ПРИ СБОРКЕ!
    echo ========================================
    pause
    exit /b 1
)

echo.
echo ========================================
echo Сборка завершена успешно!
echo ========================================
echo.
echo exe файл находится в: dist\BoostyBookUploader.exe
echo.
echo Примечание: Пользователю нужно будет установить
echo браузеры Playwright командой:
echo   playwright install chromium
echo.
pause

