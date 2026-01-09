"""
Окно предпросмотра главы
"""
import customtkinter as ctk
import logging
from database.models import Chapter

class ChapterPreviewWindow(ctk.CTkToplevel):
    """Окно предпросмотра главы"""
    
    def __init__(self, parent, chapter: Chapter, logger: logging.Logger):
        """
        Инициализация окна предпросмотра
        
        Args:
            parent: Родительское окно
            chapter: Объект главы
            logger: Логгер
        """
        super().__init__(parent)
        self.logger = logger
        self.chapter = chapter
        
        self.title(f"Предпросмотр: {chapter.title}")
        self.geometry("800x600")
        
        self._create_ui()
    
    def _create_ui(self):
        """Создание интерфейса"""
        # Заголовок
        header_frame = ctk.CTkFrame(self)
        header_frame.pack(fill="x", padx=10, pady=10)
        
        title_label = ctk.CTkLabel(
            header_frame,
            text=self.chapter.title,
            font=ctk.CTkFont(size=18, weight="bold"),
            wraplength=700
        )
        title_label.pack(pady=10)
        
        # Информация о главе
        info_frame = ctk.CTkFrame(header_frame)
        info_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        ctk.CTkLabel(info_frame, text=f"Номер главы: {self.chapter.chapter_number}").pack(side="left", padx=10)
        ctk.CTkLabel(info_frame, text=f"Статус: {self.chapter.status}").pack(side="left", padx=10)
        
        if self.chapter.uploaded_at:
            ctk.CTkLabel(
                info_frame,
                text=f"Загружена: {self.chapter.uploaded_at.strftime('%Y-%m-%d %H:%M')}"
            ).pack(side="left", padx=10)
        
        # Текст главы с прокруткой
        text_frame = ctk.CTkFrame(self)
        text_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # Текстовое поле с прокруткой
        self.text_widget = ctk.CTkTextbox(
            text_frame,
            wrap="word",
            font=ctk.CTkFont(size=12),
            width=780,
            height=400
        )
        self.text_widget.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Вставка текста
        content = self.chapter.content
        # Ограничение длины для производительности (первые 50000 символов)
        if len(content) > 50000:
            content = content[:50000] + "\n\n... (текст обрезан, полная версия в базе данных)"
        
        self.text_widget.insert("1.0", content)
        self.text_widget.configure(state="disabled")  # Только для чтения
        
        # Статистика
        stats_frame = ctk.CTkFrame(self)
        stats_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        char_count = len(self.chapter.content)
        word_count = len(self.chapter.content.split())
        
        ctk.CTkLabel(
            stats_frame,
            text=f"Символов: {char_count:,} | Слов: {word_count:,}"
        ).pack(side="left", padx=10)
        
        # Кнопка закрытия
        close_btn = ctk.CTkButton(
            self,
            text="Закрыть",
            command=self.destroy,
            width=150
        )
        close_btn.pack(pady=10)

