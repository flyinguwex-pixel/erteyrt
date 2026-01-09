@echo off
chcp 65001 >nul
echo ========================================
echo Автоматическая пересборка exe файла
echo ========================================
echo.

REM Закрытие запущенного процесса
echo Закрытие BoostyBookUploader.exe (если запущен)...
taskkill /F /IM BoostyBookUploader.exe >NUL 2>&1
timeout /t 2 /nobreak >NUL

REM Удаление старых файлов сборки
if exist "build" (
    echo Удаление старой папки build...
    rmdir /s /q "build" 2>nul
)

if exist "dist\BoostyBookUploader.exe" (
    echo Удаление старого exe файла...
    del /F /Q "dist\BoostyBookUploader.exe" >NUL 2>&1
)

if exist "*.spec" (
    echo Удаление старых spec файлов...
    del /q "*.spec" 2>nul
)

echo.
echo Начало сборки...
echo.

REM Запуск безопасной сборки
call build_safe.bat
