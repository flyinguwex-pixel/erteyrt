"""
Планировщик публикаций для Boosty
Поддерживает отложенную публикацию с настройкой времени в интерфейсе Boosty
"""
import logging
import sys
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import json
import time


class BoostyScheduler:
    """Планировщик публикаций глав"""
    
    def __init__(self, logger: logging.Logger, history_file: str = "published_history.json"):
        """
        Инициализация планировщика
        
        Args:
            logger: Логгер
            history_file: Имя файла для истории публикаций
        """
        self.logger = logger
        
        # Определение пути к файлу истории
        if hasattr(sys, 'frozen') and sys.frozen:
            base_dir = Path(sys.executable).parent
        else:
            base_dir = Path(__file__).parent.parent
        
        self.history_file = base_dir / "data" / history_file
        self.history_file.parent.mkdir(exist_ok=True)
        
        # История публикаций
        self.history = self._load_history()
    
    def _load_history(self) -> Dict:
        """
        Загрузка истории публикаций
        
        Returns:
            Словарь с историей
        """
        try:
            if self.history_file.exists():
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            self.logger.error(f"Ошибка загрузки истории: {e}")
        
        return {
            'published_files': [],
            'scheduled_posts': [],
            'last_update': datetime.now().isoformat(),
        }
    
    def _save_history(self):
        """Сохранение истории публикаций"""
        try:
            self.history['last_update'] = datetime.now().isoformat()
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(self.history, f, indent=2, ensure_ascii=False)
        except Exception as e:
            self.logger.error(f"Ошибка сохранения истории: {e}", exc_info=True)
    
    def is_file_published(self, file_path: Path) -> bool:
        """
        Проверка, была ли глава уже опубликована
        
        Args:
            file_path: Путь к файлу
        
        Returns:
            True если файл уже опубликован
        """
        file_str = str(file_path.resolve())
        return file_str in self.history.get('published_files', [])
    
    def mark_as_published(self, file_path: Path, post_url: str = None):
        """
        Отметка файла как опубликованного
        
        Args:
            file_path: Путь к файлу
            post_url: URL опубликованного поста
        """
        file_str = str(file_path.resolve())
        if file_str not in self.history['published_files']:
            self.history['published_files'].append(file_str)
        
        if post_url:
            self.history.setdefault('published_posts', {})[file_str] = {
                'url': post_url,
                'published_at': datetime.now().isoformat(),
            }
        
        self._save_history()
    
    def calculate_publish_date(self, file_number: int, start_date: datetime, interval_hours: int) -> datetime:
        """
        Вычисление даты публикации для главы
        
        Args:
            file_number: Номер файла (1, 2, 3...)
            start_date: Стартовая дата/время
            interval_hours: Интервал в часах между публикациями
        
        Returns:
            Дата и время публикации
        """
        # Вычисляем: StartDate + (номер_главы - 1) * интервал
        # Глава 1 публикуется в start_date
        # Глава 2 публикуется в start_date + interval
        # И так далее
        hours_offset = (file_number - 1) * interval_hours
        publish_date = start_date + timedelta(hours=hours_offset)
        
        return publish_date
    
    def create_schedule_plan(self, files: Dict[int, Dict], start_date: datetime, interval_hours: int) -> List[Dict]:
        """
        Создание плана публикаций
        
        Args:
            files: Словарь {номер: parsed_content} из ContentParser
            start_date: Стартовая дата/время
            interval_hours: Интервал в часах между публикациями
        
        Returns:
            Список задач публикации
        """
        schedule = []
        
        for file_number, content_data in sorted(files.items()):
            publish_date = self.calculate_publish_date(file_number, start_date, interval_hours)
            
            schedule.append({
                'file_number': file_number,
                'publish_date': publish_date.isoformat(),
                'content': content_data,
                'status': 'pending',  # pending, scheduled, published, error
            })
        
        self.logger.info(f"Создан план публикаций: {len(schedule)} глав")
        return schedule
    
    def filter_pending_files(self, folder_path: Path, files: Dict[int, Dict]) -> Dict[int, Dict]:
        """
        Фильтрация файлов - только неопубликованные
        
        Args:
            folder_path: Путь к папке с файлами
            files: Словарь {номер: parsed_content}
        
        Returns:
            Отфильтрованный словарь
        """
        pending = {}
        
        text_files = list(folder_path.glob("*.txt")) + list(folder_path.glob("*.md"))
        
        # Создаем маппинг номер -> путь
        number_to_path = {}
        for file_path in text_files:
            import re
            numbers = re.findall(r'\d+', file_path.stem)
            if numbers:
                number = int(numbers[0]) if len(numbers) == 1 else int(numbers[-1])
                number_to_path[number] = file_path
        
        for number, content_data in files.items():
            file_path = number_to_path.get(number)
            if file_path and not self.is_file_published(file_path):
                pending[number] = content_data
            elif not file_path:
                self.logger.warning(f"Файл для главы {number} не найден")
        
        self.logger.info(f"Отфильтровано: {len(pending)} неопубликованных глав из {len(files)}")
        return pending
