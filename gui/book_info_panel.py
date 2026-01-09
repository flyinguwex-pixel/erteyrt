"""
Панель информации о книге
"""
import customtkinter as ctk
import logging
from database.models import Book, Chapter

class BookInfoPanel(ctk.CTkFrame):
    """Панель с информацией о текущей книге"""
    
    def __init__(self, parent, logger: logging.Logger):
        """
        Инициализация панели
        
        Args:
            parent: Родительский виджет
            logger: Логгер
        """
        super().__init__(parent)
        self.logger = logger
        self.current_book: Book = None
        
        self._create_ui()
    
    def _create_ui(self):
        """Создание интерфейса панели"""
        # Заголовок
        title_label = ctk.CTkLabel(
            self,
            text="Информация о книге",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        title_label.pack(pady=10)
        
        # Информация о книге
        self.book_name_label = ctk.CTkLabel(
            self,
            text="Книга не загружена",
            font=ctk.CTkFont(size=14),
            wraplength=250
        )
        self.book_name_label.pack(pady=5)
        
        self.file_path_label = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(size=10),
            text_color="gray",
            wraplength=250
        )
        self.file_path_label.pack(pady=5)
        
        # Статистика
        stats_frame = ctk.CTkFrame(self)
        stats_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(
            stats_frame,
            text="Статистика:",
            font=ctk.CTkFont(size=12, weight="bold")
        ).pack(anchor="w", padx=5, pady=5)
        
        self.total_chapters_label = ctk.CTkLabel(
            stats_frame,
            text="Всего глав: 0",
            anchor="w"
        )
        self.total_chapters_label.pack(fill="x", padx=5, pady=2)
        
        self.uploaded_chapters_label = ctk.CTkLabel(
            stats_frame,
            text="Загружено: 0",
            anchor="w"
        )
        self.uploaded_chapters_label.pack(fill="x", padx=5, pady=2)
        
        self.new_chapters_label = ctk.CTkLabel(
            stats_frame,
            text="Новых: 0",
            anchor="w"
        )
        self.new_chapters_label.pack(fill="x", padx=5, pady=2)
    
    def set_book(self, book: Book):
        """Установка текущей книги"""
        self.current_book = book
        
        # Обновление информации
        self.book_name_label.configure(text=book.name)
        self.file_path_label.configure(text=f"Файл: {book.file_path}")
        
        # Обновление статистики
        self._update_statistics()
    
    def _update_statistics(self):
        """Обновление статистики по главам"""
        if not self.current_book:
            return
        
        chapters = list(Chapter.select().where(Chapter.book == self.current_book))
        total = len(chapters)
        uploaded = len([c for c in chapters if c.status == 'uploaded'])
        new = len([c for c in chapters if c.status == 'new'])
        
        self.total_chapters_label.configure(text=f"Всего глав: {total}")
        self.uploaded_chapters_label.configure(text=f"Загружено: {uploaded}")
        self.new_chapters_label.configure(text=f"Новых: {new}")

