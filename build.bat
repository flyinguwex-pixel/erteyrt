@echo off
chcp 65001 >nul
echo ========================================
echo Сборка Boosty Book Uploader в exe файл
echo ========================================
echo.

REM Проверка установки PyInstaller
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
echo Начало сборки...
echo.

REM Запуск сборки
python build_exe.py

if errorlevel 1 (
    echo.
    echo Ошибка при сборке!
    pause
    exit /b 1
)

echo.
echo ========================================
echo Сборка завершена!
echo exe файл: dist\BoostyBookUploader.exe
echo ========================================
echo.
pause

