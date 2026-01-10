"""
Расширенный публикатор для Boosty с поддержкой планирования и retry механизма
"""
import logging
import time
import random
from pathlib import Path
from typing import Optional, Dict, List
from datetime import datetime
from playwright.sync_api import Page

from core.boosty_navigator import BoostyNavigator


class BoostyPublisher:
    """Публикатор постов в Boosty с поддержкой планирования"""
    
    MAX_RETRIES = 3
    RETRY_DELAY = 5  # секунды
    
    def __init__(self, page: Page, logger: logging.Logger, delay_min: int = 3, delay_max: int = 8):
        """
        Инициализация публикатора
        
        Args:
            page: Playwright Page объект
            logger: Логгер
            delay_min: Минимальная задержка между действиями
            delay_max: Максимальная задержка между действиями
        """
        self.page = page
        self.logger = logger
        self.delay_min = delay_min
        self.delay_max = delay_max
        self.base_url = "https://boosty.to"
        self.navigator = BoostyNavigator(page, logger)
    
    def publish_post_with_schedule(
        self,
        title: str,
        free_content: str,
        paid_content: str = "",
        tier: Optional[str] = None,
        price: Optional[float] = None,
        tags: Optional[List[str]] = None,
        cover_image_path: Optional[str] = None,
        schedule_date: Optional[datetime] = None,
        preserve_formatting: bool = True
    ) -> Optional[str]:
        """
        Публикация поста с поддержкой планирования
        
        Args:
            title: Заголовок поста
            free_content: Бесплатная часть контента
            paid_content: Платная часть контента (только для подписчиков)
            tier: ID уровня подписки
            price: Цена отдельной покупки
            tags: Список тегов
            cover_image_path: Путь к изображению обложки
            schedule_date: Дата и время публикации (если None - публикуется сразу)
            preserve_formatting: Сохранять форматирование текста
        
        Returns:
            URL опубликованного/запланированного поста или None
        """
        for attempt in range(self.MAX_RETRIES):
            try:
                self.logger.info(f"Попытка публикации поста: {title} (попытка {attempt + 1}/{self.MAX_RETRIES})")
                
                result = self._publish_post_attempt(
                    title, free_content, paid_content, tier, price, tags,
                    cover_image_path, schedule_date, preserve_formatting
                )
                
                if result:
                    return result
                
                # Если не получилось и есть еще попытки - ждем перед повтором
                if attempt < self.MAX_RETRIES - 1:
                    delay = self.RETRY_DELAY * (attempt + 1)  # Увеличиваем задержку
                    self.logger.info(f"Повторная попытка через {delay} секунд...")
                    time.sleep(delay)
                    
            except Exception as e:
                self.logger.error(f"Ошибка при публикации (попытка {attempt + 1}): {e}", exc_info=True)
                if attempt < self.MAX_RETRIES - 1:
                    delay = self.RETRY_DELAY * (attempt + 1)
                    time.sleep(delay)
        
        self.logger.error(f"Не удалось опубликовать пост после {self.MAX_RETRIES} попыток")
        return None
    
    def _publish_post_attempt(
        self,
        title: str,
        free_content: str,
        paid_content: str,
        tier: Optional[str],
        price: Optional[float],
        tags: Optional[List[str]],
        cover_image_path: Optional[str],
        schedule_date: Optional[datetime],
        preserve_formatting: bool
    ) -> Optional[str]:
        """Одна попытка публикации поста"""
        
        # Получение правильного URL для создания поста
        create_url = self.navigator.get_create_post_url()
        if not create_url:
            self.logger.error("Не удалось получить URL для создания поста")
            return None
        
        self.logger.info(f"Переход на страницу создания поста: {create_url}")
        self.page.goto(create_url, wait_until="domcontentloaded", timeout=30000)
        self.page.wait_for_load_state("networkidle", timeout=30000)
        
        # Проверка на ошибки после перехода
        if self.navigator._check_for_errors():
            self.logger.error("Обнаружена ошибка на странице создания поста")
            return None
        
        # Заполнение заголовка
        if not self._fill_title(title):
            return None
        
        # Заполнение бесплатной части
        if not self._fill_content(free_content, preserve_formatting):
            return None
        
        # Добавление платной части (если есть)
        if paid_content:
            if not self._add_paid_content(paid_content, tier, price, preserve_formatting):
                self.logger.warning("Не удалось добавить платную часть, продолжаем...")
        
        # Загрузка обложки
        if cover_image_path:
            self._upload_cover_image(cover_image_path)
        
        # Добавление тегов
        if tags:
            self._add_tags(tags)
        
        # Настройка планирования (если указано)
        if schedule_date:
            if not self._set_schedule(schedule_date):
                self.logger.warning("Не удалось установить время публикации, публикуем сразу")
                schedule_date = None
        
        # Публикация или сохранение как черновик для планирования
        if schedule_date:
            # Для планирования нажимаем "Сохранить" или "Запланировать"
            return self._save_as_scheduled(title)
        else:
            # Публикуем сразу
            return self._publish_now()
    
    def _fill_title(self, title: str) -> bool:
        """Заполнение поля заголовка"""
        title_selectors = [
            'input[name="title"]',
            'input[placeholder*="заголовок" i]',
            'textarea[name="title"]',
            '[contenteditable="true"][data-placeholder*="заголовок" i]',
        ]
        
        for selector in title_selectors:
            try:
                field = self.page.wait_for_selector(selector, timeout=5000, state="visible")
                if field:
                    field.fill(title)
                    self.logger.info("Заголовок заполнен")
                    self.page.wait_for_timeout(300)
                    return True
            except:
                continue
        
        self.logger.error("Не удалось найти поле для заголовка")
        return False
    
    def _fill_content(self, content: str, preserve_formatting: bool) -> bool:
        """Заполнение поля контента"""
        content_selectors = [
            'textarea[name="content"]',
            'textarea[name="text"]',
            'div[contenteditable="true"]',
            '[contenteditable="true"][data-placeholder*="текст" i]',
        ]
        
        for selector in content_selectors:
            try:
                field = self.page.wait_for_selector(selector, timeout=5000, state="visible")
                if field:
                    if preserve_formatting:
                        # Для contenteditable используем innerHTML
                        field.click()
                        self.page.wait_for_timeout(200)
                        # Простая обработка переносов строк
                        formatted = content.replace('\n', '<br>')
                        field.evaluate(f'element.innerHTML = `{formatted.replace("`", "\\`")}`')
                    else:
                        field.fill(content)
                    
                    self.logger.info("Контент заполнен")
                    self.page.wait_for_timeout(300)
                    return True
            except Exception as e:
                self.logger.debug(f"Ошибка заполнения контента через {selector}: {e}")
                continue
        
        self.logger.error("Не удалось найти поле для контента")
        return False
    
    def _add_paid_content(self, paid_content: str, tier: Optional[str], price: Optional[float], preserve_formatting: bool) -> bool:
        """
        Добавление платной части контента (Тизер / Платный блок)
        На Boosty обычно: сначала тизер (бесплатно), потом блок "Платный контент"
        
        Args:
            paid_content: Платная часть текста
            tier: ID уровня подписки
            price: Цена отдельной покупки
            preserve_formatting: Сохранять форматирование
        """
        self.logger.info("Добавление платного контента...")
        
        # Шаг 1: Поиск кнопки добавления блока "Платный контент"
        # Обычно это кнопка "+ Добавить блок" или "Добавить платный контент"
        add_block_selectors = [
            'button:has-text("Добавить платный контент")',
            'button:has-text("Только для подписчиков")',
            'button:has-text("Премиум контент")',
            'button:has-text("Платный блок")',
            'button[data-testid*="paid"]',
            'button[data-testid*="premium"]',
            'button[data-testid*="add-paid"]',
            'button[aria-label*="платный" i]',
            'button[aria-label*="подписчик" i]',
            'xpath=//button[contains(., "платный")]',
            'xpath=//button[contains(., "подписчик")]',
            'xpath=//button[contains(., "премиум")]',
            # Общая кнопка добавления блока
            'button:has-text("Добавить блок")',
            'button[aria-label*="добавить блок" i]',
            '[class*="add-block"]',
        ]
        
        block_added = False
        for selector in add_block_selectors:
            try:
                add_button = self.page.wait_for_selector(selector, timeout=3000, state="visible")
                if add_button and add_button.is_visible():
                    add_button.click()
                    self.page.wait_for_timeout(1000)  # Ждем появления блока
                    block_added = True
                    self.logger.info("Кнопка добавления платного блока найдена и нажата")
                    break
            except:
                continue
        
        if not block_added:
            # Альтернатива: поиск уже существующего поля платного контента
            self.logger.debug("Кнопка не найдена, ищем существующее поле платного контента")
        
        # Шаг 2: Заполнение платного контента
        paid_content_selectors = [
            # Специфичные селекторы для платного контента
            '[data-type="paid-content"]',
            '[data-block="paid"]',
            '[class*="paid-content"]',
            '[class*="premium-content"]',
            'textarea[name*="paid"]',
            'textarea[name*="premium"]',
            '[contenteditable="true"][data-placeholder*="платный" i]',
            '[contenteditable="true"][data-placeholder*="подписчик" i]',
            '[contenteditable="true"][data-placeholder*="премиум" i]',
            # Общие селекторы (после добавления блока)
            'textarea[placeholder*="контент" i]:not([placeholder*="заголовок" i])',
        ]
        
        content_filled = False
        for selector in paid_content_selectors:
            try:
                field = self.page.wait_for_selector(selector, timeout=3000, state="visible")
                if field:
                    if preserve_formatting:
                        field.click()
                        self.page.wait_for_timeout(200)
                        # Экранируем специальные символы
                        formatted = paid_content.replace('\\', '\\\\').replace('`', '\\`').replace('$', '\\$')
                        formatted = formatted.replace('\n', '<br>')
                        field.evaluate(f'element.innerHTML = `{formatted}`')
                    else:
                        field.fill(paid_content)
                    
                    self.logger.info("Платный контент добавлен")
                    self.page.wait_for_timeout(500)
                    content_filled = True
                    break
            except:
                continue
        
        if not content_filled:
            self.logger.warning("Не удалось найти поле для платного контента")
            return False
        
        # Шаг 3: Настройка уровня подписки для платного контента
        if tier:
            if not self._set_tier_for_paid_content(tier):
                self.logger.warning(f"Не удалось установить уровень подписки: {tier}")
        
        # Шаг 4: Настройка цены
        if price and price > 0:
            if not self._set_price(price):
                self.logger.warning(f"Не удалось установить цену: {price}")
        
        return True
    
    def _set_tier_for_paid_content(self, tier: str):
        """Установка уровня подписки для платного контента"""
        tier_selectors = [
            f'select[name*="tier"] option[value="{tier}"]',
            f'[data-tier="{tier}"]',
            f'button[data-value="{tier}"]',
            'select[name*="tier"]',
        ]
        
        for selector in tier_selectors:
            try:
                element = self.page.wait_for_selector(selector, timeout=3000, state="visible")
                if element:
                    if element.tag_name().lower() == 'option':
                        # Для select выбираем опцию
                        element.select_option(tier)
                    else:
                        element.click()
                    self.logger.info(f"Уровень подписки установлен: {tier}")
                    self.page.wait_for_timeout(300)
                    return
            except:
                continue
    
    def _set_price(self, price: float):
        """Установка цены отдельной покупки"""
        price_selectors = [
            'input[name*="price"]',
            'input[type="number"][placeholder*="цена" i]',
            'input[type="number"][placeholder*="price" i]',
        ]
        
        for selector in price_selectors:
            try:
                field = self.page.wait_for_selector(selector, timeout=3000, state="visible")
                if field:
                    field.fill(str(price))
                    self.logger.info(f"Цена установлена: {price}")
                    self.page.wait_for_timeout(300)
                    return
            except:
                continue
    
    def _upload_cover_image(self, image_path: Path):
        """Загрузка изображения обложки"""
        if not Path(image_path).exists():
            self.logger.warning(f"Изображение не найдено: {image_path}")
            return
        
        image_selectors = [
            'input[type="file"][accept*="image"]',
            'input[type="file"]',
        ]
        
        for selector in image_selectors:
            try:
                file_input = self.page.wait_for_selector(selector, timeout=3000, state="attached")
                if file_input:
                    file_input.set_input_files(str(image_path))
                    self.logger.info("Обложка загружена")
                    self.page.wait_for_load_state("networkidle", timeout=10000)
                    return
            except:
                continue
        
        self.logger.warning("Не удалось найти элемент для загрузки изображения")
    
    def _add_tags(self, tags: List[str]):
        """Добавление тегов"""
        tag_selectors = [
            'input[placeholder*="тег" i]',
            'input[name*="tag" i]',
            'input[data-testid*="tag" i]',
        ]
        
        for selector in tag_selectors:
            try:
                tag_input = self.page.wait_for_selector(selector, timeout=3000, state="visible")
                if tag_input:
                    for tag in tags:
                        tag_input.fill(tag)
                        tag_input.press('Enter')
                        self.page.wait_for_timeout(300)
                    self.logger.info(f"Теги добавлены: {', '.join(tags)}")
                    return
            except:
                continue
    
    def _set_schedule(self, schedule_date: datetime) -> bool:
        """
        Установка времени публикации в интерфейсе Boosty (Native Scheduling)
        
        Args:
            schedule_date: Дата и время публикации
        
        Returns:
            True если время установлено успешно
        """
        self.logger.info(f"Настройка планирования публикации на {schedule_date}")
        
        # Шаг 1: Поиск настроек поста (иконка шестеренки или "Настройки доступа")
        settings_selectors = [
            'button[aria-label*="настройк" i]',
            'button[aria-label*="settings" i]',
            'button[title*="настройк" i]',
            'button[title*="settings" i]',
            '[class*="settings"]',
            '[class*="settings-button"]',
            'button:has-text("Настройки")',
            'button:has-text("Settings")',
            'svg[class*="settings"]',
            '[data-testid*="settings"]',
        ]
        
        settings_opened = False
        for selector in settings_selectors:
            try:
                settings_button = self.page.wait_for_selector(selector, timeout=3000, state="visible")
                if settings_button and settings_button.is_visible():
                    settings_button.click()
                    self.page.wait_for_timeout(500)
                    settings_opened = True
                    self.logger.info("Открыто меню настроек поста")
                    break
            except:
                continue
        
        # Шаг 2: Поиск опции "Запланировать" / "Время публикации"
        schedule_option_selectors = [
            'button:has-text("Запланировать")',
            'button:has-text("Schedule")',
            'button:has-text("Время публикации")',
            'button:has-text("Publish time")',
            'label:has-text("Запланировать")',
            'label:has-text("Schedule")',
            '[data-action="schedule"]',
            'input[type="checkbox"][name*="schedule" i]',
            'input[type="radio"][value*="schedule" i]',
        ]
        
        for selector in schedule_option_selectors:
            try:
                schedule_option = self.page.wait_for_selector(selector, timeout=3000, state="visible")
                if schedule_option:
                    if schedule_option.tag_name().lower() == 'input':
                        # Для checkbox/radio - проверяем и включаем
                        if not schedule_option.is_checked():
                            schedule_option.click()
                    else:
                        schedule_option.click()
                    self.page.wait_for_timeout(500)
                    self.logger.info("Опция планирования активирована")
                    break
            except:
                continue
        
        # Шаг 3: Поиск и заполнение поля даты/времени
        dt_string = schedule_date.strftime("%Y-%m-%dT%H:%M")
        
        # Различные форматы для календаря
        date_time_selectors = [
            ('input[type="datetime-local"]', dt_string),  # Стандартный формат
            ('input[type="date"]', schedule_date.strftime("%Y-%m-%d")),
            ('input[name*="date" i]', dt_string),
            ('input[name*="schedule" i]', dt_string),
            ('input[name*="publish_date" i]', dt_string),
            ('input[data-testid*="schedule" i]', dt_string),
            ('input[data-testid*="date" i]', dt_string),
        ]
        
        for selector, value in date_time_selectors:
            try:
                field = self.page.wait_for_selector(selector, timeout=3000, state="visible")
                if field:
                    field.fill(value)
                    self.logger.info(f"Дата/время установлены: {value}")
                    self.page.wait_for_timeout(500)
                    
                    # Если есть отдельное поле времени, заполняем его
                    time_field = self.page.query_selector('input[type="time"], input[name*="time" i]')
                    if time_field:
                        time_value = schedule_date.strftime("%H:%M")
                        time_field.fill(time_value)
                        self.logger.info(f"Время установлено: {time_value}")
                    
                    return True
            except:
                continue
        
        # Шаг 4: Альтернативный метод - календарь с кликами
        try:
            # Поиск календаря
            calendar_selectors = [
                '[class*="calendar"]',
                '[class*="datepicker"]',
                '[data-testid*="calendar"]',
            ]
            
            for selector in calendar_selectors:
                try:
                    calendar = self.page.query_selector(selector)
                    if calendar:
                        # Клик по дню месяца
                        day = schedule_date.day
                        day_button = self.page.query_selector(f'button:has-text("{day}"), [aria-label*="{day}"]')
                        if day_button:
                            day_button.click()
                            self.page.wait_for_timeout(300)
                            
                            # Установка времени (если есть)
                            time_input = self.page.query_selector('input[type="time"], input[placeholder*="время" i]')
                            if time_input:
                                time_value = schedule_date.strftime("%H:%M")
                                time_input.fill(time_value)
                            
                            self.logger.info(f"Дата установлена через календарь: {schedule_date}")
                            return True
                except:
                    continue
        except Exception as e:
            self.logger.debug(f"Ошибка работы с календарем: {e}")
        
        self.logger.warning("Не удалось установить время публикации - планирование может быть недоступно")
        return False
    
    def _publish_now(self) -> Optional[str]:
        """Публикация поста сразу"""
        publish_selectors = [
            'button[type="submit"]',
            'xpath=//button[contains(., "Опубликовать")]',
            'xpath=//button[contains(., "Publish")]',
            'button[data-testid*="publish" i]',
        ]
        
        for selector in publish_selectors:
            try:
                button = self.page.wait_for_selector(selector, timeout=5000, state="visible")
                if button and button.is_visible():
                    button.click()
                    self.logger.info("Кнопка публикации нажата")
                    
                    # Ожидание публикации
                    try:
                        self.page.wait_for_function(
                            "() => window.location.href.includes('/post/')",
                            timeout=15000
                        )
                    except:
                        self.page.wait_for_load_state("networkidle", timeout=15000)
                    
                    current_url = self.page.url
                    if '/post/' in current_url:
                        self.logger.info(f"Пост опубликован: {current_url}")
                        return current_url
            except Exception as e:
                self.logger.debug(f"Ошибка при публикации через {selector}: {e}")
                continue
        
        self.logger.error("Не удалось найти кнопку публикации")
        return None
    
    def _save_as_scheduled(self, title: str) -> Optional[str]:
        """Сохранение поста как запланированного"""
        # Пробуем найти кнопку "Сохранить" или "Запланировать"
        save_selectors = [
            'xpath=//button[contains(., "Запланировать")]',
            'xpath=//button[contains(., "Schedule")]',
            'xpath=//button[contains(., "Сохранить")]',
            'xpath=//button[contains(., "Save")]',
            'button[data-testid*="schedule" i]',
            'button[type="submit"]',
        ]
        
        for selector in save_selectors:
            try:
                button = self.page.wait_for_selector(selector, timeout=5000, state="visible")
                if button and button.is_visible():
                    button.click()
                    self.logger.info("Пост запланирован")
                    
                    # Ожидание сохранения
                    self.page.wait_for_load_state("networkidle", timeout=10000)
                    
                    # Для запланированных постов URL может быть другим
                    # Возвращаем признак успеха через заголовок страницы или URL
                    current_url = self.page.url
                    self.logger.info(f"Пост запланирован, URL: {current_url}")
                    return current_url or f"scheduled_{title}"
            except Exception as e:
                self.logger.debug(f"Ошибка при сохранении через {selector}: {e}")
                continue
        
        # Если не нашли кнопку планирования, сохраняем как черновик
        self.logger.warning("Кнопка планирования не найдена, сохраняем как черновик")
        return self._save_as_draft(title)
    
    def _save_as_draft(self, title: str) -> Optional[str]:
        """Сохранение как черновик"""
        draft_selectors = [
            'xpath=//button[contains(., "Сохранить")]',
            'xpath=//button[contains(., "Save")]',
            'button[data-testid*="save" i]',
        ]
        
        for selector in draft_selectors:
            try:
                button = self.page.wait_for_selector(selector, timeout=5000, state="visible")
                if button and button.is_visible():
                    button.click()
                    self.logger.info("Пост сохранен как черновик")
                    self.page.wait_for_load_state("networkidle", timeout=10000)
                    return f"draft_{title}"
            except:
                continue
        
        return None
