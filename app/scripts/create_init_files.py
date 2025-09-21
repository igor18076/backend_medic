#!/usr/bin/env python3
"""
Скрипт для создания всех необходимых __init__.py файлов
"""

import os
from pathlib import Path

def create_init_file(directory, content=""):
    """Создание __init__.py файла в указанной директории"""
    init_file = Path(directory) / "__init__.py"
    
    # Создаем директорию если не существует
    Path(directory).mkdir(parents=True, exist_ok=True)
    
    # Создаем __init__.py файл
    with open(init_file, "w", encoding="utf-8") as f:
        f.write(content)
    
    print(f"✓ Created {init_file}")

def main():
    """Создание всех необходимых __init__.py файлов"""
    print("🔧 Creating __init__.py files...")
    
    # Основные директории
    directories = [
        ("app", '"""Medical Web Service - Backend для медицинского веб-сервиса"""'),
        ("app/models", ""),
        ("app/schemas", ""),
        ("app/crud", ""),
        ("app/api", ""),
        ("app/core", ""),
        ("tests", ""),
        ("scripts", "")
    ]
    
    for directory, content in directories:
        create_init_file(directory, content)
    
    print("\n✅ All __init__.py files created successfully!")

if __name__ == "__main__":
    main()