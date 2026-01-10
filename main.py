"""
Boosty Bot-Publisher - Главный файл приложения
Специализированный бот-издатель для переводчиков книг/ранобэ на Boosty.to
"""
import customtkinter as ctk
import sys
import os
import argparse
from pathlib import Path

# Определение базовой директории (для работы как exe и как скрипт)
if getattr(sys, 'frozen', False):
    # Если запущено как exe
    BASE_DIR = Path(sys._MEIPASS)
    APP_DIR = Path(sys.executable).parent
else:
    # Если запущено как скрипт
    BASE_DIR = Path(__file__).parent
    APP_DIR = BASE_DIR

# Добавляем корневую директорию в путь для импортов
sys.path.insert(0, str(BASE_DIR))

# Установка рабочей директории
os.chdir(APP_DIR)

from gui.main_window import MainWindow
from utils.logger import setup_logger
from utils.config import Config
from utils.playwright_installer import check_playwright_browsers

# Настройка темы
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


def parse_arguments():
    """Парсинг аргументов командной строки"""
    parser = argparse.ArgumentParser(
        description="Boosty Bot-Publisher - Планировщик публикаций для переводчиков"
    )
    parser.add_argument(
        '--login',
        action='store_true',
        help='Принудительный вход в Boosty (открыть браузер для ручной авторизации)'
    )
    return parser.parse_args()


def main():
    """Точка входа в приложение"""
    # Парсинг аргументов
    args = parse_arguments()
    
    # Настройка логирования
    logger = setup_logger()
    logger.info("Запуск приложения Boosty Bot-Publisher")
    
    if args.login:
        logger.info("Режим принудительного входа (--login)")
    
    # Проверка наличия браузеров Playwright (только предупреждение, не блокируем запуск)
    browsers_installed = check_playwright_browsers()
    if browsers_installed:
        logger.info("✅ Браузеры Playwright установлены и готовы к работе")
    else:
        logger.warning("⚠️ Браузеры Playwright не установлены. Пользователю будет предложено установить их при первом использовании.")
    
    # Создание главного окна
    root = ctk.CTk()
    root.title("Boosty Bot-Publisher")
    root.geometry("1200x800")
    root.minsize(800, 600)
    
    # Инициализация главного окна
    app = MainWindow(root, logger, force_login=args.login)
    
    try:
        root.mainloop()
    except KeyboardInterrupt:
        logger.info("Приложение закрыто пользователем")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()

