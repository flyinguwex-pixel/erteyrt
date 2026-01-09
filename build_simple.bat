@echo off
chcp 65001 >nul
echo ========================================
echo Сборка Boosty Book Uploader в exe файл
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

REM Сборка с использованием spec файла
pyinstaller BoostyBookUploader.spec --clean --noconfirm

if errorlevel 1 (
    echo.
    echo Попытка сборки без spec файла...
    pyinstaller --name=BoostyBookUploader ^
        --onefile ^
        --windowed ^
        --add-data="core;core" ^
        --add-data="gui;gui" ^
        --add-data="database;database" ^
        --add-data="utils;utils" ^
        --hidden-import=customtkinter ^
        --hidden-import=playwright ^
        --hidden-import=peewee ^
        --hidden-import=docx ^
        --hidden-import=PIL ^
        --hidden-import=tkinter ^
        --hidden-import=tkinter.ttk ^
        --hidden-import=tkinter.filedialog ^
        --hidden-import=tkinter.messagebox ^
        --hidden-import=customtkinter.windows ^
        --hidden-import=customtkinter.windows.widgets ^
        --hidden-import=darkdetect ^
        --collect-all=customtkinter ^
        --collect-submodules=customtkinter ^
        --collect-all=PIL ^
        --noconfirm ^
        --clean ^
        main.py
)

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

