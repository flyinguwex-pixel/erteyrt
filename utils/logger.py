"""
Модуль для настройки логирования
"""
import logging
import os
from pathlib import Path
from datetime import datetime

def setup_logger(name="BoostyBookUploader", log_dir="logs"):
    """
    Настройка логгера с записью в файл и консоль
    
    Args:
        name: Имя логгера
        log_dir: Директория для логов
    
    Returns:
        Настроенный логгер
    """
    # Определение директории для логов (рядом с exe или скриптом)
    import sys
    if getattr(sys, 'frozen', False):
        # Если запущено как exe
        base_dir = Path(sys.executable).parent
    else:
        # Если запущено как скрипт
        base_dir = Path(__file__).parent.parent
    
    # Создаем директорию для логов
    log_path = base_dir / log_dir
    log_path.mkdir(exist_ok=True)
    
    # Имя файла лога с датой
    log_file = log_path / f"app_{datetime.now().strftime('%Y%m%d')}.log"
    
    # Настройка формата
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Логгер
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)
    
    # Очистка существующих обработчиков
    logger.handlers.clear()
    
    # Обработчик для файла
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    
    # Обработчик для консоли
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    
    # Добавляем обработчики
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger

