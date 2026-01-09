"""
Boosty Book Uploader - Главный файл приложения
Автоматизация публикации глав книг на платформе Boosty.to
"""
import customtkinter as ctk
import sys
import os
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

def main():
    """Точка входа в приложение"""
    # Настройка логирования
    logger = setup_logger()
    logger.info("Запуск приложения Boosty Book Uploader")
    
    # Проверка наличия браузеров Playwright (только предупреждение, не блокируем запуск)
    browsers_installed = check_playwright_browsers()
    if browsers_installed:
        logger.info("✅ Браузеры Playwright установлены и готовы к работе")
    else:
        logger.warning("⚠️ Браузеры Playwright не установлены. Пользователю будет предложено установить их при первом использовании.")
    
    # Создание главного окна
    root = ctk.CTk()
    root.title("Boosty Book Uploader")
    root.geometry("1200x800")
    root.minsize(800, 600)
    
    # Инициализация главного окна
    app = MainWindow(root, logger)
    
    try:
        root.mainloop()
    except KeyboardInterrupt:
        logger.info("Приложение закрыто пользователем")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()

