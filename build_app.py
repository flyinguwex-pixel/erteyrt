"""
Единый скрипт для сборки EXE файла приложения Boosty Book Uploader
Senior Python Developer & QA Automation Lead - Production Ready Build System
"""
import PyInstaller.__main__
import sys
import os
from pathlib import Path
import importlib.util
import ast
import subprocess


def find_hidden_imports(project_dir: Path) -> set:
    """
    Автоматическое обнаружение скрытых импортов путем анализа исходного кода
    
    Returns:
        Множество строк с именами модулей для --hidden-import
    """
    hidden_imports = set()
    
    # Базовые импорты, которые всегда нужны
    base_imports = {
        'customtkinter',
        'customtkinter.windows',
        'customtkinter.windows.widgets',
        'customtkinter.windows.ctk_tk',
        'customtkinter.windows.ctk_frame',
        'customtkinter.windows.ctk_button',
        'customtkinter.windows.ctk_label',
        'customtkinter.windows.ctk_entry',
        'customtkinter.windows.ctk_textbox',
        'customtkinter.windows.ctk_checkbox',
        'customtkinter.windows.ctk_scrollable_frame',
        'customtkinter.windows.ctk_progressbar',
        'customtkinter.windows.ctk_toplevel',
        'playwright',
        'playwright.sync_api',
        'peewee',
        'docx',
        'docx.oxml',
        'PIL',
        'PIL.Image',
        'PIL.ImageTk',
        'PIL._tkinter_finder',
        'tkinter',
        'tkinter.ttk',
        'tkinter.filedialog',
        'tkinter.messagebox',
        'darkdetect',
        'pathlib',
        'json',
        'logging',
        'threading',
        'datetime',
        'random',
    }
    hidden_imports.update(base_imports)
    
    # Сканирование Python файлов в проекте
    python_files = list(project_dir.rglob("*.py"))
    
    for py_file in python_files:
        # Пропускаем файлы в виртуальных окружениях и кеше
        if any(skip in str(py_file) for skip in ['venv', '__pycache__', '.git', 'build', 'dist']):
            continue
            
        try:
            with open(py_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Парсинг AST для поиска импортов
            try:
                tree = ast.parse(content)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            hidden_imports.add(alias.name.split('.')[0])
                    elif isinstance(node, ast.ImportFrom):
                        if node.module:
                            hidden_imports.add(node.module.split('.')[0])
            except SyntaxError:
                # Пропускаем файлы с синтаксическими ошибками
                continue
        except Exception:
            continue
    
    return hidden_imports


def check_playwright_browsers():
    """Проверка установки браузеров Playwright"""
    try:
        result = subprocess.run(
            ['playwright', 'install', '--help'],
            capture_output=True,
            timeout=5
        )
        return result.returncode == 0
    except:
        return False


def check_module_installed(module_name: str) -> bool:
    """Проверка установки модуля"""
    try:
        __import__(module_name)
        return True
    except ImportError:
        return False


def build_app():
    """Главная функция сборки приложения"""
    print("=" * 70)
    print("Boosty Book Uploader - Production Build System")
    print("=" * 70)
    print()
    
    project_dir = Path(__file__).parent
    main_script = project_dir / "main.py"
    spec_file = project_dir / "BoostyBookUploader.spec"
    
    if not main_script.exists():
        print(f"❌ Ошибка: {main_script} не найден!")
        sys.exit(1)
    
    print(f"📁 Проект: {project_dir}")
    print(f"📄 Главный скрипт: {main_script}")
    
    # Проверяем наличие spec файла
    if spec_file.exists():
        print(f"📋 Найден spec файл: {spec_file}")
        print("   Использование spec файла (рекомендуется для стабильной сборки)")
        print()
        # Используем spec файл
        try:
            PyInstaller.__main__.run([
                str(spec_file),
                '--clean',
                '--noconfirm',
            ])
            print()
            print("-" * 70)
            print("✅ Сборка завершена успешно!")
            print()
            print(f"📦 EXE файл: {project_dir / 'dist' / 'BoostyBookUploader.exe'}")
            print()
            print("⚠ ВАЖНО:")
            print("   1. Убедитесь, что браузеры Playwright установлены на целевой системе:")
            print("      playwright install chromium")
            print("   2. База данных будет создана рядом с EXE файлом в папке 'data'")
            print("   3. Cookies будут сохраняться в папке 'cookies' рядом с EXE")
            print()
            print("=" * 70)
            return
        except KeyboardInterrupt:
            print()
            print("❌ Сборка прервана пользователем")
            sys.exit(1)
        except Exception as e:
            print()
            print("-" * 70)
            print(f"❌ Ошибка при сборке через spec: {e}")
            print("Пробуем сборку через параметры командной строки...")
            print()
    
    print()
    
    # Автоматическое обнаружение скрытых импортов
    print("🔍 Поиск скрытых импортов...")
    hidden_imports = find_hidden_imports(project_dir)
    print(f"   Найдено {len(hidden_imports)} модулей для включения")
    print()
    
    # Проверка критических модулей
    print("🔍 Проверка критических модулей...")
    critical_modules = {
        'customtkinter': 'pip install customtkinter',
        'playwright': 'pip install playwright',
        'peewee': 'pip install peewee',
        'PIL': 'pip install pillow',
    }
    
    missing_modules = []
    for module, install_cmd in critical_modules.items():
        if check_module_installed(module):
            print(f"   ✓ {module} установлен")
        else:
            print(f"   ❌ {module} НЕ установлен!")
            missing_modules.append((module, install_cmd))
    
    if missing_modules:
        print()
        print("⚠ ВНИМАНИЕ: Обнаружены отсутствующие модули!")
        print("Установите их перед сборкой:")
        for module, cmd in missing_modules:
            print(f"   {cmd}")
        print()
        response = input("Продолжить сборку несмотря на отсутствующие модули? (y/n): ")
        if response.lower() != 'y':
            print("Сборка отменена.")
            sys.exit(1)
    print()
    
    # Создание списка аргументов для PyInstaller
    args = [
        str(main_script),
        '--name=BoostyBookUploader',
        '--onefile',  # Один EXE файл
        '--windowed',  # Без консоли (GUI приложение)
        '--clean',  # Очистить кеш перед сборкой
        '--noconfirm',  # Перезаписать без подтверждения
        # Критично для customtkinter - используем только collect-all
        '--collect-all=customtkinter',
        '--hidden-import=customtkinter',  # Явный импорт
    ]
    
    # Добавление папок с данными
    data_folders = ['core', 'gui', 'database', 'utils']
    for folder in data_folders:
        folder_path = project_dir / folder
        if folder_path.exists():
            # Формат: "исходный_путь;путь_в_exe"
            args.append(f'--add-data={folder_path}{os.pathsep}{folder}')
            print(f"   ✓ Добавлена папка: {folder}")
    
    # Добавление скрытых импортов
    print()
    print("📦 Добавление скрытых импортов...")
    for imp in sorted(hidden_imports):
        # Не добавляем customtkinter снова, он уже добавлен в начале
        if imp != 'customtkinter':
            args.append(f'--hidden-import={imp}')
    
    # Специальные коллекции для больших библиотек (customtkinter уже добавлен выше)
    collect_all_modules = [
        'PIL',
        'playwright',
    ]
    
    # Добавляем --collect-all для остальных модулей
    for module in collect_all_modules:
        args.append(f'--collect-all={module}')
    
    # Дополнительные скрытые импорты для customtkinter (критично для работы!)
    customtkinter_imports = [
        'customtkinter.windows',
        'customtkinter.windows.widgets',
        'customtkinter.windows.ctk_tk',
        'customtkinter.windows.ctk_frame',
        'customtkinter.windows.ctk_button',
        'customtkinter.windows.ctk_label',
        'customtkinter.windows.ctk_entry',
        'customtkinter.windows.ctk_textbox',
        'customtkinter.windows.ctk_checkbox',
        'customtkinter.windows.ctk_scrollable_frame',
        'customtkinter.windows.ctk_progressbar',
        'customtkinter.windows.ctk_toplevel',
        'customtkinter.windows.ctk_comboBox',
        'customtkinter.appearance_mode',
        'customtkinter.set_appearance_mode',
        'customtkinter.set_default_color_theme',
    ]
    
    # Добавляем все customtkinter импорты явно
    for ctk_imp in customtkinter_imports:
        args.append(f'--hidden-import={ctk_imp}')
    
    print(f"   ✓ Добавлено {len(hidden_imports)} скрытых импортов")
    print(f"   ✓ Добавлены специальные коллекции для: {', '.join(collect_all_modules)}")
    print(f"   ✓ Добавлено {len(customtkinter_imports)} специальных импортов customtkinter")
    print()
    
    # Иконка (если есть)
    icon_path = project_dir / "icon.ico"
    if icon_path.exists():
        args.append(f'--icon={icon_path}')
        print(f"   ✓ Использована иконка: {icon_path}")
    else:
        print(f"   ⚠ Иконка не найдена (icon.ico)")
    print()
    
    print("🚀 Начало сборки...")
    print("-" * 70)
    print()
    
    try:
        PyInstaller.__main__.run(args)
        print()
        print("-" * 70)
        print("✅ Сборка завершена успешно!")
        print()
        print(f"📦 EXE файл: {project_dir / 'dist' / 'BoostyBookUploader.exe'}")
        print()
        print("⚠ ВАЖНО:")
        print("   1. Убедитесь, что браузеры Playwright установлены на целевой системе:")
        print("      playwright install chromium")
        print("   2. База данных будет создана рядом с EXE файлом в папке 'data'")
        print("   3. Cookies будут сохраняться в папке 'cookies' рядом с EXE")
        print()
        print("=" * 70)
        
    except KeyboardInterrupt:
        print()
        print("❌ Сборка прервана пользователем")
        sys.exit(1)
    except Exception as e:
        print()
        print("-" * 70)
        print(f"❌ Ошибка при сборке: {e}")
        print()
        print("Возможные решения:")
        print("  1. Убедитесь, что все зависимости установлены: pip install -r requirements.txt")
        print("  2. Проверьте, что PyInstaller установлен: pip install pyinstaller")
        print("  3. Попробуйте очистить кеш: pyinstaller --clean")
        print()
        print("=" * 70)
        sys.exit(1)


if __name__ == "__main__":
    build_app()
