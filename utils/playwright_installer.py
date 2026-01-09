"""
Утилита для установки браузеров Playwright
"""
import subprocess
import sys
import logging
from pathlib import Path


def install_playwright_browsers(logger: logging.Logger = None, progress_callback=None) -> tuple:
    """
    Установка браузеров Playwright с отслеживанием прогресса
    
    Args:
        logger: Логгер для записи сообщений
        progress_callback: Функция для обновления прогресса (percent, speed, eta, message)
    
    Returns:
        Tuple (успех, сообщение)
    """
    if logger:
        logger.info("Начало установки браузеров Playwright...")
    
    try:
        import re
        import time
        from datetime import datetime, timedelta
        
        # Запуск команды установки с отслеживанием вывода
        # Используем errors='ignore' для обработки проблем с кодировкой
        process = subprocess.Popen(
            [sys.executable, "-m", "playwright", "install", "chromium"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding='utf-8',
            errors='replace',  # Заменяем проблемные символы вместо ошибки
            bufsize=1,
            universal_newlines=True
        )
        
        start_time = time.time()
        total_size = 180 * 1024 * 1024  # Примерный размер Chromium (180 МБ)
        downloaded_size = 0
        last_update_time = start_time
        last_downloaded = 0
        current_speed = 0
        eta_seconds = 0
        
        # Путь к директории браузеров
        from pathlib import Path
        import os
        playwright_dir = Path.home() / "AppData" / "Local" / "ms-playwright"
        chromium_dir = None
        
        # Паттерны для парсинга вывода Playwright
        size_pattern = re.compile(r'(\d+(?:\.\d+)?)\s*([KMGT]?B)', re.IGNORECASE)
        percent_pattern = re.compile(r'(\d+(?:\.\d+)?)\s*%')
        
        output_lines = []
        last_file_check = start_time
        
        # Функция для проверки размера файлов
        def check_file_size():
            nonlocal downloaded_size, last_file_check
            try:
                if playwright_dir.exists():
                    chromium_dirs = list(playwright_dir.glob("chromium-*"))
                    if chromium_dirs:
                        chromium_dir = chromium_dirs[0]
                        # Подсчет размера всех файлов в директории
                        total_downloaded = 0
                        for file_path in chromium_dir.rglob("*"):
                            if file_path.is_file():
                                try:
                                    total_downloaded += file_path.stat().st_size
                                except:
                                    pass
                        
                        if total_downloaded > downloaded_size:
                            downloaded_size = total_downloaded
                            return True
            except:
                pass
            return False
        
        while True:
            # Периодическая проверка размера файлов (каждые 2 секунды)
            current_time = time.time()
            if current_time - last_file_check >= 2.0:
                check_file_size()
                last_file_check = current_time
                
                # Обновление прогресса даже без нового вывода
                if progress_callback:
                    elapsed = time.time() - start_time
                    if total_size > 0 and downloaded_size > 0:
                        percent = min(95, (downloaded_size / total_size) * 100)
                    else:
                        percent = min(80, (elapsed / 120) * 80)
                    
                    # Расчет скорости
                    time_diff = current_time - last_update_time
                    if time_diff >= 1.0 and downloaded_size > last_downloaded:
                        downloaded_diff = downloaded_size - last_downloaded
                        current_speed = downloaded_diff / time_diff
                        if current_speed > 0 and total_size > downloaded_size:
                            remaining = total_size - downloaded_size
                            eta_seconds = remaining / current_speed
                        last_update_time = current_time
                        last_downloaded = downloaded_size
                    
                    # Форматирование
                    speed_str = "0 B/s"
                    if current_speed > 0:
                        if current_speed < 1024:
                            speed_str = f"{current_speed:.0f} B/s"
                        elif current_speed < 1024 * 1024:
                            speed_str = f"{current_speed / 1024:.1f} KB/s"
                        else:
                            speed_str = f"{current_speed / (1024 * 1024):.1f} MB/s"
                    
                    eta_str = "вычисляется..."
                    if eta_seconds > 0:
                        if eta_seconds < 60:
                            eta_str = f"{int(eta_seconds)} сек"
                        elif eta_seconds < 3600:
                            eta_str = f"{int(eta_seconds / 60)} мин"
                        else:
                            hours = int(eta_seconds / 3600)
                            minutes = int((eta_seconds % 3600) / 60)
                            eta_str = f"{hours}ч {minutes}мин"
                    
                    message = f"Установка браузеров Playwright... {percent:.1f}% | {speed_str} | Осталось: {eta_str}"
                    try:
                        progress_callback(percent, speed_str, eta_str, message)
                    except:
                        pass
            
            output = process.stdout.readline()
            if output == '' and process.poll() is not None:
                break
            if output:
                output = output.strip()
                output_lines.append(output)
                
                if logger:
                    logger.debug(f"Playwright output: {output}")
                
                # Определение этапа установки
                stage = "подготовка"
                if "Downloading" in output or "downloading" in output.lower():
                    stage = "загрузка"
                elif "Installing" in output or "Extracting" in output:
                    stage = "установка"
                elif "chromium" in output.lower() and "installed" in output.lower():
                    stage = "завершение"
                
                # Проверка размера файлов на диске (при получении нового вывода)
                check_file_size()
                
                # Расчет скорости и времени
                current_time = time.time()
                time_diff = current_time - last_update_time
                
                if time_diff >= 1.0:  # Обновляем каждую секунду
                    if downloaded_size > last_downloaded:
                        downloaded_diff = downloaded_size - last_downloaded
                        current_speed = downloaded_diff / time_diff  # байт/сек
                    elif current_speed > 0:
                        # Если размер не изменился, скорость уменьшаем постепенно
                        current_speed *= 0.9
                    
                    if current_speed > 0 and total_size > downloaded_size:
                        remaining = total_size - downloaded_size
                        eta_seconds = remaining / current_speed
                    
                    last_update_time = current_time
                    last_downloaded = downloaded_size
                
                # Расчет процентов на основе размера и этапа
                elapsed = time.time() - start_time
                
                if stage == "завершение":
                    percent = 100
                elif total_size > 0 and downloaded_size > 0:
                    # Точный расчет на основе размера файлов
                    percent = min(95, (downloaded_size / total_size) * 100)
                elif stage == "установка":
                    # Установка/распаковка - считаем что скачивание завершено (80%)
                    install_progress = min(15, elapsed / 2)  # До 15% на установку
                    percent = 80 + install_progress
                elif stage == "загрузка":
                    # Загрузка - используем размер или время
                    if downloaded_size > 0:
                        percent = min(80, (downloaded_size / total_size) * 80)
                    else:
                        # Эвристика по времени (примерно 80% за 2 минуты загрузки)
                        percent = min(80, (elapsed / 120) * 80)
                else:
                    # Подготовка - первые 5%
                    percent = min(5, (elapsed / 10) * 5)
                
                # Форматирование скорости
                speed_str = "0 B/s"
                if current_speed > 0:
                    if current_speed < 1024:
                        speed_str = f"{current_speed:.0f} B/s"
                    elif current_speed < 1024 * 1024:
                        speed_str = f"{current_speed / 1024:.1f} KB/s"
                    else:
                        speed_str = f"{current_speed / (1024 * 1024):.1f} MB/s"
                
                # Форматирование времени
                eta_str = "вычисляется..."
                if eta_seconds > 0:
                    eta = timedelta(seconds=int(eta_seconds))
                    if eta.total_seconds() < 60:
                        eta_str = f"{int(eta_seconds)} сек"
                    elif eta.total_seconds() < 3600:
                        eta_str = f"{int(eta.total_seconds / 60)} мин"
                    else:
                        hours = int(eta.total_seconds / 3600)
                        minutes = int((eta.total_seconds % 3600) / 60)
                        eta_str = f"{hours}ч {minutes}мин"
                
                # Формирование сообщения
                if percent is not None:
                    message = f"Установка браузеров Playwright... {percent:.1f}% | {speed_str} | Осталось: {eta_str}"
                else:
                    message = f"Установка браузеров Playwright... | {speed_str} | {output[:50]}"
                
                # Вызов callback для обновления UI
                if progress_callback:
                    try:
                        progress_callback(percent or 0, speed_str, eta_str, message)
                    except:
                        pass
        
        # Получение результата
        return_code = process.poll()
        stdout = '\n'.join(output_lines)
        
        if return_code == 0:
            message = "Браузеры Playwright успешно установлены!"
            if logger:
                logger.info(message)
            if progress_callback:
                progress_callback(100, "0 B/s", "0 сек", message)
            return True, message
        else:
            error_msg = f"Ошибка установки: {stdout}"
            if logger:
                logger.error(error_msg)
            return False, error_msg
            
    except subprocess.TimeoutExpired:
        error_msg = "Установка браузеров заняла слишком много времени (>10 минут)"
        if logger:
            logger.error(error_msg)
        return False, error_msg
    except Exception as e:
        error_msg = f"Ошибка при установке браузеров: {str(e)}"
        if logger:
            logger.error(error_msg, exc_info=True)
        return False, error_msg


def check_playwright_browsers() -> bool:
    """
    Проверка наличия установленных браузеров Playwright
    
    Проверяет наличие файлов браузера на диске без попытки запуска,
    чтобы избежать конфликтов с asyncio.
    
    Returns:
        True если браузеры установлены
    """
    try:
        from pathlib import Path
        import platform
        import os
        
        # Определение пути к директории браузеров Playwright
        if platform.system() == "Windows":
            playwright_dir = Path.home() / "AppData" / "Local" / "ms-playwright"
        else:
            # Для Linux/Mac
            playwright_dir = Path.home() / ".cache" / "ms-playwright"
        
        # Логирование для отладки
        try:
            import logging
            logger = logging.getLogger("BoostyBookUploader")
            logger.info(f"Проверка браузеров в директории: {playwright_dir}")
            logger.info(f"Директория существует: {playwright_dir.exists()}")
        except:
            pass
        
        # Проверка существования директории
        if not playwright_dir.exists():
            try:
                import logging
                logger = logging.getLogger("BoostyBookUploader")
                logger.warning(f"Директория браузеров не найдена: {playwright_dir}")
            except:
                pass
            return False
        
        # Поиск установленных версий Chromium
        chromium_dirs = list(playwright_dir.glob("chromium-*"))
        
        try:
            import logging
            logger = logging.getLogger("BoostyBookUploader")
            logger.info(f"Найдено директорий Chromium: {len(chromium_dirs)}")
            for chrom_dir in chromium_dirs:
                logger.info(f"  - {chrom_dir.name}")
        except:
            pass
        
        if not chromium_dirs:
            try:
                import logging
                logger = logging.getLogger("BoostyBookUploader")
                logger.warning(f"Директория найдена, но Chromium не установлен: {playwright_dir}")
            except:
                pass
            return False
        
        # Проверка наличия исполняемого файла браузера
        for chromium_dir in chromium_dirs:
            # Путь к исполняемому файлу зависит от платформы
            if platform.system() == "Windows":
                chrome_exe = chromium_dir / "chrome-win" / "chrome.exe"
            elif platform.system() == "Darwin":  # macOS
                chrome_exe = chromium_dir / "chrome-mac" / "Chromium.app" / "Contents" / "MacOS" / "Chromium"
            else:  # Linux
                chrome_exe = chromium_dir / "chrome-linux" / "chrome"
            
            try:
                import logging
                logger = logging.getLogger("BoostyBookUploader")
                logger.info(f"Проверка файла: {chrome_exe}")
                logger.info(f"Файл существует: {chrome_exe.exists()}")
            except:
                pass
            
            # Проверка существования исполняемого файла
            if chrome_exe.exists():
                # Дополнительная проверка: файл должен быть не пустым
                try:
                    file_size = chrome_exe.stat().st_size
                    if file_size > 0:
                        try:
                            import logging
                            logger = logging.getLogger("BoostyBookUploader")
                            logger.info(f"✅ Браузер найден: {chrome_exe} (размер: {file_size / (1024*1024):.1f} МБ)")
                        except:
                            pass
                        return True
                    else:
                        try:
                            import logging
                            logger = logging.getLogger("BoostyBookUploader")
                            logger.warning(f"Файл браузера пустой: {chrome_exe}")
                        except:
                            pass
                except Exception as e:
                    try:
                        import logging
                        logger = logging.getLogger("BoostyBookUploader")
                        logger.error(f"Ошибка проверки размера файла {chrome_exe}: {e}")
                    except:
                        pass
                    continue
            else:
                try:
                    import logging
                    logger = logging.getLogger("BoostyBookUploader")
                    logger.warning(f"Файл браузера не найден: {chrome_exe}")
                except:
                    pass
        
        # Если не нашли исполняемый файл, но директория существует,
        # возможно браузеры установлены не полностью
        try:
            import logging
            logger = logging.getLogger("BoostyBookUploader")
            logger.warning("Браузеры не найдены: директория существует, но исполняемый файл отсутствует")
        except:
            pass
        return False
        
    except Exception as e:
        # В случае любой ошибки логируем и возвращаем False
        try:
            import logging
            logger = logging.getLogger("BoostyBookUploader")
            logger.error(f"Критическая ошибка проверки браузеров: {e}", exc_info=True)
        except:
            pass
        return False

