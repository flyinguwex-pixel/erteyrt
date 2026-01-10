"""
Модуль для работы с Boosty через Playwright
"""
import logging
import time
import random
import json
from pathlib import Path
from typing import Optional, List, Dict
from playwright.sync_api import sync_playwright, Browser, Page, BrowserContext


class BrowserNotInstalledError(Exception):
    """Исключение для случая, когда браузеры Playwright не установлены"""
    pass

class BoostyClient:
    """Клиент для работы с Boosty"""
    
    def __init__(self, logger: logging.Logger, delay_min: int = 3, delay_max: int = 8):
        """
        Инициализация клиента
        
        Args:
            logger: Логгер
            delay_min: Минимальная задержка между запросами (секунды)
            delay_max: Максимальная задержка между запросами (секунды)
        """
        self.logger = logger
        self.delay_min = delay_min
        self.delay_max = delay_max
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.base_url = "https://boosty.to"
        
        # Настройка пути к браузерам для работы с exe
        self._setup_browser_path()
    
    def _setup_browser_path(self):
        """Настройка пути к браузерам Playwright для работы с exe"""
        import os
        import platform
        
        # Определяем системную директорию браузеров
        if platform.system() == "Windows":
            browser_dir = Path.home() / "AppData" / "Local" / "ms-playwright"
        else:
            browser_dir = Path.home() / ".cache" / "ms-playwright"
        
        # Устанавливаем переменную окружения для Playwright
        # чтобы он использовал системную директорию браузеров вместо временной директории exe
        if browser_dir.exists():
            os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(browser_dir)
            self.logger.info(f"Установлен путь к браузерам: {browser_dir}")
        else:
            self.logger.warning(f"Директория браузеров не найдена: {browser_dir}")
    
    def start(self, headless: bool = False):
        """Запуск браузера"""
        try:
            # Настройка пути к браузерам для работы с exe
            # ВАЖНО: Должно быть ДО запуска sync_playwright()
            import os
            import platform
            from pathlib import Path  # Импорт Path для использования
            
            # Определяем системную директорию браузеров
            if platform.system() == "Windows":
                browser_dir = Path.home() / "AppData" / "Local" / "ms-playwright"
            else:
                browser_dir = Path.home() / ".cache" / "ms-playwright"
            
            # Устанавливаем переменную окружения для Playwright
            # чтобы он использовал системную директорию браузеров вместо временной директории exe
            if browser_dir.exists():
                os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(browser_dir)
                self.logger.info(f"Установлен PLAYWRIGHT_BROWSERS_PATH: {browser_dir}")
            else:
                self.logger.warning(f"Директория браузеров не найдена: {browser_dir}")
            
            # Запускаем Playwright напрямую (без отдельного потока)
            # Это решает проблему с "cannot switch to a different thread"
            self.playwright = sync_playwright().start()
            self.browser = self.playwright.chromium.launch(
                headless=headless,
                args=[
                    '--disable-dev-shm-usage',
                    '--disable-blink-features=AutomationControlled',
                    '--disable-infobars',  # Отключает информационные панели
                    '--disable-web-security',  # Отключает проверку безопасности для авторизации
                    '--disable-features=IsolateOrigins,site-per-process',  # Упрощает работу с iframe
                    '--ignore-certificate-errors',  # Игнорирует ошибки сертификатов
                    '--ignore-ssl-errors',  # Игнорирует SSL ошибки
                ]
            )
            self.context = self.browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                java_script_enabled=True,
                ignore_https_errors=True,  # Игнорировать ошибки HTTPS
            )
            self.page = self.context.new_page()
            
            # Отключаем сообщения отладчика
            self.page.add_init_script("""
                // Отключаем сообщения отладчика
                if (window.console) {
                    const originalDebug = console.debug;
                    console.debug = function() {};
                }
            """)
            
            self.logger.info("Браузер запущен")
                
        except BrowserNotInstalledError:
            raise
        except Exception as e:
            error_msg = str(e)
            self.logger.error(f"Ошибка запуска браузера: {error_msg}", exc_info=True)
            
            # Проверка на отсутствие браузеров Playwright
            if ("Executable doesn't exist" in error_msg or 
                "playwright install" in error_msg.lower() or
                "executable" in error_msg.lower() and "not found" in error_msg.lower()):
                # Дополнительная проверка через файловую систему
                from pathlib import Path
                import platform
                if platform.system() == "Windows":
                    playwright_dir = Path.home() / "AppData" / "Local" / "ms-playwright"
                else:
                    playwright_dir = Path.home() / ".cache" / "ms-playwright"
                
                chromium_dirs = list(playwright_dir.glob("chromium-*")) if playwright_dir.exists() else []
                if not chromium_dirs:
                    self.logger.warning(f"Браузеры не найдены в {playwright_dir}")
                    raise BrowserNotInstalledError(
                        "Браузеры Playwright не установлены.\n\n"
                        "Для работы приложения необходимо установить браузеры Playwright.\n\n"
                        "Выполните команду:\n"
                        "playwright install chromium\n\n"
                        "Или запустите установку через меню приложения."
                    )
                else:
                    # Браузеры найдены, но не запускаются - возможно другая проблема
                    self.logger.warning(f"Браузеры найдены в {playwright_dir}, но не запускаются. Ошибка: {error_msg}")
                    raise BrowserNotInstalledError(
                        f"Браузеры найдены, но не запускаются.\n\n"
                        f"Ошибка: {error_msg}\n\n"
                        f"Попробуйте переустановить браузеры:\n"
                        f"playwright install --force chromium"
                    )
            
            # Проверка на asyncio ошибку
            if "asyncio" in error_msg.lower() or "Async API" in error_msg or "asyncio loop" in error_msg.lower():
                raise Exception(
                    "Конфликт с asyncio обнаружен.\n\n"
                    "Попробуйте перезапустить приложение.\n"
                    "Если ошибка повторяется, это может быть связано\n"
                    "с конфликтом между Playwright и asyncio."
                )
            
            raise
    
    def stop(self):
        """Остановка браузера"""
        try:
            if self.page:
                try:
                    self.page.close()
                except:
                    pass
                self.page = None
            if self.context:
                try:
                    self.context.close()
                except:
                    pass
                self.context = None
            if self.browser:
                try:
                    self.browser.close()
                except:
                    pass
                self.browser = None
            if self.playwright:
                try:
                    self.playwright.stop()
                except:
                    pass
                self.playwright = None
            self.logger.info("Браузер остановлен")
        except Exception as e:
            self.logger.error(f"Ошибка остановки браузера: {e}", exc_info=True)
    
    def login_with_cookies(self, cookies_path: str) -> bool:
        """
        Авторизация через cookies
        
        Args:
            cookies_path: Путь к файлу с cookies
        
        Returns:
            True если авторизация успешна
        """
        try:
            self.logger.info(f"Загрузка cookies из {cookies_path}")
            
            if not Path(cookies_path).exists():
                self.logger.error(f"Файл cookies не найден: {cookies_path}")
                return False
            
            # Загрузка cookies из JSON файла
            with open(cookies_path, 'r', encoding='utf-8') as f:
                cookies = json.load(f)
            
            # Добавление cookies в контекст браузера
            if self.context:
                self.context.add_cookies(cookies)
                self.logger.info(f"Загружено {len(cookies)} cookies")
                
                # Проверка авторизации - переход на главную страницу
                self.page.goto(f"{self.base_url}", wait_until="domcontentloaded", timeout=30000)
                self.page.wait_for_load_state("networkidle", timeout=30000)
                
                # Проверка наличия кнопки входа или профиля
                try:
                    # Если есть кнопка профиля или нет кнопки входа - значит авторизованы
                    # Используем wait_for_selector с таймаутом вместо query_selector
                    profile_button = self.page.wait_for_selector('a[href*="/profile"], a[href*="/settings"]', timeout=5000, state="attached")
                    login_button = self.page.wait_for_selector('a[href*="/login"]', timeout=3000, state="attached")
                    
                    if profile_button or not login_button:
                        self.logger.info("Авторизация успешна")
                        return True
                    else:
                        self.logger.warning("Cookies недействительны или истекли")
                        return False
                except Exception as e:
                    self.logger.warning(f"Не удалось проверить авторизацию: {e}")
                    return True  # Предполагаем успех, если не удалось проверить
            
            return False
        except Exception as e:
            self.logger.error(f"Ошибка авторизации: {e}", exc_info=True)
            return False
    
    def save_cookies(self, cookies_path: str) -> bool:
        """
        Сохранение cookies в файл
        
        Args:
            cookies_path: Путь для сохранения cookies
        
        Returns:
            True если сохранение успешно
        """
        try:
            if not self.context:
                return False
            
            cookies = self.context.cookies()
            
            # Создание директории если нужно
            Path(cookies_path).parent.mkdir(parents=True, exist_ok=True)
            
            # Сохранение в JSON
            with open(cookies_path, 'w', encoding='utf-8') as f:
                json.dump(cookies, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Сохранено {len(cookies)} cookies в {cookies_path}")
            return True
        except Exception as e:
            self.logger.error(f"Ошибка сохранения cookies: {e}", exc_info=True)
            return False
    
    def get_current_username(self) -> Optional[str]:
        """
        Получение текущего username из браузера
        
        Returns:
            Username или None
        """
        try:
            current_url = self.page.url
            
            # Извлечение username из URL (boosty.to/username)
            if 'boosty.to/' in current_url:
                parts = current_url.split('boosty.to/')
                if len(parts) > 1:
                    path_parts = parts[1].split('/')
                    excluded = ['login', 'register', 'post', 'search', 'discover', 'about', 'help', 'support', '']
                    if path_parts[0] and path_parts[0] not in excluded:
                        self.logger.info(f"Username извлечен из URL: {path_parts[0]}")
                        return path_parts[0]
            
            # Попытка найти на странице
            try:
                # Поиск ссылки на профиль (различные варианты)
                profile_selectors = [
                    'a[href*="/profile"]',
                    'a[href^="/"][href*="/settings"]',
                    'a[href^="/"][href*="/dashboard"]',
                    '[data-username]',
                    '[data-user]',
                    'a[class*="profile"]',
                    'a[class*="user"]',
                ]
                
                for selector in profile_selectors:
                    try:
                        profile_element = self.page.query_selector(selector)
                        if profile_element:
                            # Попытка извлечь из href
                            href = profile_element.get_attribute('href')
                            if href:
                                # Извлечение username из href
                                if href.startswith('/'):
                                    parts = href.strip('/').split('/')
                                    excluded = ['login', 'register', 'post', 'search', 'discover', 'about', 'help', 'support', '']
                                    if parts[0] and parts[0] not in excluded:
                                        self.logger.info(f"Username извлечен из href: {parts[0]}")
                                        return parts[0]
                                elif 'boosty.to/' in href:
                                    parts = href.split('boosty.to/')
                                    if len(parts) > 1:
                                        path_parts = parts[1].split('/')
                                        excluded = ['login', 'register', 'post', 'search', 'discover', 'about', 'help', 'support', '']
                                        if path_parts[0] and path_parts[0] not in excluded:
                                            self.logger.info(f"Username извлечен из полного href: {path_parts[0]}")
                                            return path_parts[0]
                            
                            # Попытка извлечь из data-атрибутов
                            data_username = profile_element.get_attribute('data-username') or profile_element.get_attribute('data-user')
                            if data_username:
                                self.logger.info(f"Username извлечен из data-атрибута: {data_username}")
                                return data_username
                    except:
                        continue
                
                # Попытка найти через переход на страницу профиля
                try:
                    # Ищем любую ссылку, которая ведет на профиль (не служебные страницы)
                    all_links = self.page.query_selector_all('a[href^="/"]')
                    for link in all_links[:20]:  # Проверяем первые 20 ссылок
                        try:
                            href = link.get_attribute('href')
                            if href:
                                parts = href.strip('/').split('/')
                                excluded = ['login', 'register', 'post', 'search', 'discover', 'about', 'help', 'support', '', 'settings', 'dashboard', 'profile']
                                if parts[0] and parts[0] not in excluded and len(parts[0]) > 2:
                                    # Это может быть username
                                    self.logger.info(f"Возможный username найден в ссылке: {parts[0]}")
                                    return parts[0]
                        except:
                            continue
                except:
                    pass
            except Exception as e:
                self.logger.debug(f"Ошибка при поиске username: {e}")
            
            return None
        except Exception as e:
            self.logger.error(f"Ошибка получения username: {e}", exc_info=True)
            return None
    
    def sync_posts(self, username: Optional[str] = None) -> List[Dict]:
        """
        Синхронизация постов с аккаунта
        
        Args:
            username: Имя пользователя Boosty (если None, попытается определить автоматически)
        
        Returns:
            Список постов с информацией о заголовках
        """
        try:
            # Если username не указан, пытаемся определить автоматически
            if not username:
                username = self.get_current_username()
                if not username:
                    # Переход на главную страницу для определения username
                    self.page.goto(f"{self.base_url}", wait_until="domcontentloaded", timeout=30000)
                    self.page.wait_for_load_state("networkidle", timeout=30000)
                    username = self.get_current_username()
            
            if not username:
                self.logger.warning("Не удалось определить username")
                return []
            
            self.logger.info(f"Синхронизация постов для {username}")
            url = f"{self.base_url}/{username}"
            self.page.goto(url, wait_until="domcontentloaded", timeout=30000)
            self.page.wait_for_load_state("networkidle", timeout=30000)
            
            posts = []
            
            # Прокрутка страницы для загрузки всех постов (с правильными ожиданиями)
            last_height = self.page.evaluate("document.body.scrollHeight")
            scroll_attempts = 0
            max_scrolls = 5
            
            while scroll_attempts < max_scrolls:
                # Прокрутка вниз
                self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                # Ожидание загрузки контента после прокрутки
                self.page.wait_for_load_state("networkidle", timeout=5000)
                self.page.wait_for_timeout(500)  # Дополнительное ожидание для динамического контента
                
                # Проверка новой высоты
                new_height = self.page.evaluate("document.body.scrollHeight")
                if new_height == last_height:
                    break
                last_height = new_height
                scroll_attempts += 1
            
            # Поиск постов на странице
            # Boosty использует различные селекторы, попробуем несколько вариантов
            post_selectors = [
                'article',
                '[class*="post"]',
                '[class*="Post"]',
                'div[class*="content"]',
            ]
            
            for selector in post_selectors:
                try:
                    post_elements = self.page.query_selector_all(selector)
                    if post_elements:
                        self.logger.info(f"Найдено элементов с селектором {selector}: {len(post_elements)}")
                        break
                except:
                    continue
            
            # Извлечение информации о постах
            try:
                # Попытка найти заголовки постов
                title_elements = self.page.query_selector_all('h1, h2, h3, [class*="title"], [class*="Title"]')
                
                for idx, element in enumerate(title_elements[:50]):  # Ограничение до 50 постов
                    try:
                        title = element.inner_text().strip()
                        if title and len(title) > 3:  # Фильтр слишком коротких заголовков
                            # Попытка найти ссылку на пост
                            link_element = element.query_selector('a')
                            post_url = None
                            if link_element:
                                href = link_element.get_attribute('href')
                                if href:
                                    post_url = href if href.startswith('http') else f"{self.base_url}{href}"
                            
                            posts.append({
                                'title': title,
                                'url': post_url,
                                'index': idx + 1
                            })
                    except Exception as e:
                        self.logger.debug(f"Ошибка при обработке элемента поста: {e}")
                        continue
            except Exception as e:
                self.logger.warning(f"Ошибка при парсинге постов: {e}")
            
            # Если не нашли через заголовки, попробуем через ссылки
            if not posts:
                try:
                    links = self.page.query_selector_all('a[href*="/post/"]')
                    for link in links[:50]:
                        try:
                            href = link.get_attribute('href')
                            title = link.inner_text().strip()
                            if title and len(title) > 3:
                                post_url = href if href.startswith('http') else f"{self.base_url}{href}"
                                posts.append({
                                    'title': title,
                                    'url': post_url,
                                    'index': len(posts) + 1
                                })
                        except:
                            continue
                except Exception as e:
                    self.logger.warning(f"Ошибка при поиске постов через ссылки: {e}")
            
            self.logger.info(f"Найдено постов: {len(posts)}")
            return posts
        except Exception as e:
            self.logger.error(f"Ошибка синхронизации: {e}", exc_info=True)
            return []
    
    def auto_login(self, email: str, password: str) -> bool:
        """
        Автоматический вход на Boosty с использованием email и пароля
        
        Args:
            email: Email/логин
            password: Пароль
        
        Returns:
            True если вход успешен
        """
        try:
            self.logger.info(f"Попытка автоматического входа для: {email}")
            
            # Переход на страницу входа
            login_url = f"{self.base_url}/login"
            self.page.goto(login_url, wait_until="domcontentloaded", timeout=30000)
            self.page.wait_for_load_state("networkidle", timeout=30000)
            
            # Поиск и заполнение поля email (используем wait_for_selector для стабильности)
            email_selectors = [
                'input[name="email"]',
                'input[type="email"]',
                'input[placeholder*="email" i]',
                'input[placeholder*="Email" i]',
                'input[placeholder*="логин" i]',
                'input[placeholder*="Логин" i]',
                'input[id*="email" i]',
                'input[id*="login" i]',
            ]
            
            email_filled = False
            for selector in email_selectors:
                try:
                    email_field = self.page.wait_for_selector(selector, timeout=5000, state="visible")
                    if email_field:
                        email_field.fill(email)
                        email_filled = True
                        self.logger.info("Email заполнен")
                        # Небольшая задержка для обработки ввода
                        self.page.wait_for_timeout(300)
                        break
                except:
                    continue
            
            if not email_filled:
                self.logger.warning("Не удалось найти поле для email")
                return False
            
            # Поиск и заполнение поля пароля
            password_selectors = [
                'input[name="password"]',
                'input[type="password"]',
                'input[placeholder*="пароль" i]',
                'input[placeholder*="Пароль" i]',
                'input[id*="password" i]',
            ]
            
            password_filled = False
            for selector in password_selectors:
                try:
                    password_field = self.page.wait_for_selector(selector, timeout=5000, state="visible")
                    if password_field:
                        password_field.fill(password)
                        password_filled = True
                        self.logger.info("Пароль заполнен")
                        self.page.wait_for_timeout(300)
                        break
                except:
                    continue
            
            if not password_filled:
                self.logger.warning("Не удалось найти поле для пароля")
                return False
            
            # Поиск и нажатие кнопки входа (используем XPath для стабильности)
            login_button_selectors = [
                'button[type="submit"]',
                'xpath=//button[contains(., "Войти")]',
                'xpath=//button[contains(., "Login")]',
                'xpath=//button[contains(., "Вход")]',
                'input[type="submit"]',
                'button[data-testid*="login"]',
                'button[data-testid*="submit"]',
            ]
            
            login_clicked = False
            for selector in login_button_selectors:
                try:
                    login_button = self.page.wait_for_selector(selector, timeout=5000, state="visible")
                    if login_button and login_button.is_visible():
                        login_button.click()
                        login_clicked = True
                        self.logger.info("Кнопка входа нажата")
                        # Ожидание перехода после входа
                        self.page.wait_for_load_state("networkidle", timeout=30000)
                        break
                except:
                    continue
            
            if not login_clicked:
                self.logger.warning("Не удалось найти кнопку входа")
                return False
            
            # Проверка успешности входа - ожидаем изменение URL или появление элементов профиля
            try:
                # Ждем либо изменения URL, либо появления элементов профиля
                self.page.wait_for_function(
                    "() => !window.location.href.includes('/login') || document.querySelector('a[href*=\"/profile\"], a[href*=\"/settings\"]')",
                    timeout=10000
                )
            except:
                pass  # Игнорируем таймаут, проверим вручную
            
            current_url = self.page.url
            
            # Если URL изменился и не содержит /login - возможно вход успешен
            if '/login' not in current_url:
                self.logger.info("Автоматический вход выполнен успешно")
                return True
            
            # Дополнительная проверка - наличие элементов профиля
            try:
                profile_element = self.page.wait_for_selector('a[href*="/profile"], a[href*="/settings"]', timeout=3000, state="attached")
                if profile_element:
                    self.logger.info("Автоматический вход выполнен успешно (найден элемент профиля)")
                    return True
            except:
                pass
            
            self.logger.warning("Автоматический вход не удался")
            return False
            
        except Exception as e:
            self.logger.error(f"Ошибка автоматического входа: {e}", exc_info=True)
            return False
    
    def publish_post(self, title: str, content: str, tier: Optional[str] = None, 
                     price: Optional[float] = None, tags: Optional[List[str]] = None,
                     cover_image_path: Optional[str] = None) -> Optional[str]:
        """
        Публикация поста
        
        Args:
            title: Заголовок поста
            content: Содержимое поста
            tier: Уровень подписки
            price: Цена отдельной покупки
            tags: Список тегов
        
        Returns:
            URL опубликованного поста или None
        """
        try:
            self.logger.info(f"Публикация поста: {title}")
            
            # Переход на страницу создания поста
            create_url = f"{self.base_url}/post/create"
            self.page.goto(create_url, wait_until="domcontentloaded", timeout=30000)
            self.page.wait_for_load_state("networkidle", timeout=30000)
            
            # Поиск и заполнение поля заголовка (используем wait_for_selector)
            title_selectors = [
                'input[name="title"]',
                'input[placeholder*="заголовок" i]',
                'input[placeholder*="Заголовок" i]',
                'textarea[name="title"]',
                '[contenteditable="true"][data-placeholder*="заголовок" i]',
            ]
            
            title_filled = False
            for selector in title_selectors:
                try:
                    title_field = self.page.wait_for_selector(selector, timeout=5000, state="visible")
                    if title_field:
                        title_field.fill(title)
                        title_filled = True
                        self.logger.info("Заголовок заполнен")
                        self.page.wait_for_timeout(300)
                        break
                except:
                    continue
            
            if not title_filled:
                # Попытка найти через поиск по тексту
                try:
                    title_field = self.page.wait_for_selector('input[type="text"], textarea', timeout=3000, state="visible")
                    if title_field:
                        title_field.fill(title)
                        title_filled = True
                except:
                    pass
            
            # Небольшая задержка для обработки ввода
            if title_filled:
                self.page.wait_for_timeout(300)
            
            # Поиск и заполнение поля содержимого (используем wait_for_selector)
            content_selectors = [
                'textarea[name="content"]',
                'textarea[name="text"]',
                'div[contenteditable="true"]',
                '[contenteditable="true"][data-placeholder*="текст" i]',
                'textarea[placeholder*="текст" i]',
            ]
            
            content_filled = False
            for selector in content_selectors:
                try:
                    content_field = self.page.wait_for_selector(selector, timeout=5000, state="visible")
                    if content_field:
                        if content_field.tag_name().lower() in ['textarea', 'input']:
                            content_field.fill(content)
                        else:
                            # Для contenteditable div
                            content_field.click()
                            self.page.wait_for_timeout(200)
                            # Экранирование для JavaScript
                            escaped_content = content.replace('\\', '\\\\').replace('`', '\\`').replace('$', '\\$')
                            content_field.evaluate(f'element.innerText = `{escaped_content}`')
                        content_filled = True
                        self.logger.info("Содержимое заполнено")
                        self.page.wait_for_timeout(300)
                        break
                except Exception as e:
                    self.logger.debug(f"Ошибка при заполнении содержимого: {e}")
                    continue
            
            # Загрузка изображения обложки (если указано)
            if cover_image_path and Path(cover_image_path).exists():
                try:
                    self.logger.info(f"Загрузка обложки: {cover_image_path}")
                    # Поиск кнопки загрузки изображения
                    image_selectors = [
                        'input[type="file"][accept*="image"]',
                        'input[type="file"]',
                        'button[aria-label*="изображение"]',
                        'button[aria-label*="обложка"]',
                        '[data-testid*="image"]',
                        'button:has-text("Загрузить изображение")',
                        'button:has-text("Добавить изображение")',
                    ]
                    
                    image_uploaded = False
                    for selector in image_selectors:
                        try:
                            if selector.startswith('input[type="file"]'):
                                # Для input[type="file"]
                                file_input = self.page.wait_for_selector(selector, timeout=5000, state="attached")
                                if file_input:
                                    file_input.set_input_files(cover_image_path)
                                    image_uploaded = True
                                    self.logger.info("Изображение загружено через input[type='file']")
                                    # Ожидание загрузки изображения
                                    self.page.wait_for_load_state("networkidle", timeout=10000)
                                    break
                            else:
                                # Для кнопок
                                image_button = self.page.wait_for_selector(selector, timeout=5000, state="visible")
                                if image_button:
                                    image_button.click()
                                    self.page.wait_for_timeout(500)
                                    # После клика может появиться input[type="file"]
                                    file_input = self.page.wait_for_selector('input[type="file"]', timeout=5000, state="attached")
                                    if file_input:
                                        file_input.set_input_files(cover_image_path)
                                        image_uploaded = True
                                        self.logger.info("Изображение загружено через кнопку")
                                        # Ожидание загрузки изображения
                                        self.page.wait_for_load_state("networkidle", timeout=10000)
                                        break
                        except Exception as e:
                            self.logger.debug(f"Ошибка при загрузке изображения через {selector}: {e}")
                            continue
                    
                    if not image_uploaded:
                        self.logger.warning("Не удалось найти элемент для загрузки изображения")
                except Exception as e:
                    self.logger.warning(f"Ошибка при загрузке изображения: {e}")
                    # Продолжаем публикацию даже если изображение не загрузилось
            
            # Небольшая задержка перед настройкой параметров
            if content_filled:
                self.page.wait_for_timeout(300)
            
            # Настройка tier (уровня подписки)
            if tier:
                try:
                    tier_selectors = [
                        f'select[name*="tier"] option[value="{tier}"]',
                        f'[data-tier="{tier}"]',
                        f'button[data-value="{tier}"]',
                    ]
                    for selector in tier_selectors:
                        tier_element = self.page.query_selector(selector)
                        if tier_element:
                            tier_element.click()
                            self.logger.info(f"Tier установлен: {tier}")
                            break
                except Exception as e:
                    self.logger.warning(f"Не удалось установить tier: {e}")
            
            # Настройка цены
            if price:
                try:
                    price_selectors = [
                        'input[name*="price"]',
                        'input[type="number"]',
                    ]
                    for selector in price_selectors:
                        price_field = self.page.query_selector(selector)
                        if price_field:
                            price_field.fill(str(price))
                            self.logger.info(f"Цена установлена: {price}")
                            break
                except Exception as e:
                    self.logger.warning(f"Не удалось установить цену: {e}")
            
            # Добавление тегов
            if tags:
                try:
                    tag_input = self.page.query_selector('input[placeholder*="тег"], input[name*="tag"]')
                    if tag_input:
                        for tag in tags:
                            tag_input.fill(tag)
                            tag_input.press('Enter')
                            self.page.wait_for_timeout(300)  # Ожидание добавления тега
                        self.logger.info(f"Теги добавлены: {', '.join(tags)}")
                except Exception as e:
                    self.logger.warning(f"Не удалось добавить теги: {e}")
            
            # Ожидание готовности формы
            self.page.wait_for_timeout(500)
            
            # Поиск и нажатие кнопки публикации (используем стабильные селекторы и XPath)
            publish_selectors = [
                'button[type="submit"]',
                'xpath=//button[contains(., "Опубликовать")]',
                'xpath=//button[contains(., "Publish")]',
                'xpath=//button[contains(., "Создать")]',
                'button[data-testid*="publish"]',
                'button[data-testid*="submit"]',
                'button[aria-label*="опубликовать" i]',
                'button[aria-label*="publish" i]',
                'input[type="submit"][value*="Опубликовать" i]',
                'input[type="submit"][value*="Publish" i]',
            ]
            
            published = False
            for selector in publish_selectors:
                try:
                    # Используем wait_for_selector для стабильности
                    publish_button = self.page.wait_for_selector(selector, timeout=5000, state="visible")
                    if publish_button and publish_button.is_visible():
                        publish_button.click()
                        published = True
                        self.logger.info(f"Кнопка публикации нажата (селектор: {selector})")
                        # Ожидание публикации - ждем изменения URL или появления сообщения об успехе
                        try:
                            self.page.wait_for_function(
                                "() => window.location.href.includes('/post/') || document.querySelector('[class*=\"success\"], [class*=\"success\"]')",
                                timeout=15000
                            )
                        except:
                            # Если функция не сработала, ждем networkidle
                            self.page.wait_for_load_state("networkidle", timeout=15000)
                        break
                except Exception as e:
                    self.logger.debug(f"Ошибка при поиске кнопки через {selector}: {e}")
                    continue
            
            # Если не нашли через селекторы, пробуем найти по тексту через XPath
            if not published:
                try:
                    xpath_selectors = [
                        'xpath=//button[contains(translate(text(), "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ", "абвгдеёжзийклмнопрстуфхцчшщъыьэюя"), "опубликовать")]',
                        'xpath=//button[contains(translate(text(), "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ", "абвгдеёжзийклмнопрстуфхцчшщъыьэюя"), "создать")]',
                        'xpath=//input[@type="submit" and contains(translate(@value, "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ", "абвгдеёжзийклмнопрстуфхцчшщъыьэюя"), "опубликовать")]',
                    ]
                    for selector in xpath_selectors:
                        try:
                            button = self.page.wait_for_selector(selector, timeout=3000, state="visible")
                            if button and button.is_visible():
                                button.click()
                                published = True
                                self.logger.info("Кнопка публикации найдена по тексту и нажата")
                                self.page.wait_for_load_state("networkidle", timeout=15000)
                                break
                        except:
                            continue
                except Exception as e:
                    self.logger.debug(f"Ошибка при поиске кнопки по тексту: {e}")
            
            if not published:
                self.logger.warning("Кнопка публикации не найдена")
                # Сохраняем скриншот для отладки
                try:
                    screenshot_path = Path("data") / "debug_publish_page.png"
                    screenshot_path.parent.mkdir(exist_ok=True)
                    self.page.screenshot(path=str(screenshot_path))
                    self.logger.info(f"Скриншот страницы сохранен: {screenshot_path}")
                except:
                    pass
                return None
            
            # Получение URL опубликованного поста
            current_url = self.page.url
            if '/post/' in current_url:
                post_url = current_url
                self.logger.info(f"Пост опубликован: {post_url}")
                
                # Случайная задержка перед следующей публикацией
                delay = random.uniform(self.delay_min, self.delay_max)
                self.logger.info(f"Задержка перед следующей публикацией: {delay:.2f} сек")
                time.sleep(delay)
                
                return post_url
            else:
                self.logger.warning("Не удалось определить URL поста")
                return None
            
        except Exception as e:
            self.logger.error(f"Ошибка публикации поста: {e}", exc_info=True)
            return None
    
    def _random_delay(self):
        """Случайная задержка между действиями"""
        delay = random.uniform(self.delay_min, self.delay_max)
        time.sleep(delay)

