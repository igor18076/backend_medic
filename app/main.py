from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging
import traceback
import sys

# Настройка логирования (только один раз в начале)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stdout  # Важно для Docker - выводим в stdout
)
logger = logging.getLogger(__name__)

try:
    from .config import settings
    from .database import engine, Base
except ImportError as e:
    logger.error(f"Import error: {e}")
    logger.error("Please make sure all dependencies are installed:")
    logger.error("pip install -r requirements.txt")
    sys.exit(1)  # Используем sys.exit вместо exit

# Установка уровня логирования из настроек
logging.getLogger().setLevel(getattr(logging, settings.LOG_LEVEL, logging.INFO))

try:
    # Создание таблиц
    logger.info("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created successfully")
except Exception as e:
    logger.error(f"Failed to create database tables: {e}")
    logger.error(traceback.format_exc())
    # В Docker контейнере может быть нормально, если БД еще не готова
    # Не выходим, а продолжаем работу

# Создание FastAPI приложения
app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Backend для медицинского веб-сервиса обработки DICOM изображений",
    openapi_url=f"{settings.API_V1_STR}/openapi.json"
)

# CORS настройки
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Middleware для обработки ошибок
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": True,
            "message": exc.detail,
            "status_code": exc.status_code
        }
    )

# Обработчик общих исключений
@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}")
    logger.error(traceback.format_exc())
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": True,
            "message": "Internal server error",
            "status_code": 500
        }
    )

# Базовые роуты
@app.get("/")
async def root():
    return {
        "message": f"Welcome to {settings.PROJECT_NAME}",
        "version": settings.VERSION,
        "status": "running",
        "docs": "/docs",
        "redoc": "/redoc"
    }

@app.get("/health")
async def health_check():
    """
    Health check endpoint для Docker и Kubernetes
    """
    health_status = {
        "status": "healthy",
        "version": settings.VERSION,
        "service": settings.PROJECT_NAME
    }
    
    # Проверка подключения к БД
    try:
        from sqlalchemy import text
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            health_status["database"] = "connected"
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        health_status["database"] = "disconnected"
        health_status["status"] = "degraded"
    
    return health_status

@app.on_event("startup")
async def startup_event():
    """
    Действия при запуске приложения
    """
    logger.info(f"Starting {settings.PROJECT_NAME} v{settings.VERSION}")
    logger.info(f"API documentation available at: /docs")
    logger.info(f"ReDoc documentation available at: /redoc")
    
    # Проверка наличия директории uploads
    import os
    uploads_dir = "/app/uploads"
    if not os.path.exists(uploads_dir):
        os.makedirs(uploads_dir, exist_ok=True)
        logger.info(f"Created uploads directory: {uploads_dir}")

@app.on_event("shutdown")
async def shutdown_event():
    """
    Действия при остановке приложения
    """
    logger.info("Shutting down application...")

# Подключение API роутеров
try:
    from .api import auth, users, studies, upload
    
    app.include_router(auth.router, prefix=f"{settings.API_V1_STR}/auth", tags=["auth"])
    app.include_router(users.router, prefix=f"{settings.API_V1_STR}/users", tags=["users"])
    app.include_router(studies.router, prefix=f"{settings.API_V1_STR}/studies", tags=["studies"])
    app.include_router(upload.router, prefix=f"{settings.API_V1_STR}/upload", tags=["upload"])
    
    logger.info("API routers loaded successfully")
    logger.info(f"Available endpoints:")
    logger.info(f"  - {settings.API_V1_STR}/auth")
    logger.info(f"  - {settings.API_V1_STR}/users")
    logger.info(f"  - {settings.API_V1_STR}/studies")
    logger.info(f"  - {settings.API_V1_STR}/upload")
    
except ImportError as e:
    logger.warning(f"Could not load some API routers: {e}")
    logger.warning("Application will start with limited functionality")
    # В продакшене может быть критично
    if settings.ENVIRONMENT == "production":
        logger.error("Cannot start in production with missing routers")
        sys.exit(1)

# Этот блок не будет выполняться в Docker, так как приложение запускается через uvicorn
if __name__ == "__main__":
    import uvicorn
    logger.info("Starting application in development mode...")
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )