"""
Диагностический скрипт для проверки браузеров Playwright
"""
import sys
from pathlib import Path

# Добавляем путь к модулям
sys.path.insert(0, str(Path(__file__).parent))

from utils.playwright_installer import check_playwright_browsers
from utils.logger import setup_logger
import platform

def main():
    """Диагностика браузеров Playwright"""
    print("=" * 70)
    print("ДИАГНОСТИКА БРАУЗЕРОВ PLAYWRIGHT")
    print("=" * 70)
    print()
    
    # Настройка логирования
    logger = setup_logger()
    logger.setLevel("INFO")
    
    # Информация о системе
    print("Информация о системе:")
    print(f"  Платформа: {platform.system()} {platform.release()}")
    print(f"  Пользователь: {Path.home().name}")
    print()
    
    # Определение пути
    if platform.system() == "Windows":
        playwright_dir = Path.home() / "AppData" / "Local" / "ms-playwright"
    else:
        playwright_dir = Path.home() / ".cache" / "ms-playwright"
    
    print(f"Ожидаемый путь к браузерам:")
    print(f"  {playwright_dir}")
    print(f"  Существует: {playwright_dir.exists()}")
    print()
    
    if playwright_dir.exists():
        print("Содержимое директории:")
        try:
            items = list(playwright_dir.iterdir())
            if items:
                for item in items:
                    print(f"  - {item.name} ({'директория' if item.is_dir() else 'файл'})")
            else:
                print("  (пусто)")
        except Exception as e:
            print(f"  Ошибка чтения: {e}")
        print()
        
        # Поиск Chromium
        chromium_dirs = list(playwright_dir.glob("chromium-*"))
        print(f"Найдено директорий Chromium: {len(chromium_dirs)}")
        for chrom_dir in chromium_dirs:
            print(f"  - {chrom_dir.name}")
            
            # Проверка chrome.exe
            if platform.system() == "Windows":
                chrome_exe = chrom_dir / "chrome-win" / "chrome.exe"
            elif platform.system() == "Darwin":
                chrome_exe = chrom_dir / "chrome-mac" / "Chromium.app" / "Contents" / "MacOS" / "Chromium"
            else:
                chrome_exe = chrom_dir / "chrome-linux" / "chrome"
            
            print(f"    Путь к chrome.exe: {chrome_exe}")
            print(f"    Существует: {chrome_exe.exists()}")
            
            if chrome_exe.exists():
                try:
                    size = chrome_exe.stat().st_size
                    size_mb = size / (1024 * 1024)
                    print(f"    Размер: {size_mb:.1f} МБ")
                    if size > 0:
                        print(f"    ✅ ФАЙЛ ВАЛИДЕН")
                    else:
                        print(f"    ❌ ФАЙЛ ПУСТОЙ")
                except Exception as e:
                    print(f"    ❌ Ошибка проверки: {e}")
            print()
    else:
        print("❌ Директория браузеров не найдена!")
        print()
        print("Браузеры не установлены.")
        print("Выполните: python -m playwright install chromium")
        print()
        return
    
    # Проверка через функцию
    print("=" * 70)
    print("Проверка через функцию check_playwright_browsers():")
    print("=" * 70)
    print()
    
    result = check_playwright_browsers()
    
    print()
    print("=" * 70)
    if result:
        print("✅ РЕЗУЛЬТАТ: Браузеры НАЙДЕНЫ функцией check_playwright_browsers()")
        print("=" * 70)
        print()
        print("Программа должна видеть браузеры.")
        print("Если программа все еще не видит браузеры:")
        print("  1. Перезапустите приложение")
        print("  2. Проверьте логи в папке logs/")
        print("  3. Убедитесь, что используете последнюю версию программы")
    else:
        print("❌ РЕЗУЛЬТАТ: Браузеры НЕ найдены функцией check_playwright_browsers()")
        print("=" * 70)
        print()
        print("Возможные причины:")
        print("  1. Браузеры установлены не полностью")
        print("  2. Неправильный путь к браузерам")
        print("  3. Проблемы с правами доступа")
        print()
        print("Попробуйте переустановить:")
        print("  python -m playwright install --force chromium")
    
    print()
    input("Нажмите Enter для выхода...")

if __name__ == "__main__":
    main()

