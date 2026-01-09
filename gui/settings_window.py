"""
Окно настроек приложения
"""
import customtkinter as ctk
from tkinter import filedialog, messagebox
import logging
from pathlib import Path
from utils.config import Config

class SettingsWindow(ctk.CTkToplevel):
    """Окно настроек"""
    
    def __init__(self, parent, logger: logging.Logger, config: Config):
        """
        Инициализация окна настроек
        
        Args:
            parent: Родительское окно
            logger: Логгер
            config: Объект конфигурации
        """
        super().__init__(parent)
        self.logger = logger
        self.config = config
        
        self.title("Настройки")
        self.geometry("600x500")
        self.resizable(False, False)
        
        # Перехват закрытия окна
        self.protocol("WM_DELETE_WINDOW", self._on_closing)
        
        self._create_ui()
        self._load_settings()
    
    def _create_ui(self):
        """Создание интерфейса"""
        # Основной контейнер с прокруткой
        main_frame = ctk.CTkScrollableFrame(self)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Секция Boosty
        boosty_label = ctk.CTkLabel(main_frame, text="Настройки Boosty", font=ctk.CTkFont(size=16, weight="bold"))
        boosty_label.pack(anchor="w", pady=(0, 10))
        
        # Информация об авторизации
        auth_info_frame = ctk.CTkFrame(main_frame)
        auth_info_frame.pack(fill="x", pady=5)
        
        ctk.CTkLabel(
            auth_info_frame,
            text="💡 Совет: Используйте кнопку 'Открыть браузер' в главном окне для авторизации",
            font=ctk.CTkFont(size=11),
            text_color="gray",
            wraplength=500
        ).pack(anchor="w", padx=10, pady=10)
        
        # Имя пользователя Boosty (только для просмотра, определяется автоматически)
        ctk.CTkLabel(main_frame, text="Имя пользователя Boosty (определяется автоматически):").pack(anchor="w", pady=(5, 0))
        self.username_entry = ctk.CTkEntry(main_frame, width=400, state="readonly")
        self.username_entry.pack(fill="x", pady=(5, 10))
        
        # Сохранение логина и пароля для автоматического входа
        save_creds_frame = ctk.CTkFrame(main_frame)
        save_creds_frame.pack(fill="x", pady=5)
        
        ctk.CTkLabel(
            save_creds_frame,
            text="💡 Сохранение учетных данных для автоматического входа:",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="gray"
        ).pack(anchor="w", padx=10, pady=(10, 5))
        
        # Email/Логин
        ctk.CTkLabel(save_creds_frame, text="Email/Логин Boosty:").pack(anchor="w", padx=10, pady=(5, 0))
        self.email_entry = ctk.CTkEntry(save_creds_frame, width=400, placeholder_text="Введите email или логин")
        self.email_entry.pack(fill="x", padx=10, pady=(5, 5))
        
        # Пароль
        ctk.CTkLabel(save_creds_frame, text="Пароль:").pack(anchor="w", padx=10, pady=(5, 0))
        self.password_entry = ctk.CTkEntry(save_creds_frame, width=400, placeholder_text="Введите пароль", show="*")
        self.password_entry.pack(fill="x", padx=10, pady=(5, 10))
        
        # Чекбокс для сохранения
        self.save_credentials_var = ctk.BooleanVar(value=False)
        save_creds_checkbox = ctk.CTkCheckBox(
            save_creds_frame,
            text="Сохранить учетные данные для автоматического входа",
            variable=self.save_credentials_var
        )
        save_creds_checkbox.pack(anchor="w", padx=10, pady=(0, 10))
        
        ctk.CTkLabel(
            save_creds_frame,
            text="⚠️ Пароль сохраняется в зашифрованном виде. Используйте только на доверенном компьютере.",
            font=ctk.CTkFont(size=10),
            text_color="orange",
            wraplength=500
        ).pack(anchor="w", padx=10, pady=(0, 10))
        
        # Путь к cookies
        cookies_frame = ctk.CTkFrame(main_frame)
        cookies_frame.pack(fill="x", pady=5)
        
        ctk.CTkLabel(cookies_frame, text="Путь к файлу cookies:").pack(anchor="w", padx=10, pady=(10, 5))
        
        cookies_path_frame = ctk.CTkFrame(cookies_frame)
        cookies_path_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        self.cookies_path_entry = ctk.CTkEntry(cookies_path_frame, width=300)
        self.cookies_path_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        browse_cookies_btn = ctk.CTkButton(
            cookies_path_frame,
            text="Обзор",
            width=100,
            command=self._browse_cookies_file
        )
        browse_cookies_btn.pack(side="right")
        
        # Информация о cookies
        ctk.CTkLabel(
            cookies_frame,
            text="💡 Cookies сохраняются автоматически при авторизации через 'Открыть браузер'",
            font=ctk.CTkFont(size=10),
            text_color="gray",
            wraplength=500
        ).pack(anchor="w", padx=10, pady=(0, 10))
        
        # Задержки между публикациями
        ctk.CTkLabel(main_frame, text="Задержки между публикациями (секунды):").pack(anchor="w", pady=(10, 5))
        
        delay_frame = ctk.CTkFrame(main_frame)
        delay_frame.pack(fill="x", pady=5)
        
        ctk.CTkLabel(delay_frame, text="Мин:").pack(side="left", padx=10)
        self.delay_min_entry = ctk.CTkEntry(delay_frame, width=100)
        self.delay_min_entry.pack(side="left", padx=5)
        
        ctk.CTkLabel(delay_frame, text="Макс:").pack(side="left", padx=10)
        self.delay_max_entry = ctk.CTkEntry(delay_frame, width=100)
        self.delay_max_entry.pack(side="left", padx=5)
        
        # Секция книги
        book_label = ctk.CTkLabel(main_frame, text="Настройки парсинга книги", font=ctk.CTkFont(size=16, weight="bold"))
        book_label.pack(anchor="w", pady=(20, 10))
        
        # Пользовательский разделитель глав
        ctk.CTkLabel(main_frame, text="Пользовательский разделитель глав:").pack(anchor="w", pady=(5, 0))
        self.separator_entry = ctk.CTkEntry(main_frame, width=400, placeholder_text="Например: === Глава ===")
        self.separator_entry.pack(fill="x", pady=(5, 10))
        
        # Настройка Markdown
        md_frame = ctk.CTkFrame(main_frame)
        md_frame.pack(fill="x", pady=5)
        
        self.strip_md_var = ctk.BooleanVar(value=False)
        strip_md_checkbox = ctk.CTkCheckBox(
            md_frame,
            text="Удалять Markdown разметку при парсинге (.md файлов)",
            variable=self.strip_md_var
        )
        strip_md_checkbox.pack(anchor="w", padx=10, pady=10)
        
        # Кнопки
        buttons_frame = ctk.CTkFrame(self)
        buttons_frame.pack(fill="x", padx=20, pady=10)
        
        save_btn = ctk.CTkButton(
            buttons_frame,
            text="Сохранить",
            command=self._save_settings,
            width=150,
            fg_color="green",
            hover_color="darkgreen"
        )
        save_btn.pack(side="right", padx=5)
        
        cancel_btn = ctk.CTkButton(
            buttons_frame,
            text="Отмена",
            command=self._on_closing,
            width=150
        )
        cancel_btn.pack(side="right", padx=5)
    
    def _load_settings(self):
        """Загрузка текущих настроек"""
        try:
            # Boosty настройки
            username = self.config.get("boosty.username", "")
            self.username_entry.insert(0, username)
            
            cookies_path = self.config.get("boosty.cookies_path", "")
            self.cookies_path_entry.insert(0, cookies_path)
            
            delay_min = self.config.get("boosty.delay_min", 3)
            delay_max = self.config.get("boosty.delay_max", 8)
            self.delay_min_entry.insert(0, str(delay_min))
            self.delay_max_entry.insert(0, str(delay_max))
            
            # Загрузка сохраненных учетных данных
            try:
                from utils.credentials import CredentialsManager
                creds_manager = CredentialsManager(self.logger)
                saved_email = creds_manager.get_email()
                has_password = creds_manager.has_password()
                
                if saved_email:
                    self.email_entry.insert(0, saved_email)
                    self.save_credentials_var.set(True)
                
                if has_password:
                    # Пароль не показываем для безопасности
                    # Пользователь может оставить поле пустым, чтобы сохранить старый пароль
                    # или ввести новый, чтобы обновить его
                    pass
            except Exception as e:
                self.logger.error(f"Ошибка загрузки учетных данных: {e}", exc_info=True)
            
            # Настройки книги
            separator = self.config.get("book.custom_separator", "")
            self.separator_entry.insert(0, separator)
            
            strip_md = self.config.get("book.strip_markdown", False)
            self.strip_md_var.set(strip_md)
        except Exception as e:
            self.logger.error(f"Ошибка загрузки настроек: {e}", exc_info=True)
    
    def _save_settings(self):
        """Сохранение настроек"""
        try:
            # Сохранение настроек Boosty (username только если введен вручную)
            username = self.username_entry.get()
            if username:
                self.config.set("boosty.username", username)
            self.config.set("boosty.cookies_path", self.cookies_path_entry.get())
            
            try:
                delay_min = int(self.delay_min_entry.get())
                delay_max = int(self.delay_max_entry.get())
                if delay_min < 0 or delay_max < delay_min:
                    raise ValueError("Некорректные значения задержек")
                self.config.set("boosty.delay_min", delay_min)
                self.config.set("boosty.delay_max", delay_max)
            except ValueError as e:
                messagebox.showerror("Ошибка", f"Некорректные значения задержек: {e}")
                return
            
            # Сохранение учетных данных (если включено)
            if self.save_credentials_var.get():
                email = self.email_entry.get().strip()
                password = self.password_entry.get().strip()
                
                if email:
                    from utils.credentials import CredentialsManager
                    creds_manager = CredentialsManager(self.logger)
                    
                    if password:
                        # Сохраняем email и пароль
                        creds_manager.save_credentials(email, password)
                        self.logger.info("Учетные данные сохранены")
                    else:
                        # Если пароль не введен, сохраняем только email (пароль остается старым)
                        saved_password = creds_manager.get_password()
                        if saved_password:
                            # Сохраняем email и старый пароль
                            creds_manager.save_credentials(email, saved_password)
                            self.logger.info("Email обновлен, пароль сохранен")
                        else:
                            # Если пароля нет, сохраняем только email
                            creds_manager.save_email(email)
                            self.logger.info("Email сохранен (пароль не указан)")
                else:
                    messagebox.showwarning("Предупреждение", "Введите email для сохранения учетных данных")
            else:
                # Удаление сохраненных учетных данных
                from utils.credentials import CredentialsManager
                creds_manager = CredentialsManager(self.logger)
                creds_manager.clear_credentials()
                self.logger.info("Учетные данные удалены")
            
            # Сохранение настроек книги
            self.config.set("book.custom_separator", self.separator_entry.get())
            self.config.set("book.strip_markdown", self.strip_md_var.get())
            
            messagebox.showinfo("Успех", "Настройки сохранены")
            self.logger.info("Настройки сохранены")
            self._on_closing()
        except Exception as e:
            self.logger.error(f"Ошибка сохранения настроек: {e}", exc_info=True)
            messagebox.showerror("Ошибка", f"Не удалось сохранить настройки:\n{str(e)}")
    
    def _browse_cookies_file(self):
        """Выбор файла cookies"""
        file_path = filedialog.askopenfilename(
            title="Выберите файл cookies",
            filetypes=[("JSON файлы", "*.json"), ("Все файлы", "*.*")]
        )
        if file_path:
            self.cookies_path_entry.delete(0, "end")
            self.cookies_path_entry.insert(0, file_path)
    
    def _save_cookies_from_browser(self):
        """Сохранение cookies из браузера (требует запущенного браузера)"""
        messagebox.showinfo(
            "Информация",
            "Для сохранения cookies:\n"
            "1. Откройте браузер и войдите на boosty.to\n"
            "2. Используйте расширение браузера для экспорта cookies\n"
            "3. Сохраните cookies в JSON формате\n"
            "4. Укажите путь к файлу выше"
        )
    
    def _on_closing(self):
        """Обработка закрытия окна"""
        self.destroy()

