"""
Парсер контента для переводчиков
Поддерживает разделитель для бесплатной/платной части главы
Поддерживает Markdown и HTML форматирование
"""
import logging
from pathlib import Path
from typing import Dict, Optional, Tuple
import re


class ContentParser:
    """Парсер контента с поддержкой разделителя бесплатной/платной части"""
    
    # Разделитель для бесплатной/платной части
    DEFAULT_CUT_MARKER = "/// CUT ///"
    
    # Альтернативные маркеры
    ALTERNATIVE_MARKERS = [
        "/// CUT ///",
        "---CUT---",
        "***CUT***",
        "<!-- CUT -->",
        "== CUT ==",
    ]
    
    def __init__(self, logger: logging.Logger, cut_marker: str = None):
        """
        Инициализация парсера
        
        Args:
            logger: Логгер
            cut_marker: Кастомный маркер разделителя (если None, используется DEFAULT_CUT_MARKER)
        """
        self.logger = logger
        self.cut_marker = cut_marker or self.DEFAULT_CUT_MARKER
    
    def parse_file(self, file_path: Path) -> Dict[str, str]:
        """
        Парсинг файла с разделителем
        
        Args:
            file_path: Путь к файлу
        
        Returns:
            Словарь с ключами:
            - 'free': бесплатная часть (до разделителя)
            - 'paid': платная часть (после разделителя)
            - 'full': весь текст (если разделителя нет)
            - 'has_cut': True если найден разделитель
        """
        try:
            if not file_path.exists():
                self.logger.error(f"Файл не найден: {file_path}")
                return {'free': '', 'paid': '', 'full': '', 'has_cut': False}
            
            # Определение кодировки
            content = self._read_file_with_encoding(file_path)
            
            # Поиск разделителя
            cut_pos = None
            used_marker = None
            
            for marker in [self.cut_marker] + [m for m in self.ALTERNATIVE_MARKERS if m != self.cut_marker]:
                pos = content.find(marker)
                if pos != -1:
                    cut_pos = pos
                    used_marker = marker
                    break
            
            if cut_pos is not None:
                # Найден разделитель
                free_part = content[:cut_pos].strip()
                paid_part = content[cut_pos + len(used_marker):].strip()
                
                # Удаляем маркер из текста
                free_part = free_part.replace(used_marker, "").strip()
                paid_part = paid_part.replace(used_marker, "").strip()
                
                self.logger.info(f"Найден разделитель '{used_marker}' в файле {file_path.name}")
                
                return {
                    'free': free_part,
                    'paid': paid_part,
                    'full': content.replace(used_marker, "").strip(),
                    'has_cut': True,
                }
            else:
                # Разделитель не найден - весь текст как бесплатная часть
                self.logger.debug(f"Разделитель не найден в файле {file_path.name}")
                return {
                    'free': content.strip(),
                    'paid': '',
                    'full': content.strip(),
                    'has_cut': False,
                }
                
        except Exception as e:
            self.logger.error(f"Ошибка парсинга файла {file_path}: {e}", exc_info=True)
            return {'free': '', 'paid': '', 'full': '', 'has_cut': False}
    
    def _read_file_with_encoding(self, file_path: Path) -> str:
        """
        Чтение файла с автоматическим определением кодировки
        
        Args:
            file_path: Путь к файлу
        
        Returns:
            Содержимое файла как строка
        """
        encodings = ['utf-8', 'utf-8-sig', 'cp1251', 'windows-1251', 'latin-1']
        
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    return f.read()
            except UnicodeDecodeError:
                continue
            except Exception as e:
                self.logger.warning(f"Ошибка чтения с кодировкой {encoding}: {e}")
                continue
        
        # Если ничего не помогло, пробуем с ошибками
        try:
            with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                return f.read()
        except Exception as e:
            self.logger.error(f"Критическая ошибка чтения файла {file_path}: {e}")
            return ""
    
    def parse_folder(self, folder_path: Path) -> Dict[int, Dict[str, str]]:
        """
        Парсинг всех файлов в папке (сортировка по номерам)
        
        Args:
            folder_path: Путь к папке с файлами
        
        Returns:
            Словарь {номер_главы: parsed_content}
        """
        result = {}
        
        if not folder_path.exists() or not folder_path.is_dir():
            self.logger.error(f"Папка не найдена: {folder_path}")
            return result
        
        # Получаем все текстовые файлы
        text_files = list(folder_path.glob("*.txt")) + list(folder_path.glob("*.md"))
        
        # Извлекаем номера из имен файлов
        files_with_numbers = []
        for file_path in text_files:
            # Ищем числа в имени файла
            numbers = re.findall(r'\d+', file_path.stem)
            if numbers:
                # Берем первое или последнее число (в зависимости от формата)
                # Обычно формат: "1.txt", "chapter_2.txt", "glava-10.txt"
                number = int(numbers[0]) if len(numbers) == 1 else int(numbers[-1])
                files_with_numbers.append((number, file_path))
        
        # Сортируем по номерам
        files_with_numbers.sort(key=lambda x: x[0])
        
        self.logger.info(f"Найдено {len(files_with_numbers)} файлов в папке {folder_path}")
        
        # Парсим каждый файл
        for number, file_path in files_with_numbers:
            parsed = self.parse_file(file_path)
            result[number] = parsed
            self.logger.debug(f"Глава {number}: free={len(parsed['free'])} chars, paid={len(parsed['paid'])} chars")
        
        return result
    
    def format_content_for_boosty(self, content: str, preserve_formatting: bool = True) -> str:
        """
        Форматирование контента для Boosty
        
        Args:
            content: Исходный текст
            preserve_formatting: Сохранять форматирование (переносы строк, Markdown)
        
        Returns:
            Отформатированный текст
        """
        if not preserve_formatting:
            return content.strip()
        
        # Сохраняем переносы строк
        result = content.strip()
        
        # Преобразование Markdown в HTML (базовое)
        # Заголовки
        result = re.sub(r'^# (.+)$', r'<h1>\1</h1>', result, flags=re.MULTILINE)
        result = re.sub(r'^## (.+)$', r'<h2>\1</h2>', result, flags=re.MULTILINE)
        result = re.sub(r'^### (.+)$', r'<h3>\1</h3>', result, flags=re.MULTILINE)
        
        # Жирный текст
        result = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', result)
        result = re.sub(r'__(.+?)__', r'<strong>\1</strong>', result)
        
        # Курсив
        result = re.sub(r'\*(.+?)\*', r'<em>\1</em>', result)
        result = re.sub(r'_(.+?)_', r'<em>\1</em>', result)
        
        # Переносы строк -> <br>
        result = result.replace('\n\n', '\n</p><p>\n')
        result = result.replace('\n', '<br>\n')
        
        # Обертываем в параграфы
        if not result.startswith('<'):
            result = f'<p>{result}</p>'
        
        return result
    
    def get_title_from_filename(self, file_path: Path) -> str:
        """
        Извлечение заголовка из имени файла
        
        Args:
            file_path: Путь к файлу
        
        Returns:
            Заголовок (имя файла без расширения и номеров)
        """
        name = file_path.stem
        
        # Удаляем числа
        name = re.sub(r'\d+', '', name).strip()
        
        # Удаляем разделители
        name = re.sub(r'[_-]', ' ', name).strip()
        
        # Делаем первую букву заглавной
        if name:
            name = name[0].upper() + name[1:] if len(name) > 1 else name.upper()
        
        return name if name else "Глава"
