"""
Модуль для работы с конфигурацией приложения
"""
import json
import os
from pathlib import Path
from typing import Dict, Any

class Config:
    """Класс для управления конфигурацией приложения"""
    
    def __init__(self, config_file="config.json"):
        """
        Инициализация конфигурации
        
        Args:
            config_file: Путь к файлу конфигурации
        """
        # Определение базовой директории
        import sys
        if getattr(sys, 'frozen', False):
            # Если запущено как exe
            base_dir = Path(sys.executable).parent
        else:
            # Если запущено как скрипт
            base_dir = Path(__file__).parent.parent
        
        self.config_file = base_dir / config_file
        self.config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Загрузка конфигурации из файла или создание дефолтной"""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Ошибка загрузки конфигурации: {e}")
                return self._default_config()
        else:
            config = self._default_config()
            self.save_config(config)
            return config
    
    def _default_config(self) -> Dict[str, Any]:
        """Дефолтная конфигурация"""
        return {
            "app": {
                "theme": "dark",
                "window_width": 1200,
                "window_height": 800
            },
            "boosty": {
                "base_url": "https://boosty.to",
                "delay_min": 3,
                "delay_max": 8,
                "timeout": 30
            },
            "book": {
                "chapter_patterns": [
                    r"Глава\s+\d+",
                    r"Chapter\s+\d+",
                    r"Часть\s+\d+",
                    r"Part\s+\d+"
                ],
                "custom_separator": "",
                "strip_markdown": False
            },
            "database": {
                "path": "data/boosty_uploader.db"
            }
        }
    
    def save_config(self, config: Dict[str, Any] = None):
        """Сохранение конфигурации в файл"""
        if config is None:
            config = self.config
        
        try:
            self.config_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=4)
        except Exception as e:
            # Если не удалось сохранить, логируем ошибку, но не падаем
            import logging
            logger = logging.getLogger("BoostyBookUploader")
            logger.error(f"Ошибка сохранения конфигурации: {e}", exc_info=True)
    
    def get(self, key: str, default=None):
        """Получение значения конфигурации по ключу (поддерживает вложенные ключи через точку)"""
        keys = key.split('.')
        value = self.config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def set(self, key: str, value: Any):
        """Установка значения конфигурации"""
        keys = key.split('.')
        config = self.config
        
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        config[keys[-1]] = value
        self.save_config()

