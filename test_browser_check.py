"""
Тестовый скрипт для проверки функции check_playwright_browsers
"""
import sys
from pathlib import Path

# Добавляем путь к модулям
sys.path.insert(0, str(Path(__file__).parent))

from utils.playwright_installer import check_playwright_browsers
from utils.logger import setup_logger

def main():
    """Тестирование функции проверки браузеров"""
    print("=" * 60)
    print("Тест функции check_playwright_browsers")
    print("=" * 60)
    print()
    
    # Настройка логирования
    logger = setup_logger()
    logger.setLevel("DEBUG")
    
    # Проверка
    print("Выполняется проверка браузеров...")
    print()
    
    result = check_playwright_browsers()
    
    print("=" * 60)
    if result:
        print("✅ РЕЗУЛЬТАТ: Браузеры НАЙДЕНЫ!")
        print("=" * 60)
        print()
        print("Программа должна видеть браузеры и работать корректно.")
    else:
        print("❌ РЕЗУЛЬТАТ: Браузеры НЕ найдены")
        print("=" * 60)
        print()
        print("Проверьте:")
        print("1. Установлены ли браузеры: python -m playwright install chromium")
        print("2. Находятся ли они в: C:\\Users\\Я\\AppData\\Local\\ms-playwright\\")
        print()
        print("Запустите check_browsers.py для подробной диагностики.")
    
    print()
    input("Нажмите Enter для выхода...")

if __name__ == "__main__":
    main()

