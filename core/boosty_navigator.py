"""
Навигатор для Boosty - правильное определение username и формирование URL
"""
import logging
import re
from typing import Optional
from playwright.sync_api import Page


class BoostyNavigator:
    """Навигатор для правильной работы с Boosty"""
    
    def __init__(self, page: Page, logger: logging.Logger):
        """
        Инициализация навигатора
        
        Args:
            page: Playwright Page объект
            logger: Логгер
        """
        self.page = page
        self.logger = logger
        self.base_url = "https://boosty.to"
        self.username: Optional[str] = None
    
    def get_username(self, force_refresh: bool = False) -> Optional[str]:
        """
        Получение username текущего пользователя
        
        Args:
            force_refresh: Принудительное обновление username
        
        Returns:
            Username или None
        """
        if self.username and not force_refresh:
            return self.username
        
        try:
            # Переход на главную страницу
            self.page.goto(f"{self.base_url}", wait_until="domcontentloaded", timeout=30000)
            self.page.wait_for_load_state("networkidle", timeout=30000)
            
            # Проверка на ошибки
            if self._check_for_errors():
                self.logger.error("Обнаружена ошибка на странице")
                return None
            
            # Метод 1: Из URL после авторизации (если уже на странице профиля)
            current_url = self.page.url
            username_from_url = self._extract_username_from_url(current_url)
            if username_from_url:
                self.username = username_from_url
                self.logger.info(f"Username извлечен из URL: {self.username}")
                return self.username
            
            # Метод 2: Поиск кнопки "Моя страница" или ссылки на профиль
            username_from_profile = self._find_username_from_profile_links()
            if username_from_profile:
                self.username = username_from_profile
                self.logger.info(f"Username найден через ссылки профиля: {self.username}")
                return self.username
            
            # Метод 3: Переход на страницу настроек/профиля
            username_from_settings = self._get_username_from_settings()
            if username_from_settings:
                self.username = username_from_settings
                self.logger.info(f"Username найден через настройки: {self.username}")
                return self.username
            
            # Метод 4: Попытка найти через меню пользователя
            username_from_menu = self._get_username_from_user_menu()
            if username_from_menu:
                self.username = username_from_menu
                self.logger.info(f"Username найден через меню пользователя: {self.username}")
                return self.username
            
            self.logger.warning("Не удалось определить username")
            return None
            
        except Exception as e:
            self.logger.error(f"Ошибка получения username: {e}", exc_info=True)
            return None
    
    def _extract_username_from_url(self, url: str) -> Optional[str]:
        """Извлечение username из URL"""
        # Исключаемые пути
        excluded_paths = {
            'login', 'register', 'post', 'create', 'search', 'discover', 
            'about', 'help', 'support', 'dashboard', 'settings', 
            'new-post', 'edit', 'api', 'static', 'assets', ''
        }
        
        # Паттерны для извлечения username
        patterns = [
            r'boosty\.to/([^/?#]+)',  # boosty.to/username
            r'/blog/([^/?#]+)',       # boosty.to/blog/username
            r'/profile/([^/?#]+)',    # boosty.to/profile/username
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url, re.IGNORECASE)
            if match:
                username = match.group(1).strip()
                # Исключаем системные пути
                if username and username.lower() not in excluded_paths:
                    # Проверяем что это не числовой ID
                    if not username.isdigit() and len(username) > 1:
                        return username
        
        return None
    
    def _find_username_from_profile_links(self) -> Optional[str]:
        """Поиск username через ссылки на профиль"""
        selectors = [
            'a[href*="/profile"]',
            'a[href*="/dashboard"]',
            'a[href*="/settings"]',
            'a[href*="/my"]',
            'a:has-text("Моя страница")',
            'a:has-text("Профиль")',
            '[data-username]',
            '[data-user]',
            '.user-name',
            '.profile-link',
        ]
        
        for selector in selectors:
            try:
                elements = self.page.query_selector_all(selector)
                for element in elements:
                    # Проверяем href
                    href = element.get_attribute('href') or ''
                    if href:
                        username = self._extract_username_from_url(href)
                        if username:
                            return username
                    
                    # Проверяем data-атрибуты
                    data_username = (
                        element.get_attribute('data-username') or 
                        element.get_attribute('data-user') or
                        element.get_attribute('data-slug')
                    )
                    if data_username:
                        return data_username.strip()
                    
                    # Проверяем текст (может содержать username)
                    text = element.inner_text()
                    if text and len(text) < 50:  # username обычно короткий
                        # Пробуем извлечь из текста
                        match = re.match(r'@?([a-zA-Z0-9_-]+)', text)
                        if match:
                            return match.group(1)
            except:
                continue
        
        return None
    
    def _get_username_from_settings(self) -> Optional[str]:
        """Получение username через страницу настроек"""
        try:
            # Переход на страницу настроек
            settings_url = f"{self.base_url}/dashboard/settings"
            self.page.goto(settings_url, wait_until="domcontentloaded", timeout=30000)
            self.page.wait_for_load_state("networkidle", timeout=30000)
            
            # Проверка на ошибки
            if self._check_for_errors():
                return None
            
            # Извлечение из URL
            username = self._extract_username_from_url(self.page.url)
            if username:
                return username
            
            # Поиск в DOM
            selectors = [
                'input[name="username"]',
                'input[name="slug"]',
                '[data-username]',
                '.username',
            ]
            
            for selector in selectors:
                try:
                    element = self.page.query_selector(selector)
                    if element:
                        value = element.get_attribute('value') or element.get_attribute('data-username')
                        if value:
                            return value.strip()
                except:
                    continue
                    
        except Exception as e:
            self.logger.debug(f"Ошибка получения username из настроек: {e}")
        
        return None
    
    def _get_username_from_user_menu(self) -> Optional[str]:
        """Получение username через меню пользователя"""
        try:
            # Поиск меню пользователя
            menu_selectors = [
                '[class*="user-menu"]',
                '[class*="profile-menu"]',
                'button[aria-label*="user"]',
                'button[aria-label*="profile"]',
            ]
            
            for selector in menu_selectors:
                try:
                    menu_button = self.page.query_selector(selector)
                    if menu_button:
                        menu_button.click()
                        self.page.wait_for_timeout(500)
                        
                        # Ищем ссылку на профиль в открывшемся меню
                        profile_link = self.page.query_selector('a[href*="/profile"], a[href*="/dashboard"]')
                        if profile_link:
                            href = profile_link.get_attribute('href') or ''
                            username = self._extract_username_from_url(href)
                            if username:
                                # Закрываем меню
                                self.page.keyboard.press('Escape')
                                return username
                except:
                    continue
                    
        except Exception as e:
            self.logger.debug(f"Ошибка получения username из меню: {e}")
        
        return None
    
    def _check_for_errors(self) -> bool:
        """
        Проверка страницы на наличие ошибок
        
        Returns:
            True если обнаружена ошибка
        """
        try:
            # Проверка URL на ошибки
            current_url = self.page.url.lower()
            if 'error' in current_url:
                self.logger.error(f"URL содержит 'error': {current_url}")
                return True
            
            # Проверка текста на странице
            page_text = self.page.inner_text('body').lower()
            error_texts = [
                'блог не найден',
                'blog not found',
                'страница не найдена',
                'page not found',
                '404',
                'ошибка',
            ]
            
            for error_text in error_texts:
                if error_text in page_text:
                    self.logger.error(f"На странице найден текст ошибки: '{error_text}'")
                    return True
            
            return False
            
        except Exception as e:
            self.logger.debug(f"Ошибка проверки на ошибки: {e}")
            return False
    
    def get_create_post_url(self) -> Optional[str]:
        """
        Получение правильного URL для создания поста
        
        Returns:
            URL для создания поста или None
        """
        username = self.get_username()
        if not username:
            self.logger.error("Не удалось определить username для создания поста")
            return None
        
        # Вариант 1: Через страницу блога с кнопкой "Написать"
        blog_url = f"{self.base_url}/{username}"
        
        try:
            self.page.goto(blog_url, wait_until="domcontentloaded", timeout=30000)
            self.page.wait_for_load_state("networkidle", timeout=30000)
            
            # Проверка на ошибки
            if self._check_for_errors():
                self.logger.error(f"Ошибка при переходе на страницу блога: {blog_url}")
                return None
            
            # Поиск кнопки "Написать" / "Create post" / "Новый пост"
            create_button_selectors = [
                'a[href*="/new-post"]',
                'a[href*="/post/create"]',
                'button:has-text("Написать")',
                'button:has-text("Create post")',
                'button:has-text("Новый пост")',
                'a:has-text("Написать")',
                'a:has-text("Create post")',
                '[data-action="create-post"]',
                '[class*="create-post"]',
                '[class*="new-post"]',
            ]
            
            for selector in create_button_selectors:
                try:
                    button = self.page.query_selector(selector)
                    if button:
                        # Если это ссылка - получаем href
                        if button.tag_name().lower() == 'a':
                            href = button.get_attribute('href') or ''
                            if href.startswith('/'):
                                return f"{self.base_url}{href}"
                            elif href.startswith('http'):
                                return href
                        
                        # Если это кнопка - кликаем и возвращаем текущий URL
                        button.click()
                        self.page.wait_for_load_state("networkidle", timeout=30000)
                        create_url = self.page.url
                        if '/new-post' in create_url or '/post/create' in create_url:
                            return create_url
                except:
                    continue
            
            # Вариант 2: Прямой URL (если кнопка не найдена)
            direct_url = f"{self.base_url}/{username}/new-post"
            self.logger.info(f"Кнопка 'Написать' не найдена, использую прямой URL: {direct_url}")
            return direct_url
            
        except Exception as e:
            self.logger.error(f"Ошибка получения URL создания поста: {e}", exc_info=True)
            # Fallback - прямой URL
            return f"{self.base_url}/{username}/new-post"
