# 📦 Инструкция по сборке после исправления

## ✅ Что исправлено

1. **Обновлен `build_app.py`:**
   - ✅ Добавлена проверка установки модулей перед сборкой
   - ✅ Добавлены все необходимые параметры для customtkinter
   - ✅ Автоматическое использование spec файла, если он существует

2. **Улучшен `BoostyBookUploader.spec`:**
   - ✅ Правильный сбор всех данных customtkinter
   - ✅ Сбор всех подмодулей

## 🚀 Сборка приложения

### Вариант 1: Через build_app.py (рекомендуется)
```bash
python build_app.py
```

Скрипт автоматически:
- Проверит установленные модули
- Использует spec файл, если он существует
- Соберет EXE с правильными параметрами

### Вариант 2: Прямо через spec файл
```bash
pyinstaller BoostyBookUploader.spec --clean --noconfirm
```

### Вариант 3: Через PyInstaller напрямую
```bash
pyinstaller main.py --name=BoostyBookUploader --onefile --windowed --clean --noconfirm --collect-all=customtkinter --collect-data=customtkinter --hidden-import=customtkinter
```

## ⚠️ Перед сборкой

### 1. Установите все зависимости:
```bash
pip install customtkinter playwright peewee python-docx pillow pyinstaller
```

### 2. Проверьте установку:
```bash
python -c "import customtkinter; print('OK')"
```

### 3. Очистите старые сборки:
```bash
rmdir /s /q build dist
```

## 📝 Если ошибка "No module named 'customtkinter'" сохраняется

1. **Убедитесь, что customtkinter установлен:**
   ```bash
   pip install --upgrade customtkinter
   ```

2. **Проверьте версию PyInstaller:**
   ```bash
   pip install --upgrade pyinstaller
   ```

3. **Используйте spec файл:**
   ```bash
   pyinstaller BoostyBookUploader.spec --clean
   ```

4. **Проверьте путь к Python:**
   Убедитесь, что собираете в том же окружении, где установлен customtkinter

## ✅ После успешной сборки

EXE файл будет в: `dist\BoostyBookUploader.exe`

Проверьте работу:
```bash
dist\BoostyBookUploader.exe
```

## 🔍 Диагностика

Если EXE не запускается:
1. Откройте командную строку
2. Запустите: `dist\BoostyBookUploader.exe`
3. Посмотрите ошибку в консоли

Для получения полного лога ошибок, временно соберите с `--console`:
```python
# В build_app.py измените:
'--windowed',  →  # '--windowed',  # закомментируйте
'--console',   →  '--console',     # добавьте
```
