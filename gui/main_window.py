"""
Главное окно приложения
"""
import customtkinter as ctk
from tkinter import filedialog, messagebox
import logging
from pathlib import Path
from typing import Optional, List
import webbrowser
import json
import sys

from database.models import init_database, Book, Chapter, Profile
from core.book_parser import BookParser
from core.boosty_client import BoostyClient, BrowserNotInstalledError
from core.bot_controller import BotController
from gui.chapters_table import ChaptersTable
from gui.book_info_panel import BookInfoPanel
from gui.settings_window import SettingsWindow
from gui.publish_dialog import PublishDialog
from gui.scheduler_window import SchedulerWindow
from utils.config import Config
from utils.playwright_installer import install_playwright_browsers, check_playwright_browsers
from datetime import datetime
import threading
import time

class MainWindow:
    """Главное окно приложения"""
    
    def __init__(self, root: ctk.CTk, logger: logging.Logger, force_login: bool = False):
        # Флаг для отслеживания показа диалога установки браузеров
        self._browser_install_dialog_shown = False
        """
        Инициализация главного окна
        
        Args:
            root: Корневое окно CustomTkinter
            logger: Логгер
            force_login: Принудительный вход в Boosty при запуске
        """
        self.root = root
        self.logger = logger
        self.current_book: Optional[Book] = None
        self.current_profile: Optional[Profile] = None
        self.books: List[Book] = []
        self.book_parser = BookParser(logger)
        self.boosty_client: Optional[BoostyClient] = None
        self.bot_controller: Optional[BotController] = None  # Новый контроллер
        self.config = Config()
        self.force_login = force_login  # Сохраняем флаг для использования
        
        # Инициализация базы данных
        init_database()
        
        # Создание интерфейса
        self._create_ui()
        
        # Проверка браузеров при запуске (в отдельном потоке, чтобы не блокировать UI)
        def check_browsers_on_startup():
            try:
                browsers_installed = check_playwright_browsers()
                self.logger.info(f"Проверка браузеров при запуске: {browsers_installed}")
                if browsers_installed:
                    self.logger.info("✅ Браузеры Playwright найдены при запуске")
                    self.root.after(0, lambda: self._update_status("Готов к работе"))
                else:
                    self.logger.warning("⚠️ Браузеры Playwright не найдены при запуске")
                    self.root.after(0, lambda: self._update_status("Браузеры Playwright не установлены"))
            except Exception as e:
                self.logger.error(f"Ошибка проверки браузеров при запуске: {e}", exc_info=True)
        
        threading.Thread(target=check_browsers_on_startup, daemon=True).start()
        
        # Загрузка списка книг после создания UI
        self._load_books_list()
        
        # Если указан force_login - запускаем авторизацию
        if self.force_login:
            self.root.after(1000, self._force_login_on_startup)
        
        self.logger.info("Главное окно инициализировано")
    
    def _create_ui(self):
        """Создание пользовательского интерфейса"""
        # Главный контейнер
        self.main_container = ctk.CTkFrame(self.root)
        self.main_container.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Верхняя панель с кнопками
        self._create_top_panel()
        
        # Левая панель с информацией о книге
        self._create_left_panel()
        
        # Правая панель с таблицей глав
        self._create_right_panel()
        
        # Нижняя панель со статусом
        self._create_bottom_panel()
    
    def _create_top_panel(self):
        """Создание верхней панели с кнопками"""
        top_frame = ctk.CTkFrame(self.main_container)
        top_frame.pack(fill="x", pady=(0, 10))
        
        # Выбор книги/профиля
        self.book_label = ctk.CTkLabel(top_frame, text="Книга:")
        self.book_label.pack(side="left", padx=5)
        
        self.book_selector = ctk.CTkComboBox(
            top_frame,
            values=["Новая книга..."],
            command=self._on_book_selected,
            width=200,
            height=40
        )
        self.book_selector.pack(side="left", padx=5)
        
        # Кнопка открытия файла
        self.open_file_btn = ctk.CTkButton(
            top_frame,
            text="📖 Открыть файл книги",
            command=self._open_book_file,
            width=200,
            height=40
        )
        self.open_file_btn.pack(side="left", padx=5)
        
        # Кнопка загрузки обложки
        self.cover_btn = ctk.CTkButton(
            top_frame,
            text="🖼️ Обложка",
            command=self._select_cover_image,
            width=120,
            height=40,
            state="disabled"
        )
        self.cover_btn.pack(side="left", padx=5)
        
        # Кнопка открытия браузера для авторизации
        self.open_browser_btn = ctk.CTkButton(
            top_frame,
            text="🌐 Открыть браузер",
            command=self._open_playwright_for_cookies,
            width=180,
            height=40,
            fg_color="blue",
            hover_color="darkblue"
        )
        self.open_browser_btn.pack(side="left", padx=5)
        
        # Кнопка синхронизации
        self.sync_btn = ctk.CTkButton(
            top_frame,
            text="🔄 Синхронизировать с Boosty",
            command=self._sync_with_boosty,
            width=200,
            height=40,
            state="disabled"
        )
        self.sync_btn.pack(side="left", padx=5)
        
        # Кнопка публикации
        self.publish_btn = ctk.CTkButton(
            top_frame,
            text="📤 Опубликовать выбранное",
            command=self._publish_selected,
            width=200,
            height=40,
            state="disabled",
            fg_color="green",
            hover_color="darkgreen"
        )
        self.publish_btn.pack(side="left", padx=5)
        
        # Кнопка планировщика (НОВАЯ)
        self.scheduler_btn = ctk.CTkButton(
            top_frame,
            text="📅 Планировщик публикаций",
            command=self._open_scheduler,
            width=220,
            height=40,
            fg_color="purple",
            hover_color="darkmagenta"
        )
        self.scheduler_btn.pack(side="left", padx=5)
        
        # Кнопка настроек
        self.settings_btn = ctk.CTkButton(
            top_frame,
            text="⚙️ Настройки",
            command=self._open_settings,
            width=150,
            height=40
        )
        self.settings_btn.pack(side="right", padx=5)
    
    def _create_left_panel(self):
        """Создание левой панели с информацией о книге"""
        left_frame = ctk.CTkFrame(self.main_container, width=300)
        left_frame.pack(side="left", fill="y", padx=(0, 10))
        left_frame.pack_propagate(False)
        
        # Панель информации о книге
        self.book_info_panel = BookInfoPanel(left_frame, self.logger)
        self.book_info_panel.pack(fill="both", expand=True, padx=10, pady=10)
    
    def _create_right_panel(self):
        """Создание правой панели с таблицей глав"""
        right_frame = ctk.CTkFrame(self.main_container)
        right_frame.pack(side="right", fill="both", expand=True)
        
        # Панель управления выбором
        selection_frame = ctk.CTkFrame(right_frame)
        selection_frame.pack(fill="x", padx=10, pady=(10, 5))
        
        self.select_all_btn = ctk.CTkButton(
            selection_frame,
            text="Выбрать все незагруженные",
            command=self._select_all_unuploaded,
            width=200,
            height=30
        )
        self.select_all_btn.pack(side="left", padx=5)
        
        self.deselect_all_btn = ctk.CTkButton(
            selection_frame,
            text="Снять выделение",
            command=self._deselect_all,
            width=150,
            height=30
        )
        self.deselect_all_btn.pack(side="left", padx=5)
        
        # Таблица глав
        self.chapters_table = ChaptersTable(right_frame, self.logger)
        self.chapters_table.pack(fill="both", expand=True, padx=10, pady=5)
    
    def _create_bottom_panel(self):
        """Создание нижней панели со статусом"""
        bottom_frame = ctk.CTkFrame(self.main_container)
        bottom_frame.pack(fill="x", pady=(10, 0))
        
        self.status_label = ctk.CTkLabel(
            bottom_frame,
            text="Готов к работе",
            anchor="w"
        )
        self.status_label.pack(side="left", padx=10, pady=5)
        
        self.progress_bar = ctk.CTkProgressBar(bottom_frame, width=300)
        self.progress_bar.pack(side="right", padx=10, pady=5)
        self.progress_bar.set(0)
    
    def _open_book_file(self):
        """Открытие файла книги"""
        # Для Windows нужно явно указать каждый тип файла отдельно
        file_path = filedialog.askopenfilename(
            title="Выберите файл книги",
            filetypes=[
                ("Все поддерживаемые", "*.txt;*.md;*.markdown;*.docx"),
                ("Текстовые файлы (.txt)", "*.txt"),
                ("Markdown файлы (.md)", "*.md"),
                ("Markdown файлы (.markdown)", "*.markdown"),
                ("Документы Word (.docx)", "*.docx"),
                ("Все файлы", "*.*")
            ],
            defaultextension=".txt"
        )
        
        if not file_path:
            return
        
        # Логирование выбранного файла
        self.logger.info(f"Выбран файл: {file_path}")
        file_ext = Path(file_path).suffix.lower()
        self.logger.info(f"Расширение файла: {file_ext}")
        
        try:
            self.logger.info(f"Открытие файла: {file_path}")
            self._update_status("Парсинг файла книги...")
            
            # Применение пользовательского разделителя если есть
            custom_separator = self.config.get("book.custom_separator", "")
            if custom_separator:
                self.book_parser.set_custom_separator(custom_separator)
            
            # Применение настройки удаления Markdown разметки
            strip_markdown = self.config.get("book.strip_markdown", False)
            self.book_parser.set_strip_markdown(strip_markdown)
            
            # Парсинг книги
            chapters_data = self.book_parser.parse_file(file_path)
            
            if not chapters_data:
                messagebox.showwarning("Предупреждение", "Не удалось найти главы в файле")
                return
            
            # Сохранение в базу данных
            book = Book.create(
                name=Path(file_path).stem,
                file_path=file_path,
                file_type=Path(file_path).suffix[1:]
            )
            
            # Создание записей глав
            for idx, chapter_data in enumerate(chapters_data, 1):
                Chapter.create(
                    book=book,
                    title=chapter_data.get('title', f'Глава {idx}'),
                    content=chapter_data.get('content', ''),
                    chapter_number=idx,
                    status='new'
                )
            
            self.current_book = book
            self._load_book_data()
            self._update_status(f"Книга загружена: {len(chapters_data)} глав")
            
            # Активация кнопок
            self.sync_btn.configure(state="normal")
            self.publish_btn.configure(state="normal")
            
            messagebox.showinfo("Успех", f"Книга загружена!\nНайдено глав: {len(chapters_data)}")
            
        except Exception as e:
            self.logger.error(f"Ошибка при открытии файла: {e}", exc_info=True)
            messagebox.showerror("Ошибка", f"Не удалось открыть файл:\n{str(e)}")
            self._update_status("Ошибка при загрузке файла")
    
    def _load_book_data(self):
        """Загрузка данных книги в интерфейс"""
        if not self.current_book:
            return
        
        # Обновление панели информации
        self.book_info_panel.set_book(self.current_book)
        
        # Обновление таблицы глав
        chapters = list(Chapter.select().where(Chapter.book == self.current_book).order_by(Chapter.chapter_number))
        self.chapters_table.load_chapters(chapters)
    
    def _open_browser_for_auth(self):
        """Открытие браузера для авторизации"""
        # Защита от повторных вызовов
        if self.open_browser_btn.cget("state") == "disabled":
            return  # Уже идет процесс
        
        def auth_thread():
            try:
                self._update_status("Запуск браузера...")
                self.open_browser_btn.configure(state="disabled")
                
                # Инициализация клиента
                delay_min = self.config.get("boosty.delay_min", 3)
                delay_max = self.config.get("boosty.delay_max", 8)
                self.boosty_client = BoostyClient(self.logger, delay_min, delay_max)
                
                try:
                    self.boosty_client.start(headless=False)
                except BrowserNotInstalledError as e:
                    # Браузеры не установлены - показываем диалог установки
                    if self.boosty_client:
                        try:
                            self.boosty_client.stop()
                        except:
                            pass
                        self.boosty_client = None
                    # Показываем диалог только если еще не показывали
                    if not self._browser_install_dialog_shown:
                        self.root.after(0, lambda: self._handle_browser_not_installed())
                    else:
                        self.root.after(0, lambda: self._update_status("Браузеры не установлены. Используйте команду: playwright install chromium"))
                    self.root.after(0, lambda: self.open_browser_btn.configure(state="normal"))
                    return
                
                # Открытие страницы Boosty
                self._update_status("Открытие boosty.to...")
                self.boosty_client.page.goto("https://boosty.to", wait_until="networkidle")
                
                # Сообщение пользователю
                self.root.after(0, lambda: messagebox.showinfo(
                    "Авторизация",
                    "Браузер открыт на boosty.to\n\n"
                    "Пожалуйста:\n"
                    "1. Войдите в свой аккаунт в открывшемся браузере\n"
                    "2. Дождитесь загрузки главной страницы\n"
                    "3. Закройте это окно\n\n"
                    "Приложение автоматически определит авторизацию\n"
                    "и сохранит cookies через несколько секунд"
                ))
                
                # Ожидание авторизации пользователя
                self._update_status("Ожидание авторизации... (проверка каждые 2 секунды)")
                
                # Проверка авторизации каждые 2 секунды
                max_wait = 300  # Максимум 5 минут
                waited = 0
                while waited < max_wait:
                    time.sleep(2)
                    waited += 2
                    
                    # Обновление статуса
                    if waited % 10 == 0:  # Каждые 10 секунд
                        self._update_status(f"Ожидание авторизации... ({waited} сек)")
                    
                    # Проверка авторизации
                    try:
                        profile_button = self.boosty_client.page.query_selector('a[href*="/profile"], a[href*="/settings"]')
                        login_button = self.boosty_client.page.query_selector('a[href*="/login"]')
                        
                        # Если есть кнопка профиля или нет кнопки входа - значит авторизованы
                        if profile_button or (not login_button and waited > 10):
                            # Всегда используем "Sentinel" как username
                            username = "Sentinel"
                            
                            # Сохранение cookies
                            if getattr(sys, 'frozen', False):
                                app_dir = Path(sys.executable).parent
                            else:
                                app_dir = Path(__file__).parent.parent
                            cookies_dir = app_dir / "cookies"
                            cookies_dir.mkdir(exist_ok=True)
                            cookies_path = cookies_dir / "boosty_cookies.json"
                            
                            if self.boosty_client.save_cookies(str(cookies_path)):
                                # Сохранение username в конфигурацию - всегда используем "Sentinel"
                                username = "Sentinel"
                                self.config.set("boosty.username", username)
                                self.config.set("boosty.cookies_path", str(cookies_path))
                                
                                self.logger.info(f"Cookies сохранены: {cookies_path}")
                                self.logger.info(f"Username: {username}")
                                
                                # Показываем диалог с кнопкой "Готово" для начала синхронизации
                                self._update_status("Авторизация успешна, cookies сохранены. Нажмите 'Готово' для синхронизации")
                                
                                # Активация кнопок
                                self.root.after(0, lambda: self.sync_btn.configure(state="normal"))
                                if self.current_book:
                                    self.root.after(0, lambda: self.publish_btn.configure(state="normal"))
                                
                                # Показываем диалог с кнопкой "Готово"
                                self.root.after(0, lambda: self._show_auth_ready_dialog(username, str(cookies_path)))
                                
                                # НЕ останавливаем браузер сразу - пользователь может закрыть его сам
                                # или он закроется после нажатия "Готово"
                                return
                    except Exception as e:
                        self.logger.debug(f"Проверка авторизации: {e}")
                        continue
                
                # Если не авторизовались за отведенное время
                self.root.after(0, lambda: messagebox.showwarning(
                    "Предупреждение",
                    "Авторизация не завершена.\n"
                    "Браузер будет закрыт."
                ))
                
                if self.boosty_client:
                    self.boosty_client.stop()
                    self.boosty_client = None
                
            except BrowserNotInstalledError as e:
                self.logger.error(f"Браузеры не установлены: {e}")
                # Предложение установить браузеры
                self.root.after(0, lambda: self._handle_browser_not_installed())
            except Exception as e:
                self.logger.error(f"Ошибка при открытии браузера: {e}", exc_info=True)
                self.root.after(0, lambda: messagebox.showerror("Ошибка", f"Ошибка при открытии браузера:\n{str(e)}"))
                self.root.after(0, lambda: self._update_status("Ошибка при открытии браузера"))
                if self.boosty_client:
                    try:
                        self.boosty_client.stop()
                    except:
                        pass
                    self.boosty_client = None
            finally:
                self.root.after(0, lambda: self.open_browser_btn.configure(state="normal"))
        
        threading.Thread(target=auth_thread, daemon=True).start()
    
    def _open_system_browser_for_auth(self):
        """Открытие браузера Playwright для авторизации"""
        # Защита от повторных вызовов
        if self.open_browser_btn.cget("state") == "disabled":
            return  # Уже идет процесс
        
        def auth_thread():
            try:
                self._update_status("Запуск браузера...")
                self.open_browser_btn.configure(state="disabled")
                
                # Проверка наличия браузеров
                if not check_playwright_browsers():
                    self.root.after(0, lambda: self._handle_browser_not_installed())
                    self.root.after(0, lambda: self.open_browser_btn.configure(state="normal"))
                    return
                
                # Инициализация клиента Playwright
                delay_min = self.config.get("boosty.delay_min", 3)
                delay_max = self.config.get("boosty.delay_max", 8)
                self.boosty_client = BoostyClient(self.logger, delay_min, delay_max)
                
                try:
                    self.boosty_client.start(headless=False)
                except BrowserNotInstalledError as e:
                    self.root.after(0, lambda: self._handle_browser_not_installed())
                    self.root.after(0, lambda: self.open_browser_btn.configure(state="normal"))
                    return
                except Exception as e:
                    self.logger.error(f"Ошибка запуска браузера: {e}", exc_info=True)
                    self.root.after(0, lambda: messagebox.showerror(
                        "Ошибка",
                        f"Не удалось запустить браузер:\n{str(e)}\n\n"
                        "Попробуйте перезапустить приложение."
                    ))
                    self.root.after(0, lambda: self._update_status("Ошибка запуска браузера"))
                    self.root.after(0, lambda: self.open_browser_btn.configure(state="normal"))
                    return
                
                # Переход на boosty.to
                self._update_status("Открытие boosty.to...")
                try:
                    self.boosty_client.page.goto("https://boosty.to", wait_until="networkidle", timeout=30000)
                except Exception as e:
                    self.logger.error(f"Ошибка загрузки страницы: {e}", exc_info=True)
                    self.root.after(0, lambda: messagebox.showerror(
                        "Ошибка",
                        f"Не удалось загрузить страницу:\n{str(e)}"
                    ))
                    self.boosty_client.stop()
                    self.boosty_client = None
                    self.root.after(0, lambda: self.open_browser_btn.configure(state="normal"))
                    return
                
                # Сообщение пользователю
                self.root.after(0, lambda: messagebox.showinfo(
                    "Авторизация",
                    "Браузер открыт на boosty.to\n\n"
                    "Пожалуйста:\n"
                    "1. Войдите в свой аккаунт в открывшемся браузере\n"
                    "2. Дождитесь загрузки главной страницы\n"
                    "3. Закройте это окно\n\n"
                    "Приложение автоматически определит авторизацию\n"
                    "и сохранит cookies через несколько секунд"
                ))
                
                # Ожидание авторизации пользователя
                self._update_status("Ожидание авторизации... (проверка каждые 3 секунды)")
                
                # Проверка авторизации каждые 3 секунды
                max_wait = 300  # Максимум 5 минут
                waited = 0
                check_count = 0
                
                while waited < max_wait:
                    time.sleep(3)
                    waited += 3
                    check_count += 1
                    
                    # Обновление статуса каждые 15 секунд
                    if check_count % 5 == 0:
                        self._update_status(f"Ожидание авторизации... ({waited} сек)")
                    
                    # Проверка авторизации
                    try:
                        # Проверяем наличие элементов, указывающих на авторизацию
                        page = self.boosty_client.page
                        
                        # Проверка на кнопку профиля или настройки
                        profile_selectors = [
                            'a[href*="/profile"]',
                            'a[href*="/settings"]',
                            '[class*="profile"]',
                            '[class*="user"]'
                        ]
                        
                        is_authorized = False
                        for selector in profile_selectors:
                            try:
                                element = page.query_selector(selector)
                                if element:
                                    is_authorized = True
                                    break
                            except:
                                continue
                        
                        # Дополнительная проверка - отсутствие кнопки входа
                        if not is_authorized:
                            try:
                                login_button = page.query_selector('a[href*="/login"]')
                                # Если нет кнопки входа и прошло больше 15 секунд - возможно авторизованы
                                if not login_button and waited > 15:
                                    # Проверяем URL - если не на странице логина, возможно авторизованы
                                    current_url = page.url
                                    if '/login' not in current_url and '/register' not in current_url:
                                        is_authorized = True
                            except:
                                pass
                        
                        if is_authorized:
                            # Всегда используем "Sentinel" как username
                            username = "Sentinel"
                            
                            # Сохранение cookies
                            if getattr(sys, 'frozen', False):
                                app_dir = Path(sys.executable).parent
                            else:
                                app_dir = Path(__file__).parent.parent
                            cookies_dir = app_dir / "cookies"
                            cookies_dir.mkdir(exist_ok=True)
                            cookies_path = cookies_dir / "boosty_cookies.json"
                            
                            if self.boosty_client.save_cookies(str(cookies_path)):
                                # Сохранение username в конфигурацию
                                self.config.set("boosty.username", username)
                                self.config.set("boosty.cookies_path", str(cookies_path))
                                
                                self.logger.info(f"Cookies сохранены: {cookies_path}")
                                self.logger.info(f"Username: {username}")
                                
                                # Показываем диалог с кнопкой "Готово" для начала синхронизации
                                self._update_status("Авторизация успешна, cookies сохранены. Нажмите 'Готово' для синхронизации")
                                
                                # Активация кнопок
                                self.root.after(0, lambda: self.sync_btn.configure(state="normal"))
                                if self.current_book:
                                    self.root.after(0, lambda: self.publish_btn.configure(state="normal"))
                                
                                # Показываем диалог с кнопкой "Готово"
                                self.root.after(0, lambda: self._show_auth_ready_dialog(username, str(cookies_path)))
                                
                                # НЕ останавливаем браузер сразу - пользователь может закрыть его сам
                                # или он закроется после нажатия "Готово"
                                self.root.after(0, lambda: self.open_browser_btn.configure(state="normal"))
                                return
                            else:
                                self.logger.warning("Не удалось сохранить cookies")
                    except Exception as e:
                        self.logger.debug(f"Проверка авторизации (попытка {check_count}): {e}")
                        continue
                
                # Если не авторизовались за отведенное время
                self.root.after(0, lambda: messagebox.showwarning(
                    "Предупреждение",
                    "Авторизация не завершена за отведенное время.\n\n"
                    "Браузер будет закрыт.\n"
                    "Попробуйте еще раз."
                ))
                
                if self.boosty_client:
                    try:
                        self.boosty_client.stop()
                    except:
                        pass
                    self.boosty_client = None
                self.root.after(0, lambda: self.open_browser_btn.configure(state="normal"))
                self._update_status("Авторизация не завершена")
                
            except Exception as e:
                self.logger.error(f"Ошибка при открытии браузера: {e}", exc_info=True)
                self.root.after(0, lambda: messagebox.showerror(
                    "Ошибка",
                    f"Ошибка при открытии браузера:\n{str(e)}\n\n"
                    "Попробуйте перезапустить приложение."
                ))
                self.root.after(0, lambda: self._update_status("Ошибка при открытии браузера"))
                if self.boosty_client:
                    try:
                        self.boosty_client.stop()
                    except:
                        pass
                    self.boosty_client = None
                self.root.after(0, lambda: self.open_browser_btn.configure(state="normal"))
        
        threading.Thread(target=auth_thread, daemon=True).start()
    
    def _open_playwright_for_cookies(self, force_login: bool = False):
        """Открытие браузера Playwright для авторизации и сохранения cookies"""
        # Защита от повторных вызовов
        if self.open_browser_btn.cget("state") == "disabled":
            return  # Уже идет процесс
        
        def auth_thread():
            try:
                # Импорт Path в начале функции для использования внутри
                from pathlib import Path
                
                self._update_status("Проверка браузеров...")
                
                # Сначала проверяем наличие браузеров (несколько раз для надежности)
                browsers_installed = False
                for attempt in range(3):
                    browsers_installed = check_playwright_browsers()
                    self.logger.info(f"Попытка {attempt + 1}: Результат проверки браузеров: {browsers_installed}")
                    if browsers_installed:
                        break
                    import time
                    time.sleep(0.5)  # Небольшая задержка между попытками
                
                if not browsers_installed:
                    self.logger.warning("Браузеры не найдены при проверке после 3 попыток")
                    # Дополнительная диагностика
                    from pathlib import Path
                    import platform
                    if platform.system() == "Windows":
                        playwright_dir = Path.home() / "AppData" / "Local" / "ms-playwright"
                    else:
                        playwright_dir = Path.home() / ".cache" / "ms-playwright"
                    self.logger.info(f"Директория браузеров существует: {playwright_dir.exists()}")
                    if playwright_dir.exists():
                        chromium_dirs = list(playwright_dir.glob("chromium-*"))
                        self.logger.info(f"Найдено директорий Chromium: {len(chromium_dirs)}")
                        for chrom_dir in chromium_dirs:
                            chrome_exe = chrom_dir / "chrome-win" / "chrome.exe"
                            self.logger.info(f"  {chrom_dir.name}: chrome.exe существует = {chrome_exe.exists()}")
                    
                    self.root.after(0, lambda: self._handle_browser_not_installed())
                    self.root.after(0, lambda: self.open_browser_btn.configure(state="normal"))
                    return
                
                self.logger.info("✅ Браузеры найдены, продолжаем запуск...")
                
                self._update_status("Запуск браузера Playwright...")
                self.open_browser_btn.configure(state="disabled")
                
                # Инициализация клиента Playwright
                delay_min = self.config.get("boosty.delay_min", 3)
                delay_max = self.config.get("boosty.delay_max", 8)
                self.boosty_client = BoostyClient(self.logger, delay_min, delay_max)
                
                try:
                    self.boosty_client.start(headless=False)
                    self.logger.info("✅ Браузер успешно запущен")
                except BrowserNotInstalledError as e:
                    self.logger.error(f"BrowserNotInstalledError при запуске: {e}")
                    # Повторная проверка браузеров для диагностики
                    browsers_check = check_playwright_browsers()
                    self.logger.info(f"Повторная проверка браузеров после ошибки: {browsers_check}")
                    if browsers_check:
                        # Браузеры найдены, но не запускаются - возможно другая проблема
                        self.root.after(0, lambda: messagebox.showerror(
                            "Ошибка запуска браузера",
                            f"Браузеры найдены, но не запускаются.\n\n"
                            f"Ошибка: {str(e)}\n\n"
                            f"Попробуйте:\n"
                            f"1. Перезапустить приложение\n"
                            f"2. Переустановить браузеры: playwright install --force chromium\n"
                            f"3. Проверить логи в папке logs/"
                        ))
                    else:
                        self.root.after(0, lambda: self._handle_browser_not_installed())
                    self.root.after(0, lambda: self.open_browser_btn.configure(state="normal"))
                    return
                except Exception as e:
                    self.logger.error(f"Ошибка запуска браузера: {e}", exc_info=True)
                    # Проверяем, может быть браузеры все-таки установлены
                    browsers_check = check_playwright_browsers()
                    self.logger.info(f"Проверка браузеров после ошибки: {browsers_check}")
                    self.root.after(0, lambda: messagebox.showerror(
                        "Ошибка",
                        f"Не удалось запустить браузер:\n{str(e)}\n\n"
                        f"Браузеры {'найдены' if browsers_check else 'не найдены'} при проверке.\n\n"
                        "Проверьте логи в папке logs/"
                    ))
                    self._update_status("Ошибка запуска браузера")
                    self.root.after(0, lambda: self.open_browser_btn.configure(state="normal"))
                    return
                
                # Переход на boosty.to
                self._update_status("Открытие boosty.to...")
                try:
                    # Небольшая задержка для стабилизации браузера
                    import time
                    time.sleep(1)
                    
                    # Переход на boosty.to (используем более мягкий wait_until для избежания таймаутов)
                    self.boosty_client.page.goto("https://boosty.to", wait_until="domcontentloaded", timeout=60000)
                    self.logger.info("✅ Успешно перешли на boosty.to")
                    
                    # Дополнительная проверка - убеждаемся, что страница загрузилась
                    current_url = self.boosty_client.page.url
                    self.logger.info(f"Текущий URL: {current_url}")
                    
                    if "about:blank" in current_url or not current_url:
                        # Страница не загрузилась, пробуем еще раз
                        self.logger.warning("Страница не загрузилась, повторная попытка...")
                        time.sleep(2)
                        self.boosty_client.page.goto("https://boosty.to", wait_until="domcontentloaded", timeout=30000)
                        self.logger.info("✅ Повторный переход выполнен")
                    
                except Exception as e:
                    error_msg = str(e)
                    self.logger.error(f"Ошибка при переходе на boosty.to: {error_msg}", exc_info=True)
                    # Пробуем альтернативный способ загрузки
                    try:
                        self.logger.info("Попытка альтернативного способа загрузки...")
                        self.boosty_client.page.goto("https://boosty.to", wait_until="domcontentloaded", timeout=30000)
                        self.logger.info("✅ Альтернативный способ загрузки успешен")
                    except Exception as e2:
                        self.logger.error(f"Альтернативный способ также не сработал: {e2}")
                        raise e  # Возвращаем исходную ошибку
                
                # Попытка автоматического входа, если сохранены учетные данные
                from utils.credentials import CredentialsManager
                creds_manager = CredentialsManager(self.logger)
                saved_email = creds_manager.get_email()
                saved_password = creds_manager.get_password()
                
                auto_login_success = False
                if saved_email and saved_password:
                    self.logger.info("Обнаружены сохраненные учетные данные, попытка автоматического входа...")
                    self._update_status("Попытка автоматического входа...")
                    
                    auto_login_success = self.boosty_client.auto_login(saved_email, saved_password)
                    
                    if auto_login_success:
                        self.logger.info("✅ Автоматический вход выполнен успешно")
                        self._update_status("Автоматический вход выполнен, проверка авторизации...")
                        # Продолжаем проверку авторизации ниже
                    else:
                        self.logger.warning("Автоматический вход не удался, ожидание ручной авторизации...")
                        # Сообщение пользователю
                        self.root.after(0, lambda: messagebox.showinfo(
                            "Авторизация",
                            "Автоматический вход не удался.\n\n"
                            "Браузер открыт на boosty.to\n\n"
                            "Пожалуйста:\n"
                            "1. Войдите в свой аккаунт в открывшемся браузере\n"
                            "   (Если Google авторизация не работает, используйте\n"
                            "    обычный вход через email/пароль)\n"
                            "2. Дождитесь загрузки главной страницы или профиля\n"
                            "3. Закройте это окно\n\n"
                            "Приложение автоматически определит авторизацию\n"
                            "и сохранит cookies через несколько секунд"
                        ))
                else:
                    # Сообщение пользователю
                    self.root.after(0, lambda: messagebox.showinfo(
                        "Авторизация",
                        "Браузер открыт на boosty.to\n\n"
                        "Пожалуйста:\n"
                        "1. Войдите в свой аккаунт в открывшемся браузере\n"
                        "   (Если Google авторизация не работает, используйте\n"
                        "    обычный вход через email/пароль)\n"
                        "2. Дождитесь загрузки главной страницы или профиля\n"
                        "3. Закройте это окно\n\n"
                        "Приложение автоматически определит авторизацию\n"
                        "и сохранит cookies через несколько секунд\n\n"
                        "💡 Совет: Сохраните логин и пароль в настройках\n"
                        "для автоматического входа в следующий раз"
                    ))
                
                # Ожидание авторизации пользователя
                self._update_status("Ожидание авторизации... (проверка каждые 2 секунды)")
                
                # Проверка авторизации каждые 2 секунды
                max_wait = 300  # Максимум 5 минут
                waited = 0
                while waited < max_wait:
                    time.sleep(2)
                    waited += 2
                    
                    # Обновление статуса
                    if waited % 10 == 0:  # Каждые 10 секунд
                        self._update_status(f"Ожидание авторизации... ({waited} сек)")
                    
                    # Проверка авторизации
                    try:
                        # Проверяем текущий URL
                        current_url = self.boosty_client.page.url
                        self.logger.debug(f"Текущий URL: {current_url}")
                        
                        # Игнорируем ошибки Google авторизации - продолжаем проверку
                        if "accounts.google" in current_url or "google.com" in current_url:
                            # Если пользователь на странице Google, просто ждем
                            # Возможно, он авторизуется или уже авторизован
                            self.logger.debug(f"Обнаружена страница Google: {current_url}, продолжаем ожидание...")
                            # Пытаемся вернуться на boosty.to если застряли на Google
                            if waited > 30:  # Если прошло больше 30 секунд
                                try:
                                    self.logger.info("Попытка вернуться на boosty.to...")
                                    self.boosty_client.page.goto("https://boosty.to", wait_until="domcontentloaded", timeout=10000)
                                except:
                                    pass  # Игнорируем ошибки, продолжаем ожидание
                            continue
                        
                        # Проверка 1: URL содержит username (boosty.to/username)
                        is_authorized = False
                        self.logger.debug(f"Проверка авторизации: URL = {current_url}")
                        
                        # Проверяем URL - если это страница профиля пользователя
                        if 'boosty.to/' in current_url:
                            # Разбираем URL
                            if current_url.startswith('https://boosty.to/') or current_url.startswith('http://boosty.to/'):
                                # Извлекаем путь после boosty.to/
                                url_parts = current_url.replace('https://boosty.to/', '').replace('http://boosty.to/', '').split('/')
                                username_part = url_parts[0] if url_parts else ''
                                
                                # Если это не служебные страницы и не пусто - значит профиль пользователя
                                excluded_parts = ['login', 'register', 'post', 'search', 'discover', 'about', 'help', 'support', '']
                                if username_part and username_part not in excluded_parts:
                                    is_authorized = True
                                    self.logger.info(f"✅ Авторизация определена по URL: {current_url} (username: {username_part})")
                        
                        # Проверка 2: Наличие элементов профиля
                        if not is_authorized:
                            try:
                                # Ищем различные индикаторы авторизации
                                profile_selectors = [
                                    'a[href*="/profile"]',
                                    'a[href*="/settings"]',
                                    '[class*="profile"]',
                                    '[class*="user-menu"]',
                                    '[data-testid*="profile"]',
                                    'button[aria-label*="профиль"]',
                                    'button[aria-label*="profile"]'
                                ]
                                
                                for selector in profile_selectors:
                                    try:
                                        element = self.boosty_client.page.query_selector(selector)
                                        if element:
                                            is_authorized = True
                                            self.logger.info(f"Авторизация определена по селектору: {selector}")
                                            break
                                    except:
                                        continue
                            except Exception as e:
                                self.logger.debug(f"Ошибка при проверке селекторов: {e}")
                        
                        # Проверка 3: Отсутствие кнопки входа (если прошло достаточно времени)
                        if not is_authorized and waited > 15:
                            try:
                                login_button = self.boosty_client.page.query_selector('a[href*="/login"], button:has-text("Войти"), button:has-text("Login")')
                                if not login_button:
                                    # Нет кнопки входа и не на странице логина - возможно авторизованы
                                    if '/login' not in current_url and '/register' not in current_url:
                                        is_authorized = True
                                        self.logger.info("Авторизация определена по отсутствию кнопки входа")
                            except:
                                pass
                        
                        if is_authorized:
                            # Всегда используем "Sentinel" как username
                            username = "Sentinel"
                            
                            # Сохранение cookies
                            if getattr(sys, 'frozen', False):
                                app_dir = Path(sys.executable).parent
                            else:
                                app_dir = Path(__file__).parent.parent
                            cookies_dir = app_dir / "cookies"
                            cookies_dir.mkdir(exist_ok=True)
                            cookies_path = cookies_dir / "boosty_cookies.json"
                            
                            if self.boosty_client.save_cookies(str(cookies_path)):
                                # Сохранение username в конфигурацию
                                self.config.set("boosty.username", username)
                                self.config.set("boosty.cookies_path", str(cookies_path))
                                
                                self.logger.info(f"Cookies сохранены: {cookies_path}")
                                self.logger.info(f"Username: {username}")
                                
                                # Показываем диалог с кнопкой "Готово" для начала синхронизации
                                self._update_status("Авторизация успешна, cookies сохранены. Нажмите 'Готово' для синхронизации")
                                
                                # Активация кнопок
                                self.root.after(0, lambda: self.sync_btn.configure(state="normal"))
                                if self.current_book:
                                    self.root.after(0, lambda: self.publish_btn.configure(state="normal"))
                                
                                # Показываем диалог с кнопкой "Готово"
                                self.root.after(0, lambda: self._show_auth_ready_dialog(username, str(cookies_path)))
                                
                                # НЕ останавливаем браузер сразу - пользователь может закрыть его сам
                                # или он закроется после нажатия "Готово"
                                self.root.after(0, lambda: self.open_browser_btn.configure(state="normal"))
                                return
                            else:
                                self.logger.warning("Не удалось сохранить cookies")
                    except Exception as e:
                        error_msg = str(e)
                        self.logger.debug(f"Проверка авторизации: {error_msg}")
                        # Если ошибка связана с закрытием страницы, прекращаем проверку
                        if "closed" in error_msg.lower() or "target page" in error_msg.lower():
                            self.logger.warning("Браузер или страница закрыты, прекращаем проверку авторизации")
                            break
                        continue
                
                # Если не авторизовались за отведенное время
                self.root.after(0, lambda: messagebox.showwarning(
                    "Предупреждение",
                    "Авторизация не завершена.\n"
                    "Браузер будет закрыт."
                ))
                
                if self.boosty_client:
                    self.boosty_client.stop()
                    self.boosty_client = None
                self.root.after(0, lambda: self.open_browser_btn.configure(state="normal"))
                
            except Exception as e:
                self.logger.error(f"Ошибка при открытии браузера Playwright: {e}", exc_info=True)
                self.root.after(0, lambda: messagebox.showerror("Ошибка", f"Ошибка при открытии браузера:\n{str(e)}"))
                self._update_status("Ошибка при открытии браузера")
                if self.boosty_client:
                    try:
                        self.boosty_client.stop()
                    except:
                        pass
                    self.boosty_client = None
                self.root.after(0, lambda: self.open_browser_btn.configure(state="normal"))
        
        threading.Thread(target=auth_thread, daemon=True).start()
    
    def _check_auth_and_save_cookies(self):
        """Проверка авторизации и сохранение cookies через Playwright (старая версия - не используется)"""
        def check_thread():
            try:
                self._update_status("Проверка авторизации через Playwright...")
                
                # Инициализация клиента Playwright
                delay_min = self.config.get("boosty.delay_min", 3)
                delay_max = self.config.get("boosty.delay_max", 8)
                self.boosty_client = BoostyClient(self.logger, delay_min, delay_max)
                
                try:
                    self.boosty_client.start(headless=False)
                except BrowserNotInstalledError as e:
                    self.root.after(0, lambda: messagebox.showwarning(
                        "Браузеры не установлены",
                        "Для сохранения cookies необходимо установить браузеры Playwright.\n\n"
                        "Используйте функцию установки браузеров."
                    ))
                    self.root.after(0, lambda: self._update_status("Браузеры Playwright не установлены"))
                    self.root.after(0, lambda: self.open_browser_btn.configure(state="normal"))
                    return
                
                # Переход на boosty.to
                self._update_status("Переход на boosty.to...")
                self.boosty_client.page.goto("https://boosty.to", wait_until="networkidle")
                time.sleep(2)
                
                # Проверка авторизации
                self._update_status("Проверка авторизации...")
                profile_button = self.boosty_client.page.query_selector('a[href*="/profile"], a[href*="/settings"]')
                login_button = self.boosty_client.page.query_selector('a[href*="/login"]')
                
                if profile_button or (not login_button):
                    # Авторизованы - сохраняем cookies
                    # Всегда используем "Sentinel" как username
                    username = "Sentinel"
                    
                    # Сохранение cookies
                    cookies_dir = Path("cookies")
                    cookies_dir.mkdir(exist_ok=True)
                    cookies_path = cookies_dir / "boosty_cookies.json"
                    
                    if self.boosty_client.save_cookies(str(cookies_path)):
                        # Сохранение username в конфигурацию
                        self.config.set("boosty.username", username)
                        self.config.set("boosty.cookies_path", str(cookies_path))
                        
                        self.logger.info(f"Cookies сохранены: {cookies_path}")
                        self.logger.info(f"Username: {username}")
                        
                        # Показываем диалог с кнопкой "Готово" для начала синхронизации
                        self._update_status("Авторизация успешна, cookies сохранены. Нажмите 'Готово' для синхронизации")
                        
                        # Активация кнопок
                        self.root.after(0, lambda: self.sync_btn.configure(state="normal"))
                        if self.current_book:
                            self.root.after(0, lambda: self.publish_btn.configure(state="normal"))
                        
                        # Показываем диалог с кнопкой "Готово"
                        self.root.after(0, lambda: self._show_auth_ready_dialog(username, str(cookies_path)))
                        
                        # НЕ останавливаем браузер сразу - пользователь может закрыть его сам
                        # или он закроется после нажатия "Готово"
                    else:
                        self.root.after(0, lambda: messagebox.showwarning(
                            "Предупреждение",
                            "Не удалось сохранить cookies.\n"
                            "Попробуйте еще раз."
                        ))
                        self.boosty_client.stop()
                        self.boosty_client = None
                else:
                    # Не авторизованы
                    self.root.after(0, lambda: messagebox.showwarning(
                        "Не авторизовано",
                        "Авторизация не обнаружена.\n\n"
                        "Убедитесь, что вы авторизовались в системном браузере,\n"
                        "и попробуйте еще раз."
                    ))
                    self._update_status("Авторизация не обнаружена")
                    self.boosty_client.stop()
                    self.boosty_client = None
                
            except Exception as e:
                self.logger.error(f"Ошибка при проверке авторизации: {e}", exc_info=True)
                self.root.after(0, lambda: messagebox.showerror("Ошибка", f"Ошибка при проверке авторизации:\n{str(e)}"))
                self.root.after(0, lambda: self._update_status("Ошибка при проверке авторизации"))
                if self.boosty_client:
                    try:
                        self.boosty_client.stop()
                    except:
                        pass
                    self.boosty_client = None
            finally:
                self.root.after(0, lambda: self.open_browser_btn.configure(state="normal"))
        
        threading.Thread(target=check_thread, daemon=True).start()
    
    def _handle_browser_not_installed(self):
        """Обработка случая, когда браузеры Playwright не установлены"""
        # Если диалог уже показывался в этой сессии, не показываем снова
        if self._browser_install_dialog_shown:
            self._update_status("Браузеры не установлены. Используйте команду: playwright install chromium")
            self.open_browser_btn.configure(state="normal")
            return
        
        # Помечаем, что диалог был показан
        self._browser_install_dialog_shown = True
        
        # Создаем диалоговое окно
        response = messagebox.askyesno(
            "Браузеры не установлены",
            "Для работы приложения необходимо установить браузеры Playwright.\n\n"
            "Установить сейчас?\n\n"
            "Это может занять несколько минут.\n"
            "(Будет установлен только Chromium, ~150 МБ)"
        )
        
        if not response:
            # Пользователь отказался от установки
            self._update_status("Установка браузеров отменена")
            # Сбрасываем флаг, чтобы можно было показать снова при следующей попытке
            self._browser_install_dialog_shown = False
            self.open_browser_btn.configure(state="normal")
            return
        
        # Установка браузеров в отдельном потоке
        def install_thread():
            try:
                self._update_status("Установка браузеров Playwright...")
                self.open_browser_btn.configure(state="disabled")
                
                # Callback для обновления прогресса
                def update_progress(percent, speed, eta, message):
                    """Обновление прогресса установки"""
                    self.root.after(0, lambda: self._update_status(message))
                    self.root.after(0, lambda: self.progress_bar.set(percent / 100.0 if percent else 0))
                
                success, message = install_playwright_browsers(self.logger, progress_callback=update_progress)
                
                if success:
                        # Небольшая задержка перед проверкой (браузеры могут еще устанавливаться)
                        import time
                        time.sleep(5)  # Увеличена задержка до 5 секунд
                        
                        # Сбрасываем флаг, чтобы можно было попробовать снова
                        self._browser_install_dialog_shown = False
                        
                        # Проверяем еще раз после установки (несколько попыток)
                        browser_installed = False
                        for attempt in range(3):  # 3 попытки проверки
                            if check_playwright_browsers():
                                browser_installed = True
                                break
                            time.sleep(2)  # Пауза между попытками
                        
                        if browser_installed:
                            # Предлагаем сразу открыть браузер для авторизации
                            self.root.after(0, lambda: self._ask_open_browser_after_install())
                            self.root.after(0, lambda: self._update_status("Браузеры установлены, готово к работе"))
                        else:
                            # Браузеры установлены, но проверка не прошла
                            # Предлагаем попробовать открыть браузер - возможно он все же работает
                            self.root.after(0, lambda: messagebox.showinfo(
                                "Установка завершена",
                                "Браузеры Playwright установлены.\n\n"
                                "Попробуйте нажать 'Открыть браузер'.\n"
                                "Если возникнут проблемы, перезапустите приложение."
                            ))
                            self.root.after(0, lambda: self._update_status("Браузеры установлены, можно попробовать открыть"))
                            self.root.after(0, lambda: self.open_browser_btn.configure(state="normal"))
                else:
                    self.root.after(0, lambda: messagebox.showerror(
                        "Ошибка",
                        f"Не удалось установить браузеры:\n{message}\n\n"
                        "Попробуйте установить вручную через командную строку:\n"
                        "playwright install chromium"
                    ))
                    self.root.after(0, lambda: self._update_status("Ошибка установки браузеров"))
            except Exception as e:
                self.logger.error(f"Ошибка при установке браузеров: {e}", exc_info=True)
                self.root.after(0, lambda: messagebox.showerror(
                    "Ошибка",
                    f"Ошибка при установке браузеров:\n{str(e)}\n\n"
                    "Попробуйте установить вручную через командную строку:\n"
                    "playwright install chromium"
                ))
            finally:
                self.root.after(0, lambda: self.open_browser_btn.configure(state="normal"))
        
        threading.Thread(target=install_thread, daemon=True).start()
    
    def _ask_open_browser_after_install(self):
        """Предложение открыть браузер после установки браузеров"""
        response = messagebox.askyesno(
            "Успех",
            "Браузеры Playwright успешно установлены!\n\n"
            "Открыть браузер для авторизации сейчас?"
        )
        
        if response:
            # Сбрасываем флаг перед открытием браузера
            self._browser_install_dialog_shown = False
            # Небольшая задержка перед открытием браузера
            import time
            time.sleep(2)  # Даем время системе обработать установку
            # Открываем браузер для авторизации
            self._open_playwright_for_cookies()
    
    def _show_auth_ready_dialog(self, username: Optional[str], cookies_path: str):
        """
        Показ диалога с кнопкой "Готово" после успешной авторизации
        
        Args:
            username: Имя пользователя Boosty
            cookies_path: Путь к сохраненным cookies
        """
        # Создаем диалоговое окно
        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Авторизация успешна")
        dialog.geometry("500x300")
        dialog.resizable(False, False)
        
        # Делаем окно модальным
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Центрируем окно
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (dialog.winfo_width() // 2)
        y = (dialog.winfo_screenheight() // 2) - (dialog.winfo_height() // 2)
        dialog.geometry(f"+{x}+{y}")
        
        # Основной контейнер
        main_frame = ctk.CTkFrame(dialog)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Заголовок
        title_label = ctk.CTkLabel(
            main_frame,
            text="✅ Авторизация успешна!",
            font=ctk.CTkFont(size=20, weight="bold")
        )
        title_label.pack(pady=(10, 20))
        
        # Информация
        info_text = f"Cookies сохранены\nUsername: {username if username else 'не определен'}\n\n"
        info_text += "Нажмите 'Готово', чтобы:\n"
        info_text += "• Закрыть браузер\n"
        if self.current_book:
            info_text += "• Начать синхронизацию с аккаунтом"
        else:
            info_text += "• Готово к работе"
        
        info_label = ctk.CTkLabel(
            main_frame,
            text=info_text,
            font=ctk.CTkFont(size=14),
            justify="left"
        )
        info_label.pack(pady=10)
        
        # Кнопки
        buttons_frame = ctk.CTkFrame(main_frame)
        buttons_frame.pack(pady=20)
        
        def on_ready():
            """Обработчик нажатия кнопки 'Готово'"""
            # Закрываем браузер
            if self.boosty_client:
                try:
                    self.boosty_client.stop()
                    self.boosty_client = None
                except:
                    pass
            
            # Закрываем диалог
            dialog.destroy()
            
            # Если есть книга, начинаем синхронизацию
            if self.current_book:
                self.logger.info("Начинаем автоматическую синхронизацию после авторизации")
                self._sync_with_boosty()
            else:
                self._update_status("Авторизация завершена. Откройте файл книги для синхронизации")
        
        ready_btn = ctk.CTkButton(
            buttons_frame,
            text="✅ Готово",
            command=on_ready,
            width=200,
            height=40,
            fg_color="green",
            hover_color="darkgreen",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        ready_btn.pack(side="left", padx=10)
        
        cancel_btn = ctk.CTkButton(
            buttons_frame,
            text="Отмена",
            command=lambda: dialog.destroy(),
            width=150,
            height=40
        )
        cancel_btn.pack(side="left", padx=10)
        
        # Фокус на кнопке "Готово"
        dialog.after(100, lambda: ready_btn.focus_set())
    
    def _sync_with_boosty(self):
        """Синхронизация с Boosty"""
        if not self.current_book:
            messagebox.showwarning("Предупреждение", "Сначала откройте файл книги")
            return
        
        # Проверка cookies
        cookies_path = self.config.get("boosty.cookies_path", "")
        
        if not cookies_path or not Path(cookies_path).exists():
            messagebox.showwarning(
                "Предупреждение",
                "Сначала авторизуйтесь через кнопку 'Открыть браузер'"
            )
            return
        
        # Запуск синхронизации в отдельном потоке
        def sync_thread():
            try:
                self._update_status("Запуск браузера...")
                self.sync_btn.configure(state="disabled")
                
                # Инициализация клиента
                delay_min = self.config.get("boosty.delay_min", 3)
                delay_max = self.config.get("boosty.delay_max", 8)
                self.boosty_client = BoostyClient(self.logger, delay_min, delay_max)
                
                try:
                    self.boosty_client.start(headless=False)
                except BrowserNotInstalledError as e:
                    self.root.after(0, lambda: self._handle_browser_not_installed())
                    return
                
                # Авторизация через cookies
                self._update_status("Авторизация...")
                if not self.boosty_client.login_with_cookies(cookies_path):
                    # Если cookies не работают, открываем браузер для повторной авторизации
                    self.root.after(0, lambda: messagebox.showwarning(
                        "Ошибка авторизации",
                        "Cookies недействительны или истекли.\n"
                        "Используйте кнопку 'Открыть браузер' для повторной авторизации."
                    ))
                    self.boosty_client.stop()
                    return
                
                # Всегда используем "Sentinel" как username
                self.config.set("boosty.username", "Sentinel")
                
                # Синхронизация постов (username определится автоматически)
                self._update_status("Синхронизация постов...")
                posts = self.boosty_client.sync_posts()
                
                # Получение username для отображения - всегда используем "Sentinel"
                username = self.config.get("boosty.username", "Sentinel")
                
                if not posts:
                    messagebox.showwarning("Предупреждение", "Не удалось найти посты или они не загрузились")
                    self.boosty_client.stop()
                    return
                
                # Сопоставление постов с главами
                self._update_status("Сопоставление глав...")
                matched_count = 0
                
                for post in posts:
                    post_title = post.get('title', '').lower()
                    
                    # Поиск соответствующей главы
                    for chapter in Chapter.select().where(Chapter.book == self.current_book):
                        chapter_title = chapter.title.lower()
                        
                        # Простое сопоставление по заголовку
                        if chapter_title in post_title or post_title in chapter_title:
                            chapter.status = 'uploaded'
                            chapter.boosty_post_url = post.get('url')
                            chapter.uploaded_at = datetime.now()
                            chapter.save()
                            matched_count += 1
                            break
                
                # Обновление интерфейса
                self.root.after(0, lambda: self._load_book_data())
                self.root.after(0, lambda: self._update_status(f"Синхронизация завершена. Найдено совпадений: {matched_count}"))
                self.root.after(0, lambda: messagebox.showinfo(
                    "Успех",
                    f"Синхронизация завершена!\nНайдено постов: {len(posts)}\nСопоставлено глав: {matched_count}"
                ))
                
                # Остановка браузера
                self.boosty_client.stop()
                self.boosty_client = None
                
            except Exception as e:
                self.logger.error(f"Ошибка синхронизации: {e}", exc_info=True)
                self.root.after(0, lambda: messagebox.showerror("Ошибка", f"Ошибка синхронизации:\n{str(e)}"))
                self.root.after(0, lambda: self._update_status("Ошибка синхронизации"))
                if self.boosty_client:
                    try:
                        self.boosty_client.stop()
                    except:
                        pass
                    self.boosty_client = None
            finally:
                self.root.after(0, lambda: self.sync_btn.configure(state="normal"))
        
        threading.Thread(target=sync_thread, daemon=True).start()
    
    def _publish_selected(self):
        """Публикация выбранных глав"""
        if not self.current_book:
            messagebox.showwarning("Предупреждение", "Сначала откройте файл книги")
            return
        
        selected_chapters = self.chapters_table.get_selected_chapters()
        
        if not selected_chapters:
            messagebox.showwarning("Предупреждение", "Выберите главы для публикации")
            return
        
        # Проверка cookies
        cookies_path = self.config.get("boosty.cookies_path", "")
        
        if not cookies_path or not Path(cookies_path).exists():
            messagebox.showwarning(
                "Предупреждение",
                "Сначала авторизуйтесь через кнопку 'Открыть браузер'"
            )
            return
        
        # Открытие диалога настройки публикации
        publish_dialog = PublishDialog(self.root, self.logger, len(selected_chapters))
        self.root.wait_window(publish_dialog)
        
        if not publish_dialog.result:
            return  # Пользователь отменил
        
        publish_settings = publish_dialog.result
        
        # Запуск публикации в отдельном потоке
        def publish_thread():
            try:
                self._update_status("Запуск браузера...")
                self.publish_btn.configure(state="disabled")
                self.open_file_btn.configure(state="disabled")
                self.sync_btn.configure(state="disabled")
                
                # Инициализация клиента
                delay_min = self.config.get("boosty.delay_min", 3)
                delay_max = self.config.get("boosty.delay_max", 8)
                self.boosty_client = BoostyClient(self.logger, delay_min, delay_max)
                
                try:
                    self.boosty_client.start(headless=False)
                except BrowserNotInstalledError as e:
                    self.root.after(0, lambda: self._handle_browser_not_installed())
                    return
                
                # Авторизация через cookies
                self._update_status("Авторизация...")
                if not self.boosty_client.login_with_cookies(cookies_path):
                    # Если cookies не работают, открываем браузер для повторной авторизации
                    self.root.after(0, lambda: messagebox.showwarning(
                        "Ошибка авторизации",
                        "Cookies недействительны или истекли.\n"
                        "Используйте кнопку 'Открыть браузер' для повторной авторизации."
                    ))
                    self.boosty_client.stop()
                    return
                
                # Всегда используем "Sentinel" как username
                self.config.set("boosty.username", "Sentinel")
                
                # Публикация глав
                total = len(selected_chapters)
                success_count = 0
                error_count = 0
                
                for idx, chapter in enumerate(selected_chapters, 1):
                    try:
                        self._update_status(f"Публикация главы {idx}/{total}: {chapter.title}")
                        self.progress_bar.set(idx / total)
                        
                        # Получение настроек для этой главы
                        tier = publish_settings.get('tier')
                        price = publish_settings.get('price')
                        tags = publish_settings.get('tags')
                        
                        # Определение пути к изображению (приоритет: обложка главы, затем обложка книги)
                        cover_image_path = None
                        if chapter.cover_image_path and Path(chapter.cover_image_path).exists():
                            cover_image_path = chapter.cover_image_path
                        elif self.current_book and self.current_book.cover_image_path and Path(self.current_book.cover_image_path).exists():
                            cover_image_path = self.current_book.cover_image_path
                        
                        # Публикация
                        post_url = self.boosty_client.publish_post(
                            title=chapter.title,
                            content=chapter.content,
                            tier=tier,
                            price=price,
                            tags=tags,
                            cover_image_path=cover_image_path
                        )
                        
                        if post_url:
                            chapter.status = 'uploaded'
                            chapter.boosty_post_url = post_url
                            chapter.uploaded_at = datetime.now()
                            chapter.tier = tier
                            chapter.price = price
                            chapter.tags = ', '.join(tags) if tags else None
                            chapter.error_message = None
                            chapter.save()
                            success_count += 1
                            self.logger.info(f"Глава {chapter.title} успешно опубликована: {post_url}")
                        else:
                            chapter.status = 'error'
                            chapter.error_message = "Не удалось получить URL поста"
                            chapter.save()
                            error_count += 1
                            self.logger.warning(f"Не удалось опубликовать главу {chapter.title}")
                    
                    except Exception as e:
                        self.logger.error(f"Ошибка при публикации главы {chapter.title}: {e}", exc_info=True)
                        chapter.status = 'error'
                        chapter.error_message = str(e)
                        chapter.save()
                        error_count += 1
                
                # Обновление интерфейса
                self.root.after(0, lambda: self._load_book_data())
                self.root.after(0, lambda: self.progress_bar.set(0))
                self.root.after(0, lambda: self._update_status(
                    f"Публикация завершена. Успешно: {success_count}, Ошибок: {error_count}"
                ))
                self.root.after(0, lambda: messagebox.showinfo(
                    "Завершено",
                    f"Публикация завершена!\nУспешно: {success_count}\nОшибок: {error_count}"
                ))
                
                # Остановка браузера
                self.boosty_client.stop()
                self.boosty_client = None
                
            except Exception as e:
                self.logger.error(f"Ошибка публикации: {e}", exc_info=True)
                self.root.after(0, lambda: messagebox.showerror("Ошибка", f"Ошибка публикации:\n{str(e)}"))
                self.root.after(0, lambda: self._update_status("Ошибка публикации"))
                if self.boosty_client:
                    try:
                        self.boosty_client.stop()
                    except:
                        pass
                    self.boosty_client = None
            finally:
                self.root.after(0, lambda: self.publish_btn.configure(state="normal"))
                self.root.after(0, lambda: self.open_file_btn.configure(state="normal"))
                self.root.after(0, lambda: self.sync_btn.configure(state="normal"))
        
        threading.Thread(target=publish_thread, daemon=True).start()
    
    def _select_all_unuploaded(self):
        """Выбрать все незагруженные главы"""
        self.chapters_table.select_all_unuploaded()
    
    def _deselect_all(self):
        """Снять выделение со всех глав"""
        self.chapters_table.deselect_all()
    
    def _open_settings(self):
        """Открытие окна настроек"""
        settings_window = SettingsWindow(self.root, self.logger, self.config)
        settings_window.focus()
    
    def _open_scheduler(self):
        """Открытие окна планировщика публикаций"""
        try:
            # Инициализируем BotController если еще не инициализирован
            if not self.bot_controller:
                self.bot_controller = BotController(self.logger)
            
            # Открываем окно планировщика
            scheduler_window = SchedulerWindow(
                self.root,
                self.logger,
                on_schedule=self._on_schedule
            )
            scheduler_window.focus()
            
            # Загружаем уровни подписки (если авторизованы)
            if self.bot_controller.is_authorized:
                threading.Thread(
                    target=self._load_subscription_tiers,
                    args=(scheduler_window,),
                    daemon=True
                ).start()
            else:
                messagebox.showinfo(
                    "Информация",
                    "Для получения уровней подписки необходимо сначала авторизоваться.\n"
                    "Нажмите 'Открыть браузер' для входа в Boosty."
                )
        except Exception as e:
            self.logger.error(f"Ошибка открытия планировщика: {e}", exc_info=True)
            messagebox.showerror("Ошибка", f"Не удалось открыть планировщик:\n{str(e)}")
    
    def _load_subscription_tiers(self, scheduler_window):
        """Загрузка уровней подписки из аккаунта Boosty"""
        try:
            if not self.bot_controller or not self.bot_controller.is_authorized:
                return
            
            tiers = self.bot_controller.get_subscription_tiers()
            self.root.after(0, lambda: scheduler_window.set_subscription_tiers(tiers))
        except Exception as e:
            self.logger.error(f"Ошибка загрузки уровней подписки: {e}", exc_info=True)
    
    def _on_schedule(self, folder_path, start_date, interval_hours, tier, price, tags, preserve_formatting):
        """
        Callback для запуска планирования публикаций
        
        Args:
            folder_path: Путь к папке с главами
            start_date: Стартовая дата/время
            interval_hours: Интервал в часах
            tier: ID уровня подписки
            price: Цена отдельной покупки
            tags: Список тегов
            preserve_formatting: Сохранять форматирование
        """
        def run_scheduling():
            try:
                self.root.after(0, lambda: self._update_status("Инициализация браузера..."))
                
                # Инициализируем BotController если нужно
                if not self.bot_controller:
                    self.bot_controller = BotController(self.logger)
                
                # Проверяем авторизацию
                if not self.bot_controller.is_authorized:
                    self.root.after(0, lambda: self._update_status("Авторизация..."))
                    authorized = self.bot_controller.initialize_browser(force_login=False)
                    
                    if not authorized:
                        self.root.after(0, lambda: messagebox.showerror(
                            "Ошибка авторизации",
                            "Не удалось авторизоваться. Попробуйте:\n"
                            "1. Нажать 'Открыть браузер' и войти вручную\n"
                            "2. Или запустить программу с флагом --login"
                        ))
                        return
                
                self.root.after(0, lambda: self._update_status("Запуск планирования публикаций..."))
                
                # Запускаем планирование
                results = self.bot_controller.schedule_publications(
                    folder_path=folder_path,
                    start_date=start_date,
                    interval_hours=interval_hours,
                    tier=tier,
                    price=price,
                    tags=tags,
                    preserve_formatting=preserve_formatting
                )
                
                # Показываем результаты
                success_msg = (
                    f"Планирование завершено!\n\n"
                    f"Всего глав: {results['total']}\n"
                    f"Запланировано: {results['scheduled']}\n"
                    f"Ошибок: {results['failed']}"
                )
                
                if results['errors']:
                    error_details = "\n".join(results['errors'][:5])  # Первые 5 ошибок
                    if len(results['errors']) > 5:
                        error_details += f"\n... и еще {len(results['errors']) - 5} ошибок"
                    success_msg += f"\n\nОшибки:\n{error_details}"
                
                self.root.after(0, lambda: messagebox.showinfo("Результат планирования", success_msg))
                self.root.after(0, lambda: self._update_status("Планирование завершено"))
                
                # Закрываем браузер
                self.bot_controller.close()
                
            except Exception as e:
                self.logger.error(f"Ошибка планирования: {e}", exc_info=True)
                self.root.after(0, lambda: messagebox.showerror(
                    "Ошибка",
                    f"Ошибка при планировании публикаций:\n{str(e)}"
                ))
                self.root.after(0, lambda: self._update_status("Ошибка планирования"))
        
        # Запускаем в отдельном потоке
        threading.Thread(target=run_scheduling, daemon=True).start()
    
    def _force_login_on_startup(self):
        """Принудительный вход при запуске с флагом --login"""
        if messagebox.askyesno(
            "Авторизация",
            "Запущен режим принудительного входа (--login).\n\n"
            "Открыть браузер для авторизации в Boosty?"
        ):
            self._open_playwright_for_cookies(force_login=True)
    
    def _load_books_list(self):
        """Загрузка списка книг из базы данных"""
        try:
            self.books = list(Book.select().order_by(Book.created_at.desc()))
            book_names = [f"{book.name} ({len(book.chapters)} глав)" for book in self.books]
            book_names.insert(0, "Новая книга...")
            self.book_selector.configure(values=book_names)
            if not self.current_book and self.books:
                self.book_selector.set(book_names[1])
                self._on_book_selected(book_names[1])
        except Exception as e:
            self.logger.error(f"Ошибка загрузки списка книг: {e}", exc_info=True)
    
    def _on_book_selected(self, value: str):
        """Обработка выбора книги из списка"""
        if value == "Новая книга...":
            self.current_book = None
            self._load_book_data()
            return
        
        # Поиск книги по имени
        for book in self.books:
            book_name = f"{book.name} ({len(book.chapters)} глав)"
            if book_name == value:
                self.current_book = book
                self._load_book_data()
                self.cover_btn.configure(state="normal")
                break
    
    def _select_cover_image(self):
        """Выбор изображения для обложки книги или главы"""
        if not self.current_book:
            messagebox.showwarning("Предупреждение", "Сначала выберите или загрузите книгу")
            return
        
        file_path = filedialog.askopenfilename(
            title="Выберите изображение для обложки",
            filetypes=[
                ("Изображения", "*.jpg *.jpeg *.png *.gif *.bmp"),
                ("Все файлы", "*.*")
            ]
        )
        
        if not file_path:
            return
        
        try:
            # Копирование изображения в папку с данными книги
            import shutil
            import sys
            
            if getattr(sys, 'frozen', False):
                app_dir = Path(sys.executable).parent
            else:
                app_dir = Path(__file__).parent.parent
            
            covers_dir = app_dir / "data" / "covers"
            covers_dir.mkdir(exist_ok=True)
            
            # Имя файла обложки
            cover_filename = f"book_{self.current_book.id}_{Path(file_path).name}"
            cover_path = covers_dir / cover_filename
            
            # Копирование файла
            shutil.copy2(file_path, cover_path)
            
            # Сохранение пути в базе данных
            self.current_book.cover_image_path = str(cover_path)
            self.current_book.save()
            
            self.logger.info(f"Обложка сохранена: {cover_path}")
            messagebox.showinfo("Успех", f"Обложка сохранена для книги:\n{self.current_book.name}")
            
        except Exception as e:
            self.logger.error(f"Ошибка при сохранении обложки: {e}", exc_info=True)
            messagebox.showerror("Ошибка", f"Не удалось сохранить обложку:\n{str(e)}")
    
    def _update_status(self, message: str):
        """Обновление статусной строки"""
        self.status_label.configure(text=message)
        self.root.update()

