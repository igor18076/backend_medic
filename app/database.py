# Настройка подключения к БД
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from config import settings  # Абсолютный импорт

# Создание движка базы данных
if "sqlite" in settings.DATABASE_URL:
    engine = create_engine(
        settings.DATABASE_URL,
        connect_args={"check_same_thread": False},
        echo=True if settings.ENVIRONMENT == "development" else False
    )
else:
    # Для PostgreSQL и других БД
    engine = create_engine(
        settings.DATABASE_URL,
        echo=True if settings.ENVIRONMENT == "development" else False
    )

# Создание сессии
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Базовый класс для моделей
Base = declarative_base()


# Dependency для получения сессии БД
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()