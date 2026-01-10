# 🔧 Исправление ошибки "No module named 'customtkinter'"

## Проблема
При запуске собранного EXE возникает ошибка:
```
ModuleNotFoundError: No module named 'customtkinter'
```

## ✅ Решение

### 1. Обновлен `build_app.py`
- ✅ Добавлен `--collect-all=customtkinter` 
- ✅ Добавлен `--collect-data=customtkinter` (собирает ресурсы)
- ✅ Добавлен явный `--hidden-import=customtkinter`
- ✅ Добавлены все подмодули customtkinter
- ✅ Добавлена проверка установки модулей перед сборкой

### 2. Пересоберите приложение

**ВАЖНО:** Перед сборкой убедитесь, что customtkinter установлен:
```bash
pip install customtkinter
```

Затем пересоберите:
```bash
python build_app.py
```

### 3. Если ошибка сохраняется

#### Вариант А: Использовать spec файл (более надежно)

Создайте файл `BoostyBookUploader.spec`:

```python
# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('core', 'core'),
        ('gui', 'gui'),
        ('database', 'database'),
        ('utils', 'utils'),
    ],
    hiddenimports=[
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
        'customtkinter.windows.ctk_comboBox',
        'playwright',
        'playwright.sync_api',
        'peewee',
        'docx',
        'PIL',
        'PIL.Image',
        'PIL.ImageTk',
        'tkinter',
        'darkdetect',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='BoostyBookUploader',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # windowed
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    collect_all=['customtkinter', 'PIL', 'playwright'],
    collect_data_files=True,
)

```

Затем соберите через spec:
```bash
pyinstaller BoostyBookUploader.spec
```

#### Вариант Б: Проверить установку customtkinter

Убедитесь, что customtkinter установлен в том же окружении, где вы собираете:
```bash
python -c "import customtkinter; print(customtkinter.__file__)"
```

Если команда не работает:
```bash
pip install --upgrade customtkinter
```

### 4. Альтернативное решение - использовать requirements.txt

Создайте `requirements.txt`:
```
customtkinter>=5.2.0
playwright>=1.40.0
peewee>=3.17.0
python-docx>=1.1.0
Pillow>=10.0.0
```

Установите все зависимости:
```bash
pip install -r requirements.txt
```

Затем соберите:
```bash
python build_app.py
```

## 📝 Дополнительные рекомендации

1. **Очистите старые сборки:**
   ```bash
   rmdir /s /q build dist
   del BoostyBookUploader.spec
   ```

2. **Проверьте версию PyInstaller:**
   ```bash
   pip install --upgrade pyinstaller
   ```

3. **Если используется виртуальное окружение:**
   - Убедитесь, что собираете в том же окружении, где установлены зависимости

## 🎯 Ожидаемый результат

После правильной сборки:
- ✅ EXE должен запускаться без ошибок
- ✅ Окно приложения должно открыться
- ✅ Интерфейс customtkinter должен отображаться корректно
