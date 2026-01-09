"""
Диалог настройки публикации глав
"""
import customtkinter as ctk
from tkinter import messagebox
import logging
from typing import Optional, Dict

class PublishDialog(ctk.CTkToplevel):
    """Диалог настройки параметров публикации"""
    
    def __init__(self, parent, logger: logging.Logger, chapter_count: int):
        """
        Инициализация диалога
        
        Args:
            parent: Родительское окно
            logger: Логгер
            chapter_count: Количество глав для публикации
        """
        super().__init__(parent)
        self.logger = logger
        self.result: Optional[Dict] = None
        
        self.title(f"Настройка публикации ({chapter_count} глав)")
        self.geometry("500x400")
        self.resizable(False, False)
        
        # Центрирование окна
        self.transient(parent)
        self.grab_set()
        
        self._create_ui(chapter_count)
    
    def _create_ui(self, chapter_count: int):
        """Создание интерфейса"""
        main_frame = ctk.CTkFrame(self)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Информация
        info_label = ctk.CTkLabel(
            main_frame,
            text=f"Будет опубликовано глав: {chapter_count}",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        info_label.pack(pady=(0, 20))
        
        # Уровень подписки (Tier)
        ctk.CTkLabel(main_frame, text="Уровень подписки (Tier):").pack(anchor="w", pady=(5, 0))
        self.tier_entry = ctk.CTkEntry(main_frame, placeholder_text="Оставьте пустым для публичного поста")
        self.tier_entry.pack(fill="x", pady=(5, 10))
        
        # Цена
        ctk.CTkLabel(main_frame, text="Цена отдельной покупки (руб.):").pack(anchor="w", pady=(5, 0))
        self.price_entry = ctk.CTkEntry(main_frame, placeholder_text="0 или оставьте пустым для бесплатного")
        self.price_entry.pack(fill="x", pady=(5, 10))
        
        # Теги
        ctk.CTkLabel(main_frame, text="Теги (через запятую):").pack(anchor="w", pady=(5, 0))
        self.tags_entry = ctk.CTkEntry(main_frame, placeholder_text="книга, фантастика, глава")
        self.tags_entry.pack(fill="x", pady=(5, 10))
        
        # Применить ко всем главам
        self.apply_to_all_var = ctk.BooleanVar(value=True)
        apply_checkbox = ctk.CTkCheckBox(
            main_frame,
            text="Применить эти настройки ко всем выбранным главам",
            variable=self.apply_to_all_var
        )
        apply_checkbox.pack(anchor="w", pady=10)
        
        # Кнопки
        buttons_frame = ctk.CTkFrame(main_frame)
        buttons_frame.pack(fill="x", pady=(20, 0))
        
        cancel_btn = ctk.CTkButton(
            buttons_frame,
            text="Отмена",
            command=self._cancel,
            width=150
        )
        cancel_btn.pack(side="left", padx=5)
        
        publish_btn = ctk.CTkButton(
            buttons_frame,
            text="Опубликовать",
            command=self._publish,
            width=150,
            fg_color="green",
            hover_color="darkgreen"
        )
        publish_btn.pack(side="right", padx=5)
    
    def _publish(self):
        """Подтверждение публикации"""
        try:
            # Парсинг данных
            tier = self.tier_entry.get().strip() or None
            price = None
            tags = None
            
            # Парсинг цены
            price_str = self.price_entry.get().strip()
            if price_str:
                try:
                    price = float(price_str)
                    if price < 0:
                        raise ValueError("Цена не может быть отрицательной")
                except ValueError as e:
                    messagebox.showerror("Ошибка", f"Некорректная цена: {e}")
                    return
            
            # Парсинг тегов
            tags_str = self.tags_entry.get().strip()
            if tags_str:
                tags = [tag.strip() for tag in tags_str.split(',') if tag.strip()]
            
            self.result = {
                'tier': tier,
                'price': price,
                'tags': tags,
                'apply_to_all': self.apply_to_all_var.get()
            }
            
            self.destroy()
        except Exception as e:
            self.logger.error(f"Ошибка при настройке публикации: {e}", exc_info=True)
            messagebox.showerror("Ошибка", f"Не удалось обработать настройки:\n{str(e)}")
    
    def _cancel(self):
        """Отмена публикации"""
        self.result = None
        self.destroy()

