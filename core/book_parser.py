"""
Модуль для парсинга файлов книг и разбиения на главы
"""
import re
import logging
from pathlib import Path
from typing import List, Dict
from docx import Document

class BookParser:
    """Парсер для разбиения книг на главы"""
    
    def __init__(self, logger: logging.Logger):
        """
        Инициализация парсера
        
        Args:
            logger: Логгер
        """
        self.logger = logger
        # Паттерны для поиска глав
        self.chapter_patterns = [
            r'Глава\s+\d+',
            r'Chapter\s+\d+',
            r'Часть\s+\d+',
            r'Part\s+\d+',
            r'ГЛАВА\s+\d+',
            r'CHAPTER\s+\d+',
            r'^\d+\.',  # Просто номер главы
            r'Глава\s+\d+\s*[—\-–]',  # Глава 1 —
            r'Глава\s+\d+\s*:',  # Глава 1:
            r'Глава\s+\d+\s*\.',  # Глава 1.
            r'Глава\s+\d+\s+[«"]',  # Глава 1 «
            r'^\s*Глава\s+\d+',  # С пробелами в начале
            r'^\s*\d+\s*[—\-–]',  # 1 —
            r'^\s*\d+\s*\.',  # 1.
            r'^\s*\d+\s*:',  # 1:
        ]
        # Паттерны для Markdown заголовков
        self.md_patterns = [
            r'^#+\s+\[Глава\s+\d+',  # # [Глава 1 ...] - специальный формат
            r'^#+\s+\[Chapter\s+\d+',  # # [Chapter 1 ...]
            r'^#+\s+\[Часть\s+\d+',  # # [Часть 1 ...]
            r'^#+\s+\[Part\s+\d+',  # # [Part 1 ...]
            r'^#+\s+(Глава\s+\d+)',  # # Глава 1, ## Глава 2 и т.д.
            r'^#+\s+(Chapter\s+\d+)',
            r'^#+\s+(Часть\s+\d+)',
            r'^#+\s+(Part\s+\d+)',
            r'^#+\s+(\d+\.)',  # # 1., ## 2. и т.д.
        ]
        self.strip_markdown = False  # Сохранять ли Markdown разметку
    
    def parse_file(self, file_path: str) -> List[Dict[str, str]]:
        """
        Парсинг файла книги и разбиение на главы
        
        Args:
            file_path: Путь к файлу книги
        
        Returns:
            Список словарей с ключами 'title' и 'content'
        """
        file_path_obj = Path(file_path)
        file_ext = file_path_obj.suffix.lower()
        
        self.logger.info(f"Парсинг файла: {file_path}, тип: {file_ext}")
        
        if file_ext == '.txt':
            return self._parse_txt(file_path)
        elif file_ext == '.docx':
            return self._parse_docx(file_path)
        elif file_ext == '.md' or file_ext == '.markdown':
            return self._parse_md(file_path)
        else:
            raise ValueError(f"Неподдерживаемый формат файла: {file_ext}")
    
    def _parse_txt(self, file_path: str) -> List[Dict[str, str]]:
        """Парсинг текстового файла"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except UnicodeDecodeError:
            # Попытка с другой кодировкой
            with open(file_path, 'r', encoding='cp1251') as f:
                content = f.read()
        
        return self._split_into_chapters(content)
    
    def _parse_docx(self, file_path: str) -> List[Dict[str, str]]:
        """Парсинг DOCX файла"""
        doc = Document(file_path)
        content = '\n'.join([paragraph.text for paragraph in doc.paragraphs])
        return self._split_into_chapters(content)
    
    def _parse_md(self, file_path: str) -> List[Dict[str, str]]:
        """Парсинг Markdown файла"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except UnicodeDecodeError:
            # Попытка с другой кодировкой
            with open(file_path, 'r', encoding='cp1251') as f:
                content = f.read()
        
        return self._split_into_chapters_md(content)
    
    def _split_into_chapters(self, content: str) -> List[Dict[str, str]]:
        """
        Разбиение текста на главы
        
        Args:
            content: Текст книги
        
        Returns:
            Список глав
        """
        chapters = []
        
        # Поиск всех совпадений с паттернами глав
        matches = []
        for pattern in self.chapter_patterns:
            for match in re.finditer(pattern, content, re.IGNORECASE | re.MULTILINE):
                # Получаем строку с заголовком (берем строку целиком)
                line_start = content.rfind('\n', 0, match.start()) + 1
                line_end = content.find('\n', match.end())
                if line_end == -1:
                    line_end = len(content)
                
                full_line = content[line_start:line_end].strip()
                matches.append((match.start(), full_line))
        
        # Дополнительный поиск по строкам (для случаев, когда паттерн не сработал)
        if not matches:
            lines = content.split('\n')
            for i, line in enumerate(lines):
                line_stripped = line.strip()
                # Проверяем, начинается ли строка с номера главы
                if re.match(r'^\s*(\d+|Глава\s+\d+|Chapter\s+\d+)', line_stripped, re.IGNORECASE):
                    pos = sum(len(lines[j]) + 1 for j in range(i))  # Позиция начала строки
                    matches.append((pos, line_stripped))
        
        if not matches:
            # Если главы не найдены, создаем одну главу из всего текста
            self.logger.warning("Главы не найдены, создается одна глава")
            return [{
                'title': 'Глава 1',
                'content': content.strip()
            }]
        
        # Сортировка по позиции
        matches.sort(key=lambda x: x[0])
        
        # Удаление дубликатов (если один заголовок найден несколько раз)
        unique_matches = []
        seen_positions = set()
        for match in matches:
            # Группируем близкие позиции (в пределах 50 символов)
            pos = match[0]
            is_duplicate = False
            for seen_pos in seen_positions:
                if abs(pos - seen_pos) < 50:
                    is_duplicate = True
                    break
            if not is_duplicate:
                unique_matches.append(match)
                seen_positions.add(pos)
        
        # Разбиение на главы
        for i, (pos, title) in enumerate(unique_matches):
            start_pos = pos
            end_pos = unique_matches[i + 1][0] if i + 1 < len(unique_matches) else len(content)
            
            chapter_content = content[start_pos:end_pos].strip()
            
            # Очистка заголовка от лишних символов
            title = title.strip()
            # Убираем лишние символы в начале/конце
            title = re.sub(r'^[—\-–\s]+', '', title)
            title = re.sub(r'[—\-–\s]+$', '', title)
            
            # Если заголовок слишком длинный, обрезаем
            if len(title) > 200:
                title = title[:200] + '...'
            
            chapters.append({
                'title': title if title else f'Глава {i + 1}',
                'content': chapter_content
            })
        
        self.logger.info(f"Найдено глав: {len(chapters)}")
        return chapters
    
    def _split_into_chapters_md(self, content: str) -> List[Dict[str, str]]:
        """
        Разбиение Markdown текста на главы
        
        Args:
            content: Markdown текст книги
        
        Returns:
            Список глав
        """
        chapters = []
        lines = content.split('\n')
        
        # Поиск всех заголовков (Markdown заголовки начинаются с #)
        matches = []
        processed_lines = set()  # Отслеживаем обработанные строки, чтобы избежать дубликатов
        
        # Поиск через Markdown заголовки (приоритетный способ для .md файлов)
        for i, line in enumerate(lines):
            line_stripped = line.strip()
            
            # Проверка на Markdown заголовок (#, ##, ### и т.д.)
            if line_stripped.startswith('#'):
                # Извлечение текста заголовка (убираем # и пробелы)
                header_text = re.sub(r'^#+\s*', '', line_stripped).strip()
                
                # Специальный формат: # [Глава 1  «Название» :|: :|: 1 :|: ]
                # Или просто: # [Глава 1 ...]
                bracket_match = re.match(r'^\s*\[(Глава|Chapter|Часть|Part)\s+(\d+)\s*(.*?)\]', header_text, re.IGNORECASE)
                if bracket_match:
                    chapter_type = bracket_match.group(1)
                    chapter_num = bracket_match.group(2)
                    chapter_title_part = bracket_match.group(3).strip() if bracket_match.lastindex >= 3 else ""
                    
                    # Извлечение названия главы из части после номера
                    # Формат: «Название» или просто текст
                    title_match = re.search(r'«([^»]+)»', chapter_title_part)
                    if title_match:
                        chapter_name = title_match.group(1)
                        title = f"{chapter_type} {chapter_num}  «{chapter_name}»"
                    else:
                        # Если нет кавычек, берем текст до первого :|: или до конца
                        # Убираем все :|: и лишние пробелы
                        clean_title = re.sub(r'\s*:\|:\s*.*$', '', chapter_title_part).strip()
                        if clean_title:
                            title = f"{chapter_type} {chapter_num}  {clean_title}"
                        else:
                            title = f"{chapter_type} {chapter_num}"
                    
                    pos = len('\n'.join(lines[:i]))
                    matches.append((i, pos, title))
                    processed_lines.add(i)  # Помечаем строку как обработанную
                    continue
                
                # Проверка, является ли это заголовком главы через обычные паттерны
                found_pattern = False
                for pattern in self.md_patterns:
                    match = re.match(pattern, line_stripped, re.IGNORECASE)
                    if match:
                        title = match.group(1) if match.lastindex >= 1 else header_text
                        pos = len('\n'.join(lines[:i]))
                        matches.append((i, pos, title))
                        processed_lines.add(i)  # Помечаем строку как обработанную
                        found_pattern = True
                        break
                
                if not found_pattern:
                    # Если не подошел ни один паттерн, но это заголовок с нужными словами
                    if any(keyword in header_text for keyword in ['Глава', 'Chapter', 'Часть', 'Part']):
                        pos = len('\n'.join(lines[:i]))
                        matches.append((i, pos, header_text))
                        processed_lines.add(i)  # Помечаем строку как обработанную
            
            # Проверка на заголовки с подчеркиванием (=== или ---)
            elif i > 0 and (line_stripped.startswith('===') or line_stripped.startswith('---')):
                prev_line = lines[i-1].strip()
                if prev_line:
                    for pattern in self.chapter_patterns:
                        if re.search(pattern, prev_line, re.IGNORECASE):
                            matches.append((i-1, len('\n'.join(lines[:i-1])), prev_line))
                            break
        
        if not matches:
            # Если главы не найдены, создаем одну главу из всего текста
            self.logger.warning("Главы не найдены в Markdown, создается одна глава")
            processed_content = self._process_markdown_content(content) if self.strip_markdown else content
            return [{
                'title': 'Глава 1',
                'content': processed_content.strip()
            }]
        
        # Сортировка по позиции
        matches.sort(key=lambda x: x[1])
        
        # Удаление дубликатов (если один заголовок найден несколько раз)
        # Проверяем как по позиции, так и по номеру главы
        unique_matches = []
        seen_positions = set()
        seen_chapter_numbers = {}  # Словарь: номер главы -> позиция
        
        for match in matches:
            line_num, pos, title = match
            
            # Извлекаем номер главы из заголовка для проверки дубликатов
            chapter_num_match = re.search(r'(?:Глава|Chapter|Часть|Part)\s+(\d+)', title, re.IGNORECASE)
            chapter_num = chapter_num_match.group(1) if chapter_num_match else None
            
            # Проверяем дубликаты по позиции (в пределах 50 символов - одна и та же строка)
            is_duplicate = False
            for seen_pos in seen_positions:
                if abs(pos - seen_pos) < 50:
                    is_duplicate = True
                    break
            
            # Также проверяем по номеру главы (если уже есть глава с таким номером на близкой позиции)
            if chapter_num and chapter_num in seen_chapter_numbers:
                prev_pos = seen_chapter_numbers[chapter_num]
                if abs(pos - prev_pos) < 100:  # Если главы с одинаковым номером близко - это дубликат
                    is_duplicate = True
            
            if not is_duplicate:
                unique_matches.append(match)
                seen_positions.add(pos)
                if chapter_num:
                    seen_chapter_numbers[chapter_num] = pos
        
        # Разбиение на главы
        for i, (line_num, pos, title) in enumerate(unique_matches):
            start_pos = pos
            end_pos = unique_matches[i + 1][1] if i + 1 < len(unique_matches) else len(content)
            
            chapter_content = content[start_pos:end_pos].strip()
            
            # Обработка Markdown разметки (если нужно)
            if self.strip_markdown:
                chapter_content = self._process_markdown_content(chapter_content)
            
            # Очистка заголовка от Markdown символов
            title = re.sub(r'^#+\s*', '', title).strip()
            title = title.strip('=')
            title = title.strip('-')
            title = title.strip()
            
            chapters.append({
                'title': title,
                'content': chapter_content
            })
        
        self.logger.info(f"Найдено глав в Markdown: {len(chapters)}")
        return chapters
    
    def _process_markdown_content(self, content: str) -> str:
        """
        Обработка Markdown контента (упрощенная конвертация в текст)
        
        Args:
            content: Markdown текст
        
        Returns:
            Обработанный текст
        """
        # Удаление Markdown заголовков (заменяем на обычный текст)
        content = re.sub(r'^#+\s+(.+)$', r'\1', content, flags=re.MULTILINE)
        
        # Удаление подчеркиваний заголовков (=== и ---)
        content = re.sub(r'^[=-]{3,}$', '', content, flags=re.MULTILINE)
        
        # Удаление жирного текста (**текст** -> текст)
        content = re.sub(r'\*\*(.+?)\*\*', r'\1', content)
        content = re.sub(r'__(.+?)__', r'\1', content)
        
        # Удаление курсива (*текст* -> текст)
        content = re.sub(r'(?<!\*)\*([^*]+?)\*(?!\*)', r'\1', content)
        content = re.sub(r'(?<!_)_([^_]+?)_(?!_)', r'\1', content)
        
        # Удаление ссылок [текст](url) -> текст
        content = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', content)
        
        # Удаление изображений ![alt](url) -> alt
        content = re.sub(r'!\[([^\]]*)\]\([^\)]+\)', r'\1', content)
        
        # Удаление кода `код` -> код
        content = re.sub(r'`([^`]+)`', r'\1', content)
        
        # Удаление зачеркнутого текста (~~текст~~ -> текст)
        content = re.sub(r'~~(.+?)~~', r'\1', content)
        
        return content
    
    def set_strip_markdown(self, strip: bool):
        """Установка флага удаления Markdown разметки"""
        self.strip_markdown = strip
        self.logger.info(f"Удаление Markdown разметки: {strip}")
    
    def set_custom_separator(self, separator: str):
        """Установка пользовательского разделителя глав"""
        if separator:
            self.chapter_patterns.insert(0, re.escape(separator))
            self.logger.info(f"Установлен пользовательский разделитель: {separator}")

