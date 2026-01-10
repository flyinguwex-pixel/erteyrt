"""
Менеджер авторизации с сохранением Chrome профиля
Поддерживает сохранение user-data-dir для постоянной авторизации через Google
"""
import logging
import sys
from pathlib import Path
from typing import Optional
from playwright.sync_api import sync_playwright, Browser, BrowserContext


class AuthManager:
    """Менеджер авторизации с сохранением профиля Chrome"""
    
    def __init__(self, logger: logging.Logger):
        """
        Инициализация менеджера авторизации
        
        Args:
            logger: Логгер
        """
        self.logger = logger
        
        # Определение пути к профилю Chrome
        if getattr(sys, 'frozen', False):
            # Если запущено как EXE
            base_dir = Path(sys.executable).parent
        else:
            # Если запущено как скрипт
            base_dir = Path(__file__).parent.parent
        
        self.profile_dir = base_dir / "chrome_profile"
        self.profile_dir.mkdir(exist_ok=True)
        
        self.logger.info(f"Директория профиля Chrome: {self.profile_dir}")
    
    def get_chrome_profile_path(self) -> Path:
        """
        Получение пути к профилю Chrome
        
        Returns:
            Путь к директории профиля
        """
        return self.profile_dir
    
    def is_profile_exists(self) -> bool:
        """
        Проверка существования профиля
        
        Returns:
            True если профиль существует и содержит данные
        """
        if not self.profile_dir.exists():
            return False
        
        # Проверяем наличие ключевых файлов профиля
        profile_files = [
            self.profile_dir / "Default" / "Cookies",
            self.profile_dir / "Default" / "Preferences",
            self.profile_dir / "Local State",
        ]
        
        return any(f.exists() for f in profile_files)
    
    def create_browser_context_with_profile(self, playwright, headless: bool = False) -> BrowserContext:
        """
        Создание контекста с сохраненным профилем
        
        Args:
            playwright: Экземпляр Playwright
            headless: Запуск в headless режиме
        
        Returns:
            BrowserContext (launch_persistent_context возвращает только контекст)
        """
        import os
        import platform
        
        # Настройка пути к браузерам
        if platform.system() == "Windows":
            browser_dir = Path.home() / "AppData" / "Local" / "ms-playwright"
        else:
            browser_dir = Path.home() / ".cache" / "ms-playwright"
        
        if browser_dir.exists():
            os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(browser_dir)
        
        # Запуск браузера с сохранением профиля
        # user_data_dir - путь к папке профиля Chrome
        browser = playwright.chromium.launch_persistent_context(
            user_data_dir=str(self.profile_dir),
            headless=headless,
            args=[
                '--disable-dev-shm-usage',
                '--disable-blink-features=AutomationControlled',
                '--disable-infobars',
                '--disable-web-security',
                '--disable-features=IsolateOrigins,site-per-process',
                '--ignore-certificate-errors',
                '--ignore-ssl-errors',
                # Анти-детект флаги
                '--disable-automation',
                '--disable-blink-features=AutomationControlled',
                '--exclude-switches=enable-automation',
                '--disable-extensions-file-access-check',
                '--disable-extensions-http-throttling',
            ],
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            java_script_enabled=True,
            ignore_https_errors=True,
        )
        
        # launch_persistent_context возвращает BrowserContext напрямую
        context = browser
        
        # Отключаем webdriver флаги в контексте
        context.add_init_script("""
            // Переопределяем navigator.webdriver
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            
            // Удаляем флаг автоматизации
            window.chrome = window.chrome || {};
            window.chrome.runtime = window.chrome.runtime || {};
        """)
        
        self.logger.info(f"Браузер запущен с профилем: {self.profile_dir}")
        
        return context
    
    def ensure_authorized(self, playwright, force_login: bool = False) -> Optional[BrowserContext]:
        """
        Обеспечение авторизации в Boosty
        
        Args:
            playwright: Экземпляр Playwright
            force_login: Принудительный вход (открыть браузер для ручного входа)
        
        Returns:
            BrowserContext если авторизация успешна, None если нужен вход
        """
        if force_login or not self.is_profile_exists():
            self.logger.info("Профиль не найден или требуется вход. Откройте браузер и войдите в Boosty через Google.")
            context = self.create_browser_context_with_profile(playwright, headless=False)
            
            # Создаем страницу и переходим на Boosty
            page = context.pages[0] if context.pages else context.new_page()
            page.goto("https://boosty.to", wait_until="domcontentloaded")
            
            self.logger.info("Ожидание авторизации пользователя...")
            self.logger.info("После входа закройте браузер или нажмите Enter в консоли")
            
            return context
        
        # Профиль существует - используем его
        context = self.create_browser_context_with_profile(playwright, headless=False)
        page = context.pages[0] if context.pages else context.new_page()
        
        # Проверяем авторизацию
        page.goto("https://boosty.to", wait_until="domcontentloaded")
        page.wait_for_load_state("networkidle", timeout=30000)
        
        # Проверка наличия элементов профиля
        try:
            profile_element = page.wait_for_selector(
                'a[href*="/profile"], a[href*="/settings"], a[href*="/dashboard"]',
                timeout=5000,
                state="attached"
            )
            if profile_element:
                self.logger.info("✅ Авторизация проверена - профиль активен")
                return context
        except:
            pass
        
        # Если авторизация не подтверждена - требуется вход
        self.logger.warning("Профиль найден, но авторизация не подтверждена. Требуется вход.")
        return None
    
    def clear_profile(self):
        """Очистка сохраненного профиля"""
        try:
            import shutil
            if self.profile_dir.exists():
                shutil.rmtree(self.profile_dir)
                self.logger.info("Профиль Chrome очищен")
        except Exception as e:
            self.logger.error(f"Ошибка очистки профиля: {e}", exc_info=True)
