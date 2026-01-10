"""
Окно планировщика публикаций глав
"""
import customtkinter as ctk
from tkinter import filedialog, messagebox
import logging
from pathlib import Path
from typing import Optional, Callable
from datetime import datetime, timedelta
import threading


class SchedulerWindow(ctk.CTkToplevel):
    """Окно планировщика публикаций"""
    
    def __init__(self, parent, logger: logging.Logger, on_schedule: Callable):
        """
        Инициализация окна планировщика
        
        Args:
            parent: Родительское окно
            logger: Логгер
            on_schedule: Callback функция для запуска планирования
                Принимает: folder_path, start_date, interval_hours, tier, price, tags
        """
        super().__init__(parent)
        
        self.logger = logger
        self.on_schedule = on_schedule
        
        self.title("Планировщик публикаций")
        self.geometry("600x700")
        
        # Переменные
        self.folder_path = ctk.StringVar()
        self.start_date_str = ctk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        self.start_time_str = ctk.StringVar(value=datetime.now().strftime("%H:%M"))
        self.interval_hours = ctk.IntVar(value=24)
        self.interval_days = ctk.IntVar(value=0)
        self.tier_id = ctk.StringVar()
        self.price = ctk.DoubleVar(value=0.0)
        self.tags_str = ctk.StringVar()
        self.preserve_formatting = ctk.BooleanVar(value=True)
        
        # Список уровней подписки
        self.subscription_tiers = []
        
        self._create_ui()
    
    def _create_ui(self):
        """Создание интерфейса"""
        # Главный контейнер с прокруткой
        main_frame = ctk.CTkScrollableFrame(self)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Заголовок
        title_label = ctk.CTkLabel(
            main_frame,
            text="Планировщик публикаций глав",
            font=ctk.CTkFont(size=20, weight="bold")
        )
        title_label.pack(pady=(0, 20))
        
        # Выбор папки с главами
        folder_frame = ctk.CTkFrame(main_frame)
        folder_frame.pack(fill="x", pady=10)
        
        ctk.CTkLabel(folder_frame, text="Папка с главами:", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=10, pady=(10, 5))
        
        folder_path_frame = ctk.CTkFrame(folder_frame)
        folder_path_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        folder_entry = ctk.CTkEntry(folder_path_frame, textvariable=self.folder_path, width=400)
        folder_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        browse_btn = ctk.CTkButton(
            folder_path_frame,
            text="Обзор...",
            width=100,
            command=self._browse_folder
        )
        browse_btn.pack(side="right")
        
        # Стартовая дата и время
        datetime_frame = ctk.CTkFrame(main_frame)
        datetime_frame.pack(fill="x", pady=10)
        
        ctk.CTkLabel(datetime_frame, text="Стартовая дата и время:", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=10, pady=(10, 5))
        
        datetime_input_frame = ctk.CTkFrame(datetime_frame)
        datetime_input_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        ctk.CTkLabel(datetime_input_frame, text="Дата:").pack(side="left", padx=5)
        date_entry = ctk.CTkEntry(datetime_input_frame, textvariable=self.start_date_str, width=120)
        date_entry.pack(side="left", padx=5)
        ctk.CTkLabel(datetime_input_frame, text="(YYYY-MM-DD)").pack(side="left", padx=5)
        
        ctk.CTkLabel(datetime_input_frame, text="Время:").pack(side="left", padx=5)
        time_entry = ctk.CTkEntry(datetime_input_frame, textvariable=self.start_time_str, width=100)
        time_entry.pack(side="left", padx=5)
        ctk.CTkLabel(datetime_input_frame, text="(HH:MM)").pack(side="left", padx=5)
        
        # Интервал публикации
        interval_frame = ctk.CTkFrame(main_frame)
        interval_frame.pack(fill="x", pady=10)
        
        ctk.CTkLabel(interval_frame, text="Интервал между публикациями:", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=10, pady=(10, 5))
        
        interval_input_frame = ctk.CTkFrame(interval_frame)
        interval_input_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        ctk.CTkLabel(interval_input_frame, text="Дней:").pack(side="left", padx=5)
        days_spinbox = ctk.CTkEntry(interval_input_frame, textvariable=self.interval_days, width=80)
        days_spinbox.pack(side="left", padx=5)
        
        ctk.CTkLabel(interval_input_frame, text="Часов:").pack(side="left", padx=5)
        hours_spinbox = ctk.CTkEntry(interval_input_frame, textvariable=self.interval_hours, width=80)
        hours_spinbox.pack(side="left", padx=5)
        
        ctk.CTkLabel(interval_input_frame, text="(общий интервал = дни × 24 + часы)").pack(side="left", padx=10)
        
        # Уровень подписки
        tier_frame = ctk.CTkFrame(main_frame)
        tier_frame.pack(fill="x", pady=10)
        
        ctk.CTkLabel(tier_frame, text="Уровень подписки для платного контента:", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=10, pady=(10, 5))
        
        tier_input_frame = ctk.CTkFrame(tier_frame)
        tier_input_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        self.tier_combo = ctk.CTkComboBox(
            tier_input_frame,
            values=["Не указан (будет запрошен при запуске)"],
            variable=self.tier_id,
            width=300
        )
        self.tier_combo.pack(side="left", padx=5)
        
        refresh_tiers_btn = ctk.CTkButton(
            tier_input_frame,
            text="Обновить",
            width=100,
            command=self._refresh_tiers
        )
        refresh_tiers_btn.pack(side="left", padx=5)
        
        ctk.CTkLabel(tier_input_frame, text="(ID уровня)").pack(side="left", padx=5)
        
        # Цена
        price_frame = ctk.CTkFrame(main_frame)
        price_frame.pack(fill="x", pady=10)
        
        ctk.CTkLabel(price_frame, text="Цена отдельной покупки (опционально):", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=10, pady=(10, 5))
        
        price_input_frame = ctk.CTkFrame(price_frame)
        price_input_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        price_entry = ctk.CTkEntry(price_input_frame, textvariable=self.price, width=150)
        price_entry.pack(side="left", padx=5)
        ctk.CTkLabel(price_input_frame, text="руб.").pack(side="left", padx=5)
        
        # Теги
        tags_frame = ctk.CTkFrame(main_frame)
        tags_frame.pack(fill="x", pady=10)
        
        ctk.CTkLabel(tags_frame, text="Теги (через запятую):", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=10, pady=(10, 5))
        
        tags_entry = ctk.CTkEntry(tags_frame, textvariable=self.tags_str, width=400)
        tags_entry.pack(fill="x", padx=10, pady=(0, 10))
        
        # Опции
        options_frame = ctk.CTkFrame(main_frame)
        options_frame.pack(fill="x", pady=10)
        
        ctk.CTkCheckbox(
            options_frame,
            text="Сохранять форматирование текста",
            variable=self.preserve_formatting
        ).pack(anchor="w", padx=10, pady=10)
        
        # Информация
        info_frame = ctk.CTkFrame(main_frame)
        info_frame.pack(fill="x", pady=10)
        
        info_text = ctk.CTkTextbox(info_frame, height=100)
        info_text.pack(fill="both", expand=True, padx=10, pady=10)
        info_text.insert("1.0", """Формат файлов: 1.txt, 2.txt, ... или 1.md, 2.md, ...

Разделитель бесплатной/платной части: /// CUT ///

Текст до разделителя - бесплатная часть (открытое описание)
Текст после разделителя - платная часть (только для подписчиков)

Главы будут публиковаться последовательно с указанным интервалом.""")
        info_text.configure(state="disabled")
        
        # Кнопки
        buttons_frame = ctk.CTkFrame(self)
        buttons_frame.pack(fill="x", padx=20, pady=10)
        
        cancel_btn = ctk.CTkButton(
            buttons_frame,
            text="Отмена",
            command=self.destroy,
            width=150
        )
        cancel_btn.pack(side="right", padx=5)
        
        schedule_btn = ctk.CTkButton(
            buttons_frame,
            text="Запустить планирование",
            command=self._start_scheduling,
            width=200,
            fg_color="green"
        )
        schedule_btn.pack(side="right", padx=5)
    
    def _browse_folder(self):
        """Выбор папки с главами"""
        folder = filedialog.askdirectory(title="Выберите папку с главами")
        if folder:
            self.folder_path.set(folder)
    
    def _refresh_tiers(self):
        """Обновление списка уровней подписки"""
        # Это должно вызывать метод получения уровней из контроллера
        # Пока заглушка
        messagebox.showinfo("Информация", "Подключите аккаунт Boosty для получения уровней подписки")
    
    def set_subscription_tiers(self, tiers: list):
        """Установка списка уровней подписки"""
        self.subscription_tiers = tiers
        if tiers:
            values = [f"{t['name']} (ID: {t['id']})" for t in tiers]
            values.insert(0, "Не указан")
            self.tier_combo.configure(values=values)
        else:
            self.tier_combo.configure(values=["Не указан (заполните вручную)"])
    
    def _validate_inputs(self) -> bool:
        """Валидация ввода"""
        if not self.folder_path.get():
            messagebox.showerror("Ошибка", "Укажите папку с главами")
            return False
        
        folder = Path(self.folder_path.get())
        if not folder.exists():
            messagebox.showerror("Ошибка", "Указанная папка не существует")
            return False
        
        # Проверка формата даты
        try:
            datetime.strptime(self.start_date_str.get(), "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Ошибка", "Неверный формат даты. Используйте YYYY-MM-DD")
            return False
        
        # Проверка формата времени
        try:
            datetime.strptime(self.start_time_str.get(), "%H:%M")
        except ValueError:
            messagebox.showerror("Ошибка", "Неверный формат времени. Используйте HH:MM")
            return False
        
        # Проверка интервала
        total_hours = self.interval_days.get() * 24 + self.interval_hours.get()
        if total_hours <= 0:
            messagebox.showerror("Ошибка", "Интервал должен быть больше 0 часов")
            return False
        
        return True
    
    def _start_scheduling(self):
        """Запуск планирования"""
        if not self._validate_inputs():
            return
        
        # Парсинг данных
        folder = Path(self.folder_path.get())
        
        # Формирование стартовой даты
        date_part = datetime.strptime(self.start_date_str.get(), "%Y-%m-%d").date()
        time_part = datetime.strptime(self.start_time_str.get(), "%H:%M").time()
        start_date = datetime.combine(date_part, time_part)
        
        # Расчет интервала в часах
        interval_hours = self.interval_days.get() * 24 + self.interval_hours.get()
        
        # Парсинг tier ID
        tier = None
        if self.tier_id.get() and self.tier_id.get() != "Не указан":
            # Извлекаем ID из строки "Название (ID: 123)"
            import re
            match = re.search(r'ID:\s*(\w+)', self.tier_id.get())
            if match:
                tier = match.group(1)
            else:
                # Если не найден в строке, берем как есть (пользователь ввел напрямую)
                tier = self.tier_id.get()
        
        price = self.price.get() if self.price.get() > 0 else None
        
        # Парсинг тегов
        tags = None
        if self.tags_str.get():
            tags = [tag.strip() for tag in self.tags_str.get().split(",") if tag.strip()]
        
        # Закрываем окно
        self.destroy()
        
        # Вызываем callback в отдельном потоке
        threading.Thread(
            target=self.on_schedule,
            args=(folder, start_date, interval_hours, tier, price, tags, self.preserve_formatting.get()),
            daemon=True
        ).start()
