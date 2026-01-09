@echo off
chcp 65001 >nul
echo ============================================================
echo Проверка установки браузеров Playwright
echo ============================================================
echo.

cd /d "%~dp0"
python check_browsers.py

echo.
pause

