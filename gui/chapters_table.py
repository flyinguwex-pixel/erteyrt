"""
Таблица глав с чекбоксами
"""
import customtkinter as ctk
import logging
from typing import List
from database.models import Chapter

class ChaptersTable(ctk.CTkScrollableFrame):
    """Таблица глав с возможностью выбора"""
    
    def __init__(self, parent, logger: logging.Logger):
        """
        Инициализация таблицы
        
        Args:
            parent: Родительский виджет
            logger: Логгер
        """
        super().__init__(parent, label_text="Главы книги")
        self.logger = logger
        self.chapters: List[Chapter] = []
        self.checkboxes: dict = {}  # chapter_id -> checkbox
        
        # Заголовки колонок
        self._create_headers()
    
    def _create_headers(self):
        """Создание заголовков таблицы"""
        header_frame = ctk.CTkFrame(self)
        header_frame.pack(fill="x", pady=(0, 5))
        
        # Чекбокс для выбора всех
        self.select_all_var = ctk.BooleanVar()
        select_all_cb = ctk.CTkCheckBox(
            header_frame,
            text="",
            variable=self.select_all_var,
            command=self._toggle_select_all,
            width=30
        )
        select_all_cb.pack(side="left", padx=5)
        
        # Заголовки колонок
        ctk.CTkLabel(header_frame, text="№", width=50).pack(side="left", padx=5)
        ctk.CTkLabel(header_frame, text="Название", width=300).pack(side="left", padx=5)
        ctk.CTkLabel(header_frame, text="Статус", width=120).pack(side="left", padx=5)
        ctk.CTkLabel(header_frame, text="Дата загрузки", width=150).pack(side="left", padx=5)
        ctk.CTkLabel(header_frame, text="Действия", width=100).pack(side="left", padx=5)
    
    def load_chapters(self, chapters: List[Chapter]):
        """Загрузка глав в таблицу"""
        # Очистка существующих элементов
        for widget in self.winfo_children():
            if isinstance(widget, ctk.CTkFrame):
                widget.destroy()
        
        self.chapters = chapters
        self.checkboxes.clear()
        
        # Создание строк для каждой главы
        for chapter in chapters:
            self._create_chapter_row(chapter)
    
    def _create_chapter_row(self, chapter: Chapter):
        """Создание строки для главы"""
        row_frame = ctk.CTkFrame(self)
        row_frame.pack(fill="x", pady=2)
        
        # Чекбокс выбора
        var = ctk.BooleanVar()
        checkbox = ctk.CTkCheckBox(
            row_frame,
            text="",
            variable=var,
            width=30
        )
        checkbox.pack(side="left", padx=5)
        self.checkboxes[chapter.id] = {'checkbox': checkbox, 'var': var, 'chapter': chapter}
        
        # Номер главы
        ctk.CTkLabel(row_frame, text=str(chapter.chapter_number), width=50).pack(side="left", padx=5)
        
        # Название главы
        title_label = ctk.CTkLabel(
            row_frame,
            text=chapter.title[:50] + ("..." if len(chapter.title) > 50 else ""),
            width=300,
            anchor="w"
        )
        title_label.pack(side="left", padx=5)
        
        # Статус
        status_colors = {
            'new': 'gray',
            'uploaded': 'green',
            'error': 'red'
        }
        status_text = {
            'new': 'Новая',
            'uploaded': 'Загружена',
            'error': 'Ошибка'
        }
        status_label = ctk.CTkLabel(
            row_frame,
            text=status_text.get(chapter.status, chapter.status),
            width=120,
            text_color=status_colors.get(chapter.status, 'white')
        )
        status_label.pack(side="left", padx=5)
        
        # Дата загрузки
        date_text = chapter.uploaded_at.strftime("%Y-%m-%d %H:%M") if chapter.uploaded_at else "-"
        ctk.CTkLabel(row_frame, text=date_text, width=150).pack(side="left", padx=5)
        
        # Кнопка предпросмотра
        preview_btn = ctk.CTkButton(
            row_frame,
            text="👁",
            width=40,
            height=25,
            command=lambda c=chapter: self._preview_chapter(c)
        )
        preview_btn.pack(side="left", padx=5)
    
    def _preview_chapter(self, chapter: Chapter):
        """Предпросмотр главы"""
        from gui.chapter_preview_window import ChapterPreviewWindow
        preview_window = ChapterPreviewWindow(self.master, chapter, self.logger)
    
    def get_selected_chapters(self) -> List[Chapter]:
        """Получение списка выбранных глав"""
        selected = []
        for chapter_id, data in self.checkboxes.items():
            if data['var'].get():
                selected.append(data['chapter'])
        return selected
    
    def select_all_unuploaded(self):
        """Выбрать все незагруженные главы"""
        for chapter_id, data in self.checkboxes.items():
            if data['chapter'].status == 'new':
                data['var'].set(True)
    
    def deselect_all(self):
        """Снять выделение со всех глав"""
        for data in self.checkboxes.values():
            data['var'].set(False)
        self.select_all_var.set(False)
    
    def _toggle_select_all(self):
        """Переключение выбора всех глав"""
        state = self.select_all_var.get()
        for data in self.checkboxes.values():
            data['var'].set(state)

