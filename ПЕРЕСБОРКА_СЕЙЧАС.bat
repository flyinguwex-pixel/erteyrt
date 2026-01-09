@echo off
chcp 65001 >nul
echo ========================================
echo БЫСТРАЯ ПЕРЕСБОРКА EXE
echo ========================================
echo.

REM Закрытие запущенного процесса
echo Закрытие BoostyBookUploader.exe (если запущен)...
taskkill /F /IM BoostyBookUploader.exe >NUL 2>&1
timeout /t 2 /nobreak >NUL

REM Удаление старого exe
if exist "dist\BoostyBookUploader.exe" (
    del /F /Q "dist\BoostyBookUploader.exe" >NUL 2>&1
)

REM Запуск безопасной сборки
call build_safe.bat
