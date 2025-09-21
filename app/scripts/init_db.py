#!/usr/bin/env python3
"""
Скрипт для инициализации базы данных и создания администратора
"""

import sys
import os
from pathlib import Path

# Добавляем корневую директорию проекта в Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy.orm import Session
from app.database import engine, SessionLocal
from app.models.user import User, UserRole
from app.crud.user import user as user_crud
from app.schemas.user import UserCreate
from app.database import Base


def create_tables():
    """Создание всех таблиц в базе данных"""
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("✓ Tables created successfully")


def create_admin_user(db: Session):
    """Создание администратора по умолчанию"""
    print("Creating admin user...")
    
    # Проверяем, существует ли уже администратор
    admin = user_crud.get_by_username(db, username="admin")
    if admin:
        print("✓ Admin user already exists")
        return admin
    
    # Создаем администратора
    admin_data = UserCreate(
        email="admin@medical-service.com",
        username="admin",
        full_name="System Administrator",
        password="admin123",  # В продакшене должен быть сложный пароль
        role=UserRole.ADMIN,
        is_active=True
    )
    
    admin = user_crud.create(db, obj_in=admin_data)
    print("✓ Admin user created successfully")
    print(f"   Email: {admin.email}")
    print(f"   Username: {admin.username}")
    print("   Password: admin123")
    return admin


def create_demo_doctor(db: Session):
    """Создание демо пользователя врача"""
    print("Creating demo doctor user...")
    
    # Проверяем, существует ли уже пользователь
    doctor = user_crud.get_by_username(db, username="doctor")
    if doctor:
        print("✓ Demo doctor already exists")
        return doctor
    
    # Создаем врача
    doctor_data = UserCreate(
        email="doctor@medical-service.com",
        username="doctor",
        full_name="Dr. John Smith",
        password="doctor123",
        role=UserRole.DOCTOR,
        is_active=True
    )
    
    doctor = user_crud.create(db, obj_in=doctor_data)
    print("✓ Demo doctor created successfully")
    print(f"   Email: {doctor.email}")
    print(f"   Username: {doctor.username}")
    print("   Password: doctor123")
    return doctor


def main():
    """Основная функция инициализации"""
    print("🏥 Medical Web Service - Database Initialization")
    print("=" * 50)
    
    try:
        # Создаем таблицы
        create_tables()
        
        # Создаем сессию базы данных
        db = SessionLocal()
        
        try:
            # Создаем пользователей по умолчанию
            create_admin_user(db)
            create_demo_doctor(db)
            
            print("\n✅ Database initialization completed successfully!")
            print("\nDefault users created:")
            print("1. Admin: admin / admin123")
            print("2. Doctor: doctor / doctor123")
            print("\n⚠️  Please change default passwords in production!")
            
        finally:
            db.close()
            
    except Exception as e:
        print(f"\n❌ Error during initialization: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()