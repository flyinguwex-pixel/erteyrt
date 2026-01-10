"""
Главный контроллер бота для планирования и публикации глав
Объединяет все компоненты: AuthManager, ContentParser, BoostyScheduler, BoostyPublisher
"""
import logging
import sys
from pathlib import Path
from typing import Optional, List, Dict
from datetime import datetime, timedelta
from playwright.sync_api import sync_playwright, BrowserContext, Page

from core.auth_manager import AuthManager
from core.content_parser import ContentParser
from core.boosty_scheduler import BoostyScheduler
from core.boosty_publisher import BoostyPublisher
from core.boosty_navigator import BoostyNavigator


class BotController:
    """Главный контроллер бота-издателя для Boosty"""
    
    def __init__(self, logger: logging.Logger):
        """
        Инициализация контроллера
        
        Args:
            logger: Логгер
        """
        self.logger = logger
        
        # Компоненты
        self.auth_manager = AuthManager(logger)
        self.content_parser = ContentParser(logger)
        self.scheduler = BoostyScheduler(logger)
        
        # Playwright
        self.playwright = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.publisher: Optional[BoostyPublisher] = None
        
        # Состояние
        self.is_authorized = False
    
    def initialize_browser(self, force_login: bool = False, headless: bool = False) -> bool:
        """
        Инициализация браузера и авторизация
        
        Args:
            force_login: Принудительный вход (открыть браузер для ручного входа)
            headless: Запуск в headless режиме
        
        Returns:
            True если авторизация успешна
        """
        try:
            self.playwright = sync_playwright().start()
            
            # Получаем контекст через AuthManager
            self.context = self.auth_manager.ensure_authorized(self.playwright, force_login=force_login)
            
            if not self.context:
                self.logger.error("Не удалось получить контекст браузера")
                return False
            
            # Получаем страницу
            if self.context.pages:
                self.page = self.context.pages[0]
            else:
                self.page = self.context.new_page()
            
            # Проверка авторизации
            self.page.goto("https://boosty.to", wait_until="domcontentloaded", timeout=30000)
            self.page.wait_for_load_state("networkidle", timeout=30000)
            
            # Используем навигатор для проверки
            navigator = BoostyNavigator(self.page, self.logger)
            if navigator._check_for_errors():
                self.logger.error("Обнаружена ошибка на странице Boosty")
                return False
            
            try:
                profile_element = self.page.wait_for_selector(
                    'a[href*="/profile"], a[href*="/settings"], a[href*="/dashboard"]',
                    timeout=5000,
                    state="attached"
                )
                if profile_element:
                    self.is_authorized = True
                    self.logger.info("✅ Авторизация подтверждена")
                    
                    # Определяем username
                    username = navigator.get_username()
                    if username:
                        self.logger.info(f"Username определен: {username}")
                    
                    # Создаем публикатор (после определения username)
                    self.publisher = BoostyPublisher(self.page, self.logger)
                    return True
            except:
                pass
            
            self.logger.warning("Авторизация не подтверждена")
            return False
            
        except Exception as e:
            self.logger.error(f"Ошибка инициализации браузера: {e}", exc_info=True)
            return False
    
    def get_subscription_tiers(self) -> List[Dict[str, str]]:
        """
        Получение списка уровней подписки из аккаунта Boosty
        
        Returns:
            Список словарей с ключами 'id', 'name', 'price'
        """
        if not self.is_authorized or not self.page:
            self.logger.error("Не авторизован")
            return []
        
        try:
            # Переход на страницу настроек подписок
            settings_url = f"https://boosty.to/dashboard/subscriptions"
            self.page.goto(settings_url, wait_until="domcontentloaded", timeout=30000)
            self.page.wait_for_load_state("networkidle", timeout=30000)
            
            # Поиск уровней подписки
            tiers = []
            
            # Парсинг страницы для поиска уровней
            tier_elements = self.page.query_selector_all(
                '[data-tier], [class*="tier"], [class*="subscription"]'
            )
            
            for element in tier_elements:
                try:
                    tier_id = element.get_attribute('data-tier') or element.get_attribute('data-id')
                    tier_name = element.inner_text() or element.get_attribute('title')
                    
                    if tier_id and tier_name:
                        tiers.append({
                            'id': tier_id,
                            'name': tier_name.strip(),
                            'price': None  # Можно добавить парсинг цены
                        })
                except:
                    continue
            
            if not tiers:
                # Альтернативный метод - поиск через API или другие селекторы
                self.logger.warning("Не удалось найти уровни подписки через DOM, используйте ручной ввод ID")
            
            self.logger.info(f"Найдено уровней подписки: {len(tiers)}")
            return tiers
            
        except Exception as e:
            self.logger.error(f"Ошибка получения уровней подписки: {e}", exc_info=True)
            return []
    
    def schedule_publications(
        self,
        folder_path: Path,
        start_date: datetime,
        interval_hours: int,
        tier: Optional[str] = None,
        price: Optional[float] = None,
        tags: Optional[List[str]] = None,
        preserve_formatting: bool = True
    ) -> Dict[str, any]:
        """
        Планирование публикаций глав из папки
        
        Args:
            folder_path: Путь к папке с файлами глав
            start_date: Стартовая дата/время
            interval_hours: Интервал в часах между публикациями
            tier: ID уровня подписки для платного контента
            price: Цена отдельной покупки
            tags: Список тегов
            preserve_formatting: Сохранять форматирование
        
        Returns:
            Словарь с результатами:
            {
                'total': количество глав,
                'scheduled': количество запланированных,
                'failed': количество ошибок,
                'errors': список ошибок
            }
        """
        if not self.is_authorized or not self.publisher:
            return {
                'total': 0,
                'scheduled': 0,
                'failed': 0,
                'errors': ['Не авторизован']
            }
        
        results = {
            'total': 0,
            'scheduled': 0,
            'failed': 0,
            'errors': []
        }
        
        try:
            # Парсинг файлов
            self.logger.info(f"Парсинг файлов из папки: {folder_path}")
            parsed_files = self.content_parser.parse_folder(folder_path)
            
            # Фильтрация неопубликованных
            pending_files = self.scheduler.filter_pending_files(folder_path, parsed_files)
            
            if not pending_files:
                self.logger.info("Нет файлов для публикации (все уже опубликованы)")
                return results
            
            results['total'] = len(pending_files)
            
            # Создание плана публикаций
            schedule_plan = self.scheduler.create_schedule_plan(
                pending_files,
                start_date,
                interval_hours
            )
            
            # Публикация по расписанию
            for task in schedule_plan:
                file_number = task['file_number']
                publish_date = datetime.fromisoformat(task['publish_date'])
                content = task['content']
                
                try:
                    # Генерация заголовка
                    # Находим файл для получения имени
                    text_files = list(folder_path.glob("*.txt")) + list(folder_path.glob("*.md"))
                    file_path = None
                    for f in text_files:
                        import re
                        numbers = re.findall(r'\d+', f.stem)
                        if numbers and int(numbers[0] if len(numbers) == 1 else numbers[-1]) == file_number:
                            file_path = f
                            break
                    
                    title = self.content_parser.get_title_from_filename(file_path) if file_path else f"Глава {file_number}"
                    
                    # Форматирование контента
                    free_content = self.content_parser.format_content_for_boosty(
                        content['free'],
                        preserve_formatting
                    )
                    
                    paid_content = ""
                    if content.get('paid'):
                        paid_content = self.content_parser.format_content_for_boosty(
                            content['paid'],
                            preserve_formatting
                        )
                    
                    # Публикация
                    self.logger.info(f"Планирование публикации главы {file_number} на {publish_date}")
                    
                    post_url = self.publisher.publish_post_with_schedule(
                        title=title,
                        free_content=free_content,
                        paid_content=paid_content,
                        tier=tier,
                        price=price,
                        tags=tags,
                        schedule_date=publish_date,
                        preserve_formatting=preserve_formatting
                    )
                    
                    if post_url:
                        # Отмечаем как опубликованную/запланированную
                        if file_path:
                            self.scheduler.mark_as_published(file_path, post_url)
                        results['scheduled'] += 1
                        task['status'] = 'scheduled'
                        self.logger.info(f"✅ Глава {file_number} запланирована")
                    else:
                        results['failed'] += 1
                        error_msg = f"Глава {file_number}: не удалось запланировать публикацию"
                        results['errors'].append(error_msg)
                        task['status'] = 'error'
                        self.logger.error(error_msg)
                    
                    # Задержка между публикациями
                    import random
                    delay = random.randint(3, 8)
                    self.page.wait_for_timeout(delay * 1000)
                    
                except Exception as e:
                    results['failed'] += 1
                    error_msg = f"Глава {file_number}: {str(e)}"
                    results['errors'].append(error_msg)
                    task['status'] = 'error'
                    self.logger.error(error_msg, exc_info=True)
            
            return results
            
        except Exception as e:
            self.logger.error(f"Критическая ошибка планирования публикаций: {e}", exc_info=True)
            results['errors'].append(f"Критическая ошибка: {str(e)}")
            return results
    
    def close(self):
        """Закрытие браузера и освобождение ресурсов"""
        try:
            if self.context:
                self.context.close()
            if self.playwright:
                self.playwright.stop()
            self.logger.info("Браузер закрыт")
        except Exception as e:
            self.logger.error(f"Ошибка закрытия браузера: {e}")
