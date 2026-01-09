"""
Модели базы данных для хранения состояния загрузки глав
"""
from peewee import *
from datetime import datetime
import os
import logging
from pathlib import Path

# Определение директории для базы данных
import sys
if getattr(sys, 'frozen', False):
    # Если запущено как exe
    base_dir = Path(sys.executable).parent
else:
    # Если запущено как скрипт
    base_dir = Path(__file__).parent.parent

# Создаем директорию для базы данных
db_dir = base_dir / "data"
db_dir.mkdir(exist_ok=True)

# Инициализация базы данных
db = SqliteDatabase(str(db_dir / "boosty_uploader.db"))

class BaseModel(Model):
    """Базовая модель"""
    class Meta:
        database = db

class Book(BaseModel):
    """Модель книги"""
    name = CharField(max_length=255)
    file_path = CharField(max_length=500)
    file_type = CharField(max_length=10)  # txt, docx, md, epub
    cover_image_path = CharField(max_length=500, null=True)  # Путь к обложке
    created_at = DateTimeField(default=datetime.now)
    updated_at = DateTimeField(default=datetime.now)
    
    class Meta:
        table_name = 'books'

class Chapter(BaseModel):
    """Модель главы"""
    book = ForeignKeyField(Book, backref='chapters', on_delete='CASCADE')
    title = CharField(max_length=255)
    content = TextField()
    chapter_number = IntegerField()
    status = CharField(max_length=20, default='new')  # new, uploaded, error
    boosty_post_id = CharField(max_length=100, null=True)
    boosty_post_url = CharField(max_length=500, null=True)
    uploaded_at = DateTimeField(null=True)
    tier = CharField(max_length=50, null=True)  # Уровень подписки
    price = DecimalField(null=True)  # Цена отдельной покупки
    tags = CharField(max_length=500, null=True)  # Теги через запятую
    cover_image_path = CharField(max_length=500, null=True)  # Путь к изображению для этой главы
    error_message = TextField(null=True)
    created_at = DateTimeField(default=datetime.now)
    
    class Meta:
        table_name = 'chapters'
        indexes = (
            (('book', 'chapter_number'), True),  # Уникальный индекс
        )

class Profile(BaseModel):
    """Модель профиля (для нескольких книг одного автора)"""
    name = CharField(max_length=255, unique=True)
    boosty_username = CharField(max_length=255, null=True)
    cookies_path = CharField(max_length=500, null=True)
    created_at = DateTimeField(default=datetime.now)
    
    class Meta:
        table_name = 'profiles'

class SyncState(BaseModel):
    """Состояние синхронизации с Boosty"""
    profile = ForeignKeyField(Profile, backref='sync_states', on_delete='CASCADE')
    book = ForeignKeyField(Book, backref='sync_states', on_delete='CASCADE')
    last_sync_at = DateTimeField(null=True)
    sync_status = CharField(max_length=20, default='pending')  # pending, success, error
    error_message = TextField(null=True)
    
    class Meta:
        table_name = 'sync_states'

def init_database():
    """Инициализация базы данных (создание таблиц)"""
    logger = logging.getLogger("BoostyBookUploader")
    try:
        db.connect()
        db.create_tables([Book, Chapter, Profile, SyncState], safe=True)
        
        # Миграция: добавление колонки cover_image_path если её нет
        try:
            # Проверяем наличие колонки cover_image_path в таблице books
            cursor = db.execute_sql("PRAGMA table_info(books)")
            columns = [row[1] for row in cursor.fetchall()]
            if 'cover_image_path' not in columns:
                db.execute_sql("ALTER TABLE books ADD COLUMN cover_image_path VARCHAR(500)")
                logger.info("Добавлена колонка cover_image_path в таблицу books")
        except Exception as e:
            # Колонка уже существует или другая ошибка
            logger.debug(f"Проверка колонки cover_image_path в books: {e}")
        
        try:
            # Проверяем наличие колонки cover_image_path в таблице chapters
            cursor = db.execute_sql("PRAGMA table_info(chapters)")
            columns = [row[1] for row in cursor.fetchall()]
            if 'cover_image_path' not in columns:
                db.execute_sql("ALTER TABLE chapters ADD COLUMN cover_image_path VARCHAR(500)")
                logger.info("Добавлена колонка cover_image_path в таблицу chapters")
        except Exception as e:
            # Колонка уже существует или другая ошибка
            logger.debug(f"Проверка колонки cover_image_path в chapters: {e}")
        
        db.close()
    except Exception as e:
        # Логируем ошибку, но не падаем
        logger.error(f"Ошибка инициализации базы данных: {e}", exc_info=True)
        # Пытаемся закрыть соединение, если оно открыто
        try:
            if not db.is_closed():
                db.close()
        except:
            pass
        raise

