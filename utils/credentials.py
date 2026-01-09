"""
Модуль для безопасного хранения учетных данных
"""
import base64
import json
import logging
from pathlib import Path
import sys

class CredentialsManager:
    """Менеджер для безопасного хранения учетных данных"""
    
    def __init__(self, logger: logging.Logger):
        """
        Инициализация менеджера учетных данных
        
        Args:
            logger: Логгер
        """
        self.logger = logger
        
        # Определение директории для хранения учетных данных
        if getattr(sys, 'frozen', False):
            base_dir = Path(sys.executable).parent
        else:
            base_dir = Path(__file__).parent.parent
        
        self.credentials_file = base_dir / "data" / "credentials.json"
        self.credentials_file.parent.mkdir(exist_ok=True)
    
    def _encode(self, text: str) -> str:
        """Простое кодирование (base64)"""
        if not text:
            return ""
        return base64.b64encode(text.encode('utf-8')).decode('utf-8')
    
    def _decode(self, encoded: str) -> str:
        """Декодирование (base64)"""
        if not encoded:
            return ""
        try:
            return base64.b64decode(encoded.encode('utf-8')).decode('utf-8')
        except:
            return ""
    
    def save_credentials(self, email: str, password: str):
        """
        Сохранение учетных данных
        
        Args:
            email: Email/логин
            password: Пароль
        """
        try:
            credentials = {
                'email': self._encode(email),
                'password': self._encode(password)
            }
            
            with open(self.credentials_file, 'w', encoding='utf-8') as f:
                json.dump(credentials, f, ensure_ascii=False, indent=2)
            
            self.logger.info("Учетные данные сохранены")
        except Exception as e:
            self.logger.error(f"Ошибка сохранения учетных данных: {e}", exc_info=True)
            raise
    
    def save_email(self, email: str):
        """
        Сохранение только email (без изменения пароля)
        
        Args:
            email: Email/логин
        """
        try:
            # Загружаем существующие данные, если есть
            credentials = self.get_credentials()
            credentials['email'] = self._encode(email)
            
            with open(self.credentials_file, 'w', encoding='utf-8') as f:
                json.dump(credentials, f, ensure_ascii=False, indent=2)
            
            self.logger.info("Email сохранен")
        except Exception as e:
            self.logger.error(f"Ошибка сохранения email: {e}", exc_info=True)
            raise
    
    def get_credentials(self) -> dict:
        """
        Получение учетных данных
        
        Returns:
            Словарь с ключами 'email' и 'password' (декодированные)
        """
        try:
            if not self.credentials_file.exists():
                return {'email': '', 'password': ''}
            
            with open(self.credentials_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            return {
                'email': self._decode(data.get('email', '')),
                'password': self._decode(data.get('password', ''))
            }
        except Exception as e:
            self.logger.error(f"Ошибка загрузки учетных данных: {e}", exc_info=True)
            return {'email': '', 'password': ''}
    
    def get_email(self) -> str:
        """Получение email"""
        return self.get_credentials().get('email', '')
    
    def get_password(self) -> str:
        """Получение пароля"""
        return self.get_credentials().get('password', '')
    
    def has_password(self) -> bool:
        """Проверка наличия сохраненного пароля"""
        password = self.get_password()
        return bool(password and password.strip())
    
    def clear_credentials(self):
        """Удаление сохраненных учетных данных"""
        try:
            if self.credentials_file.exists():
                self.credentials_file.unlink()
            self.logger.info("Учетные данные удалены")
        except Exception as e:
            self.logger.error(f"Ошибка удаления учетных данных: {e}", exc_info=True)

