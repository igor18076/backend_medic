# Файловое хранилище
import os
import uuid
import shutil
from pathlib import Path
from typing import Optional, BinaryIO
import logging

from ..config import settings

logger = logging.getLogger(__name__)


class LocalStorage:
    """Локальное файловое хранилище"""
    
    def __init__(self, base_path: str = None):
        self.base_path = Path(base_path or settings.UPLOAD_DIR)
        self.base_path.mkdir(parents=True, exist_ok=True)
    
    def generate_filename(self, original_filename: str) -> str:
        """Генерация уникального имени файла"""
        file_extension = Path(original_filename).suffix
        unique_name = str(uuid.uuid4())
        return f"{unique_name}{file_extension}"
    
    def get_file_path(self, filename: str, subfolder: str = None) -> Path:
        """Получение полного пути к файлу"""
        if subfolder:
            folder_path = self.base_path / subfolder
            folder_path.mkdir(parents=True, exist_ok=True)
            return folder_path / filename
        return self.base_path / filename
    
    def save_file(self, file_obj: BinaryIO, filename: str, subfolder: str = None) -> str:
        """Сохранение файла на диск"""
        try:
            file_path = self.get_file_path(filename, subfolder)
            
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file_obj, buffer)
            
            # Возвращаем относительный путь
            if subfolder:
                return f"{subfolder}/{filename}"
            return filename
            
        except Exception as e:
            logger.error(f"Error saving file {filename}: {e}")
            raise
    
    def get_file(self, file_path: str) -> Optional[Path]:
        """Получение файла по пути"""
        full_path = self.base_path / file_path
        if full_path.exists() and full_path.is_file():
            return full_path
        return None
    
    def delete_file(self, file_path: str) -> bool:
        """Удаление файла"""
        try:
            full_path = self.base_path / file_path
            if full_path.exists():
                full_path.unlink()
                return True
        except Exception as e:
            logger.error(f"Error deleting file {file_path}: {e}")
        return False
    
    def get_file_size(self, file_path: str) -> Optional[int]:
        """Получение размера файла"""
        try:
            full_path = self.base_path / file_path
            if full_path.exists():
                return full_path.stat().st_size
        except Exception as e:
            logger.error(f"Error getting file size {file_path}: {e}")
        return None
    
    def file_exists(self, file_path: str) -> bool:
        """Проверка существования файла"""
        full_path = self.base_path / file_path
        return full_path.exists() and full_path.is_file()


class MinIOStorage:
    """MinIO/S3 файловое хранилище"""
    
    def __init__(self):
        try:
            from minio import Minio
            
            self.client = Minio(
                settings.MINIO_ENDPOINT,
                access_key=settings.MINIO_ACCESS_KEY,
                secret_key=settings.MINIO_SECRET_KEY,
                secure=False  # Для локальной разработки
            )
            
            # Создаем bucket если не существует
            if not self.client.bucket_exists(settings.MINIO_BUCKET):
                self.client.make_bucket(settings.MINIO_BUCKET)
                
        except ImportError:
            logger.error("MinIO library not installed")
            raise
        except Exception as e:
            logger.error(f"Error initializing MinIO: {e}")
            raise
    
    def generate_filename(self, original_filename: str) -> str:
        """Генерация уникального имени файла"""
        file_extension = Path(original_filename).suffix
        unique_name = str(uuid.uuid4())
        return f"{unique_name}{file_extension}"
    
    def save_file(self, file_obj: BinaryIO, filename: str, subfolder: str = None) -> str:
        """Сохранение файла в MinIO"""
        try:
            object_name = f"{subfolder}/{filename}" if subfolder else filename
            
            # Получаем размер файла
            file_obj.seek(0, 2)  # Переходим в конец файла
            file_size = file_obj.tell()
            file_obj.seek(0)  # Возвращаемся в начало
            
            self.client.put_object(
                settings.MINIO_BUCKET,
                object_name,
                file_obj,
                file_size,
                content_type="application/dicom"
            )
            
            return object_name
            
        except Exception as e:
            logger.error(f"Error saving file to MinIO {filename}: {e}")
            raise
    
    def get_file(self, file_path: str):
        """Получение файла из MinIO"""
        try:
            return self.client.get_object(settings.MINIO_BUCKET, file_path)
        except Exception as e:
            logger.error(f"Error getting file from MinIO {file_path}: {e}")
            return None
    
    def delete_file(self, file_path: str) -> bool:
        """Удаление файла из MinIO"""
        try:
            self.client.remove_object(settings.MINIO_BUCKET, file_path)
            return True
        except Exception as e:
            logger.error(f"Error deleting file from MinIO {file_path}: {e}")
            return False
    
    def get_file_size(self, file_path: str) -> Optional[int]:
        """Получение размера файла в MinIO"""
        try:
            stat = self.client.stat_object(settings.MINIO_BUCKET, file_path)
            return stat.size
        except Exception as e:
            logger.error(f"Error getting file size from MinIO {file_path}: {e}")
            return None
    
    def file_exists(self, file_path: str) -> bool:
        """Проверка существования файла в MinIO"""
        try:
            self.client.stat_object(settings.MINIO_BUCKET, file_path)
            return True
        except Exception:
            return False


# Фабрика для создания хранилища
def get_storage():
    """Получение экземпляра хранилища в зависимости от настроек"""
    if settings.STORAGE_TYPE == "minio":
        return MinIOStorage()
    else:
        return LocalStorage()


# Глобальный экземпляр хранилища
storage = get_storage()