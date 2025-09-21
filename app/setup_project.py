#!/usr/bin/env python3
"""
Скрипт для настройки структуры проекта
Создает все необходимые файлы и директории
"""

import os
from pathlib import Path

def create_directory_structure():
    """Создание структуры директорий и файлов"""
    
    # Структура проекта
    structure = {
        "app": '"""Medical Web Service - Backend для медицинского веб-сервиса"""',
        "app/models": "",
        "app/schemas": "",
        "app/crud": "",
        "app/api": "",
        "app/core": "",
        "tests": "",
        "scripts": "",
        "uploads": None  # Директория без __init__.py
    }
    
    print("🔧 Creating project structure...")
    
    for path, init_content in structure.items():
        # Создаем директорию
        Path(path).mkdir(parents=True, exist_ok=True)
        print(f"✓ Created directory: {path}")
        
        # Создаем __init__.py если нужно
        if init_content is not None:
            init_file = Path(path) / "__init__.py"
            with open(init_file, "w", encoding="utf-8") as f:
                f.write(init_content)
            print(f"✓ Created file: {init_file}")
    
    # Создаем .env файл если не существует
    env_file = Path(".env")
    if not env_file.exists():
        env_example = Path(".env.example")
        if env_example.exists():
            import shutil
            shutil.copy(env_example, env_file)
            print("✓ Created .env file from .env.example")
        else:
            # Создаем базовый .env файл
            with open(env_file, "w") as f:
                f.write("""# Основные настройки
PROJECT_NAME="Medical Web Service"
VERSION="1.0.0"
API_V1_STR="/api/v1"

# База данных (SQLite для быстрого старта)
DATABASE_URL="sqlite:///./medical.db"

# JWT настройки
SECRET_KEY="your-super-secret-key-change-in-production-12345"
ALGORITHM="HS256"
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Файловое хранилище
STORAGE_TYPE="local"
UPLOAD_DIR="./uploads"
MAX_UPLOAD_SIZE=104857600

# CORS
CORS_ORIGINS=["*"]

# Логирование
LOG_LEVEL="INFO"
""")
            print("✓ Created basic .env file")
    
    print("\n✅ Project structure created successfully!")

if __name__ == "__main__":
    create_directory_structure()