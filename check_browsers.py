"""
Скрипт для проверки установки браузеров Playwright
"""
import os
from pathlib import Path

def check_playwright_browsers():
    """Проверка наличия установленных браузеров Playwright"""
    playwright_dir = Path.home() / "AppData" / "Local" / "ms-playwright"
    
    print("=" * 60)
    print("Проверка установки браузеров Playwright")
    print("=" * 60)
    print()
    
    if not playwright_dir.exists():
        print("❌ Директория браузеров не найдена!")
        print(f"   Путь: {playwright_dir}")
        print()
        print("Браузеры НЕ установлены.")
        print("Выполните команду: python -m playwright install chromium")
        return False
    
    print(f"✓ Директория найдена: {playwright_dir}")
    print()
    
    # Проверка Chromium
    chromium_dirs = list(playwright_dir.glob("chromium-*"))
    if chromium_dirs:
        print(f"✓ Chromium установлен: {len(chromium_dirs)} версия(й)")
        for chrom_dir in chromium_dirs:
            chrome_exe = chrom_dir / "chrome-win" / "chrome.exe"
            if chrome_exe.exists():
                size_mb = sum(f.stat().st_size for f in chrom_dir.rglob("*") if f.is_file()) / (1024 * 1024)
                print(f"   - {chrom_dir.name} ({size_mb:.1f} МБ)")
                print(f"     Исполняемый файл: {chrome_exe}")
            else:
                print(f"   - {chrom_dir.name} (неполная установка)")
    else:
        print("❌ Chromium НЕ установлен")
    
    print()
    
    # Проверка других компонентов
    ffmpeg_dirs = list(playwright_dir.glob("ffmpeg-*"))
    if ffmpeg_dirs:
        print(f"✓ FFmpeg установлен: {len(ffmpeg_dirs)} версия(й)")
    
    winldd_dirs = list(playwright_dir.glob("winldd-*"))
    if winldd_dirs:
        print(f"✓ WinLDD установлен: {len(winldd_dirs)} версия(й)")
    
    print()
    
    # Итоговая проверка
    if chromium_dirs:
        chrome_exe = chromium_dirs[0] / "chrome-win" / "chrome.exe"
        if chrome_exe.exists():
            print("=" * 60)
            print("✅ БРАУЗЕРЫ УСТАНОВЛЕНЫ И ГОТОВЫ К ИСПОЛЬЗОВАНИЮ!")
            print("=" * 60)
            return True
        else:
            print("=" * 60)
            print("⚠️  Браузеры установлены, но неполностью")
            print("   Попробуйте переустановить: python -m playwright install --force chromium")
            print("=" * 60)
            return False
    else:
        print("=" * 60)
        print("❌ БРАУЗЕРЫ НЕ УСТАНОВЛЕНЫ")
        print("=" * 60)
        print()
        print("Для установки выполните:")
        print("  python -m playwright install chromium")
        print()
        return False

if __name__ == "__main__":
    try:
        check_playwright_browsers()
    except Exception as e:
        print(f"Ошибка при проверке: {e}")
        import traceback
        traceback.print_exc()

