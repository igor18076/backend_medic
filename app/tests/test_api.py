# tests/test_api.py
import pytest
import asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from datetime import datetime, timedelta
import jwt
import io
from PIL import Image
import pydicom
import numpy as np
from pathlib import Path
from typing import AsyncGenerator, Generator

from app.main import app
from app.database import Base, get_db
from app.models import User, Study, Series, Instance
from app.config import settings

# Тестовая база данных
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Override зависимости
def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

# Fixtures
@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="function")
def setup_database():
    """Setup test database"""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

@pytest.fixture
async def async_client(setup_database) -> AsyncGenerator[AsyncClient, None]:
    """Create async test client"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

@pytest.fixture
def test_user_data():
    """Test user data"""
    return {
        "email": "test@example.com",
        "password": "TestPassword123!",
        "full_name": "Test User",
        "role": "doctor",
        "department": "Radiology"
    }

@pytest.fixture
def admin_user_data():
    """Admin user data"""
    return {
        "email": "admin@example.com",
        "password": "AdminPassword123!",
        "full_name": "Admin User",
        "role": "admin",
        "department": "IT"
    }

@pytest.fixture
def create_test_dicom():
    """Create test DICOM file"""
    def _create_dicom():
        # Создаем минимальный DICOM файл
        file_meta = pydicom.Dataset()
        file_meta.MediaStorageSOPClassUID = '1.2.840.10008.5.1.4.1.1.2'
        file_meta.MediaStorageSOPInstanceUID = '1.2.3.4.5.6.7.8.9'
        file_meta.ImplementationClassUID = '1.2.3.4'
        file_meta.TransferSyntaxUID = pydicom.uid.ExplicitVRLittleEndian
        
        ds = pydicom.Dataset()
        ds.file_meta = file_meta
        ds.PatientName = "Test^Patient"
        ds.PatientID = "12345"
        ds.StudyInstanceUID = "1.2.3.4.5"
        ds.SeriesInstanceUID = "1.2.3.4.5.6"
        ds.SOPInstanceUID = "1.2.3.4.5.6.7"
        ds.Modality = "CT"
        ds.StudyDate = "20240101"
        ds.StudyDescription = "Test Study"
        
        # Добавляем пиксельные данные
        ds.Rows = 64
        ds.Columns = 64
        ds.BitsAllocated = 16
        ds.BitsStored = 16
        ds.HighBit = 15
        ds.PixelRepresentation = 0
        ds.SamplesPerPixel = 1
        ds.PhotometricInterpretation = "MONOCHROME2"
        ds.PixelData = np.random.randint(0, 65535, size=(64, 64), dtype=np.uint16).tobytes()
        
        # Сохраняем в bytes buffer
        buffer = io.BytesIO()
        pydicom.dcmwrite(buffer, ds)
        buffer.seek(0)
        return buffer
    
    return _create_dicom

# =================== AUTH TESTS ===================

@pytest.mark.asyncio
class TestAuth:
    """Тестирование аутентификации"""
    
    async def test_register_user(self, async_client: AsyncClient, test_user_data):
        """Тест регистрации нового пользователя"""
        response = await async_client.post(
            f"{settings.API_V1_STR}/auth/register",
            json=test_user_data
        )
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == test_user_data["email"]
        assert "id" in data
        assert "password" not in data
    
    async def test_register_duplicate_user(self, async_client: AsyncClient, test_user_data):
        """Тест регистрации дубликата пользователя"""
        # Первая регистрация
        await async_client.post(f"{settings.API_V1_STR}/auth/register", json=test_user_data)
        
        # Попытка повторной регистрации
        response = await async_client.post(
            f"{settings.API_V1_STR}/auth/register",
            json=test_user_data
        )
        assert response.status_code == 400
        assert "already registered" in response.json()["message"].lower()
    
    async def test_login_success(self, async_client: AsyncClient, test_user_data):
        """Тест успешного входа"""
        # Регистрация
        await async_client.post(f"{settings.API_V1_STR}/auth/register", json=test_user_data)
        
        # Вход
        response = await async_client.post(
            f"{settings.API_V1_STR}/auth/login",
            data={
                "username": test_user_data["email"],
                "password": test_user_data["password"]
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
    
    async def test_login_invalid_password(self, async_client: AsyncClient, test_user_data):
        """Тест входа с неверным паролем"""
        # Регистрация
        await async_client.post(f"{settings.API_V1_STR}/auth/register", json=test_user_data)
        
        # Попытка входа с неверным паролем
        response = await async_client.post(
            f"{settings.API_V1_STR}/auth/login",
            data={
                "username": test_user_data["email"],
                "password": "WrongPassword123!"
            }
        )
        assert response.status_code == 401
        assert "incorrect" in response.json()["message"].lower()
    
    async def test_refresh_token(self, async_client: AsyncClient, test_user_data):
        """Тест обновления токена"""
        # Регистрация и вход
        await async_client.post(f"{settings.API_V1_STR}/auth/register", json=test_user_data)
        login_response = await async_client.post(
            f"{settings.API_V1_STR}/auth/login",
            data={
                "username": test_user_data["email"],
                "password": test_user_data["password"]
            }
        )
        refresh_token = login_response.json()["refresh_token"]
        
        # Обновление токена
        response = await async_client.post(
            f"{settings.API_V1_STR}/auth/refresh",
            json={"refresh_token": refresh_token}
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
    
    async def test_logout(self, async_client: AsyncClient, test_user_data):
        """Тест выхода из системы"""
        # Регистрация и вход
        await async_client.post(f"{settings.API_V1_STR}/auth/register", json=test_user_data)
        login_response = await async_client.post(
            f"{settings.API_V1_STR}/auth/login",
            data={
                "username": test_user_data["email"],
                "password": test_user_data["password"]
            }
        )
        token = login_response.json()["access_token"]
        
        # Выход
        response = await async_client.post(
            f"{settings.API_V1_STR}/auth/logout",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        assert response.json()["message"] == "Successfully logged out"

# =================== USER TESTS ===================

@pytest.mark.asyncio
class TestUsers:
    """Тестирование управления пользователями"""
    
    async def test_get_current_user(self, async_client: AsyncClient, test_user_data):
        """Тест получения текущего пользователя"""
        # Регистрация и вход
        await async_client.post(f"{settings.API_V1_STR}/auth/register", json=test_user_data)
        login_response = await async_client.post(
            f"{settings.API_V1_STR}/auth/login",
            data={
                "username": test_user_data["email"],
                "password": test_user_data["password"]
            }
        )
        token = login_response.json()["access_token"]
        
        # Получение текущего пользователя
        response = await async_client.get(
            f"{settings.API_V1_STR}/users/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == test_user_data["email"]
        assert data["full_name"] == test_user_data["full_name"]
    
    async def test_update_user_profile(self, async_client: AsyncClient, test_user_data):
        """Тест обновления профиля пользователя"""
        # Регистрация и вход
        await async_client.post(f"{settings.API_V1_STR}/auth/register", json=test_user_data)
        login_response = await async_client.post(
            f"{settings.API_V1_STR}/auth/login",
            data={
                "username": test_user_data["email"],
                "password": test_user_data["password"]
            }
        )
        token = login_response.json()["access_token"]
        
        # Обновление профиля
        update_data = {
            "full_name": "Updated Name",
            "department": "Updated Department"
        }
        response = await async_client.put(
            f"{settings.API_V1_STR}/users/me",
            json=update_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["full_name"] == update_data["full_name"]
        assert data["department"] == update_data["department"]
    
    async def test_change_password(self, async_client: AsyncClient, test_user_data):
        """Тест смены пароля"""
        # Регистрация и вход
        await async_client.post(f"{settings.API_V1_STR}/auth/register", json=test_user_data)
        login_response = await async_client.post(
            f"{settings.API_V1_STR}/auth/login",
            data={
                "username": test_user_data["email"],
                "password": test_user_data["password"]
            }
        )
        token = login_response.json()["access_token"]
        
        # Смена пароля
        new_password = "NewPassword123!"
        response = await async_client.post(
            f"{settings.API_V1_STR}/users/change-password",
            json={
                "current_password": test_user_data["password"],
                "new_password": new_password
            },
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        
        # Проверка входа с новым паролем
        login_response = await async_client.post(
            f"{settings.API_V1_STR}/auth/login",
            data={
                "username": test_user_data["email"],
                "password": new_password
            }
        )
        assert login_response.status_code == 200
    
    async def test_list_users_admin(self, async_client: AsyncClient, admin_user_data, test_user_data):
        """Тест получения списка пользователей (админ)"""
        # Регистрация обычного пользователя
        await async_client.post(f"{settings.API_V1_STR}/auth/register", json=test_user_data)
        
        # Регистрация и вход админа
        await async_client.post(f"{settings.API_V1_STR}/auth/register", json=admin_user_data)
        login_response = await async_client.post(
            f"{settings.API_V1_STR}/auth/login",
            data={
                "username": admin_user_data["email"],
                "password": admin_user_data["password"]
            }
        )
        token = login_response.json()["access_token"]
        
        # Получение списка пользователей
        response = await async_client.get(
            f"{settings.API_V1_STR}/users/",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 2
        emails = [user["email"] for user in data]
        assert test_user_data["email"] in emails
        assert admin_user_data["email"] in emails

# =================== UPLOAD TESTS ===================

@pytest.mark.asyncio
class TestUpload:
    """Тестирование загрузки файлов"""
    
    async def test_upload_dicom_file(self, async_client: AsyncClient, test_user_data, create_test_dicom):
        """Тест загрузки DICOM файла"""
        # Регистрация и вход
        await async_client.post(f"{settings.API_V1_STR}/auth/register", json=test_user_data)
        login_response = await async_client.post(
            f"{settings.API_V1_STR}/auth/login",
            data={
                "username": test_user_data["email"],
                "password": test_user_data["password"]
            }
        )
        token = login_response.json()["access_token"]
        
        # Создание DICOM файла
        dicom_buffer = create_test_dicom()
        
        # Загрузка файла
        response = await async_client.post(
            f"{settings.API_V1_STR}/upload/dicom",
            files={"file": ("test.dcm", dicom_buffer, "application/dicom")},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "study_id" in data
        assert data["status"] == "success"
        assert data["file_name"] == "test.dcm"
    
    async def test_upload_multiple_dicom_files(self, async_client: AsyncClient, test_user_data, create_test_dicom):
        """Тест загрузки нескольких DICOM файлов"""
        # Регистрация и вход
        await async_client.post(f"{settings.API_V1_STR}/auth/register", json=test_user_data)
        login_response = await async_client.post(
            f"{settings.API_V1_STR}/auth/login",
            data={
                "username": test_user_data["email"],
                "password": test_user_data["password"]
            }
        )
        token = login_response.json()["access_token"]
        
        # Создание нескольких DICOM файлов
        files = [
            ("files", ("test1.dcm", create_test_dicom(), "application/dicom")),
            ("files", ("test2.dcm", create_test_dicom(), "application/dicom")),
            ("files", ("test3.dcm", create_test_dicom(), "application/dicom"))
        ]
        
        # Загрузка файлов
        response = await async_client.post(
            f"{settings.API_V1_STR}/upload/dicom/batch",
            files=files,
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["total_files"] == 3
        assert data["successful_uploads"] == 3
        assert len(data["results"]) == 3
    
    async def test_upload_invalid_file(self, async_client: AsyncClient, test_user_data):
        """Тест загрузки невалидного файла"""
        # Регистрация и вход
        await async_client.post(f"{settings.API_V1_STR}/auth/register", json=test_user_data)
        login_response = await async_client.post(
            f"{settings.API_V1_STR}/auth/login",
            data={
                "username": test_user_data["email"],
                "password": test_user_data["password"]
            }
        )
        token = login_response.json()["access_token"]
        
        # Создание обычного изображения (не DICOM)
        img = Image.new('RGB', (100, 100), color='red')
        img_buffer = io.BytesIO()
        img.save(img_buffer, format='PNG')
        img_buffer.seek(0)
        
        # Попытка загрузки
        response = await async_client.post(
            f"{settings.API_V1_STR}/upload/dicom",
            files={"file": ("test.png", img_buffer, "image/png")},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 400
        assert "Invalid DICOM" in response.json()["message"]
    
    async def test_get_upload_status(self, async_client: AsyncClient, test_user_data, create_test_dicom):
        """Тест получения статуса загрузки"""
        # Регистрация и вход
        await async_client.post(f"{settings.API_V1_STR}/auth/register", json=test_user_data)
        login_response = await async_client.post(
            f"{settings.API_V1_STR}/auth/login",
            data={
                "username": test_user_data["email"],
                "password": test_user_data["password"]
            }
        )
        token = login_response.json()["access_token"]
        
        # Загрузка файла
        dicom_buffer = create_test_dicom()
        upload_response = await async_client.post(
            f"{settings.API_V1_STR}/upload/dicom",
            files={"file": ("test.dcm", dicom_buffer, "application/dicom")},
            headers={"Authorization": f"Bearer {token}"}
        )
        upload_id = upload_response.json().get("upload_id")
        
        # Получение статуса
        response = await async_client.get(
            f"{settings.API_V1_STR}/upload/status/{upload_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["upload_id"] == upload_id
        assert data["status"] in ["completed", "processing"]

# =================== STUDIES TESTS ===================

@pytest.mark.asyncio
class TestStudies:
    """Тестирование работы с исследованиями"""
    
    async def test_list_studies(self, async_client: AsyncClient, test_user_data, create_test_dicom):
        """Тест получения списка исследований"""
        # Регистрация и вход
        await async_client.post(f"{settings.API_V1_STR}/auth/register", json=test_user_data)
        login_response = await async_client.post(
            f"{settings.API_V1_STR}/auth/login",
            data={
                "username": test_user_data["email"],
                "password": test_user_data["password"]
            }
        )
        token = login_response.json()["access_token"]
        
        # Загрузка DICOM файла
        dicom_buffer = create_test_dicom()
        await async_client.post(
            f"{settings.API_V1_STR}/upload/dicom",
            files={"file": ("test.dcm", dicom_buffer, "application/dicom")},
            headers={"Authorization": f"Bearer {token}"}
        )
        
        # Получение списка исследований
        response = await async_client.get(
            f"{settings.API_V1_STR}/studies/",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1
        assert "study_uid" in data[0]
        assert "patient_name" in data[0]
    
    async def test_get_study_by_id(self, async_client: AsyncClient, test_user_data, create_test_dicom):
        """Тест получения исследования по ID"""
        # Регистрация и вход
        await async_client.post(f"{settings.API_V1_STR}/auth/register", json=test_user_data)
        login_response = await async_client.post(
            f"{settings.API_V1_STR}/auth/login",
            data={
                "username": test_user_data["email"],
                "password": test_user_data["password"]
            }
        )
        token = login_response.json()["access_token"]
        
        # Загрузка DICOM файла
        dicom_buffer = create_test_dicom()
        upload_response = await async_client.post(
            f"{settings.API_V1_STR}/upload/dicom",
            files={"file": ("test.dcm", dicom_buffer, "application/dicom")},
            headers={"Authorization": f"Bearer {token}"}
        )
        study_id = upload_response.json()["study_id"]
        
        # Получение исследования
        response = await async_client.get(
            f"{settings.API_V1_STR}/studies/{study_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == study_id
        assert "series" in data
        assert "metadata" in data
    
    async def test_search_studies(self, async_client: AsyncClient, test_user_data, create_test_dicom):
        """Тест поиска исследований"""
        # Регистрация и вход
        await async_client.post(f"{settings.API_V1_STR}/auth/register", json=test_user_data)
        login_response = await async_client.post(
            f"{settings.API_V1_STR}/auth/login",
            data={
                "username": test_user_data["email"],
                "password": test_user_data["password"]
            }
        )
        token = login_response.json()["access_token"]
        
        # Загрузка DICOM файла
        dicom_buffer = create_test_dicom()
        await async_client.post(
            f"{settings.API_V1_STR}/upload/dicom",
            files={"file": ("test.dcm", dicom_buffer, "application/dicom")},
            headers={"Authorization": f"Bearer {token}"}
        )
        
        # Поиск по имени пациента
        response = await async_client.get(
            f"{settings.API_V1_STR}/studies/search?patient_name=Test",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1
        assert "Test" in data[0]["patient_name"]
    
    async def test_delete_study(self, async_client: AsyncClient, admin_user_data, create_test_dicom):
        """Тест удаления исследования"""
        # Регистрация и вход админа
        await async_client.post(f"{settings.API_V1_STR}/auth/register", json=admin_user_data)
        login_response = await async_client.post(
            f"{settings.API_V1_STR}/auth/login",
            data={
                "username": admin_user_data["email"],
                "password": admin_user_data["password"]
            }
        )
        token = login_response.json()["access_token"]
        
        # Загрузка DICOM файла
        dicom_buffer = create_test_dicom()
        upload_response = await async_client.post(
            f"{settings.API_V1_STR}/upload/dicom",
            files={"file": ("test.dcm", dicom_buffer, "application/dicom")},
            headers={"Authorization": f"Bearer {token}"}
        )
        study_id = upload_response.json()["study_id"]
        
        # Удаление исследования
        response = await async_client.delete(
            f"{settings.API_V1_STR}/studies/{study_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        assert response.json()["message"] == "Study deleted successfully"
        
        # Проверка, что исследование удалено
        response = await async_client.get(
            f"{settings.API_V1_STR}/studies/{study_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 404

# =================== PERFORMANCE TESTS ===================

@pytest.mark.asyncio
@pytest.mark.performance
class TestPerformance:
    """Тесты производительности"""
    
    async def test_concurrent_uploads(self, async_client: AsyncClient, test_user_data, create_test_dicom):
        """Тест одновременной загрузки нескольких файлов"""
        # Регистрация и вход
        await async_client.post(f"{settings.API_V1_STR}/auth/register", json=test_user_data)
        login_response = await async_client.post(
            f"{settings.API_V1_STR}/auth/login",
            data={
                "username": test_user_data["email"],
                "password": test_user_data["password"]
            }
        )
        token = login_response.json()["access_token"]
        
        # Создание задач для одновременной загрузки
        async def upload_file(index):
            dicom_buffer = create_test_dicom()
            response = await async_client.post(
                f"{settings.API_V1_STR}/upload/dicom",
                files={"file": (f"test_{index}.dcm", dicom_buffer, "application/dicom")},
                headers={"Authorization": f"Bearer {token}"}
            )
            return response.status_code == 200
        
        # Запуск 10 одновременных загрузок
        tasks = [upload_file(i) for i in range(10)]
        results = await asyncio.gather(*tasks)
        
        assert all(results), "Not all uploads were successful"
    
    @pytest.mark.timeout(60)
    async def test_large_file_upload(self, async_client: AsyncClient, test_user_data):
        """Тест загрузки большого файла"""
        # Регистрация и вход
        await async_client.post(f"{settings.API_V1_STR}/auth/register", json=test_user_data)
        login_response = await async_client.post(
            f"{settings.API_V1_STR}/auth/login",
            data={
                "username": test_user_data["email"],
                "password": test_user_data["password"]
            }
        )
        token = login_response.json()["access_token"]
        
        # Создание большого DICOM файла
        file_meta = pydicom.Dataset()
        file_meta.MediaStorageSOPClassUID = '1.2.840.10008.5.1.4.1.1.2'
        file_meta.MediaStorageSOPInstanceUID = '1.2.3.4.5.6.7.8.9'
        file_meta.ImplementationClassUID = '1.2.3.4'
        file_meta.TransferSyntaxUID = pydicom.uid.ExplicitVRLittleEndian
        
        ds = pydicom.Dataset()
        ds.file_meta = file_meta
        ds.PatientName = "Large^File^Test"
        ds.PatientID = "99999"
        ds.StudyInstanceUID = "1.2.3.4.5.large"
        ds.SeriesInstanceUID = "1.2.3.4.5.6.large"
        ds.SOPInstanceUID = "1.2.3.4.5.6.7.large"
        ds.Modality = "CT"
        
        # Большие пиксельные данные (уменьшено для тестов)
        ds.Rows = 512
        ds.Columns = 512
        ds.BitsAllocated = 16
        ds.BitsStored = 16
        ds.HighBit = 15
        ds.PixelRepresentation = 0
        ds.SamplesPerPixel = 1
        ds.PhotometricInterpretation = "MONOCHROME2"
        ds.PixelData = np.random.randint(0, 65535, size=(512, 512), dtype=np.uint16).tobytes()