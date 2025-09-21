# Medical Web Service - Backend

Backend для медицинского веб-сервиса обработки DICOM изображений.

## 🏗️ Архитектура

- **FastAPI** - основной web framework
- **PostgreSQL** - база данных для метаданных
- **Local Storage / MinIO** - файловое хранилище
- **JWT** - аутентификация
- **SQLAlchemy** - ORM
- **Pydantic** - валидация данных

## 🚀 Быстрый старт

### 1. Клонирование и установка зависимостей

```bash
git clone <repository-url>
cd medical-web-service
pip install -r requirements.txt
```

### 2. Настройка окружения

Создайте файл `.env` на основе `.env.example`:

```bash
cp .env.example .env
```

Отредактируйте переменные в `.env` файле.

### 3. Запуск с Docker Compose (рекомендуется)

```bash
# Запуск всех сервисов
docker-compose up -d

# Инициализация базы данных
python scripts/init_db.py

# Просмотр логов
docker-compose logs -f app
```

### 4. Запуск без Docker

```bash
# Запуск PostgreSQL (требуется отдельная установка)
# Создание базы данных medical_db

# Инициализация базы данных
python scripts/init_db.py

# Запуск приложения
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## 📚 API Документация

После запуска приложения документация доступна по адресу:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🔑 Аутентификация

### Пользователи по умолчанию

После инициализации создаются:

- **Администратор**: `admin` / `admin123`
- **Врач**: `doctor` / `doctor123`

### Использование API

1. **Регистрация/Вход**:
   ```bash
   POST /api/v1/auth/login
   {
     "username": "admin",
     "password": "admin123"
   }
   ```

2. **Получение токена**:
   ```json
   {
     "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
     "token_type": "bearer"
   }
   ```

3. **Использование в заголовках**:
   ```
   Authorization: Bearer <access_token>
   ```

## 📁 Основные API endpoints

### Аутентификация
- `POST /api/v1/auth/register` - Регистрация
- `POST /api/v1/auth/login` - Вход
- `GET /api/v1/auth/me` - Текущий пользователь
- `POST /api/v1/auth/change-password` - Смена пароля

### Пользователи
- `GET /api/v1/users/me` - Профиль пользователя
- `PUT /api/v1/users/me` - Обновление профиля
- `GET /api/v1/users/` - Список пользователей (админ)

### Исследования
- `GET /api/v1/studies/` - Список исследований
- `POST /api/v1/studies/` - Создание исследования
- `GET /api/v1/studies/{id}` - Получение исследования
- `PUT /api/v1/studies/{id}` - Обновление исследования
- `DELETE /api/v1/studies/{id}` - Удаление исследования

### Загрузка файлов
- `POST /api/v1/upload/dicom` - Загрузка DICOM файлов
- `GET /api/v1/upload/studies/{id}/files` - Файлы исследования
- `DELETE /api/v1/upload/files/{id}` - Удаление файла

## 🗄️ Структура базы данных

### Пользователи (users)
- id, email, username, full_name
- hashed_password, role, is_active
- created_at, updated_at, last_login

### Исследования (studies)
- id, study_instance_uid, patient_id
- patient_name, study_date, modality
- status, created_by, created_at

### DICOM файлы (dicom_files)
- id, study_id, original_filename
- stored_filename, file_path, file_size
- sop_instance_uid, series_instance_uid
- метаданные изображения

## 🔧 Конфигурация

### Переменные окружения

```bash
# База данных
DATABASE_URL="postgresql://postgres:password@localhost:5432/medical_db"

# JWT
SECRET_KEY="your-secret-key"
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Файловое хранилище
STORAGE_TYPE="local"  # или "minio"
UPLOAD_DIR="./uploads"
MAX_UPLOAD_SIZE=104857600  # 100MB

# MinIO (опционально)
MINIO_ENDPOINT="localhost:9000"
MINIO_ACCESS_KEY="minioadmin"
MINIO_SECRET_KEY="minioadmin"
```

## 🧪 Тестирование

```bash
# Запуск тестов
pytest

# С покрытием
pytest --cov=app

# Только быстрые тесты
pytest -m "not slow"
```

## 📁 Структура проекта

```
medical-web-service/
├── app/                    # Основное приложение
│   ├── api/               # API роутеры
│   │   ├── auth.py       # Аутентификация
│   │   ├── users.py      # Пользователи
│   │   ├── studies.py    # Исследования
│   │   └── upload.py     # Загрузка файлов
│   ├── core/             # Бизнес логика
│   │   ├── security.py   # JWT, хеширование
│   │   ├── dicom_utils.py # DICOM обработка
│   │   └── storage.py    # Файловое хранилище
│   ├── crud/             # CRUD операции
│   │   ├── user.py
│   │   ├── study.py
│   │   └── dicom_file.py
│   ├── models/           # SQLAlchemy модели
│   │   ├── user.py
│   │   ├── study.py
│   │   └── dicom_file.py
│   ├── schemas/          # Pydantic схемы
│   │   ├── user.py
│   │   ├── auth.py
│   │   ├── study.py
│   │   └── dicom_file.py
│   ├── config.py         # Конфигурация
│   ├── database.py       # Настройка БД
│   └── main.py          # FastAPI приложение
├── scripts/              # Утилиты
│   └── init_db.py       # Инициализация БД
├── tests/               # Тесты
├── uploads/             # Загруженные файлы
├── docker-compose.yml   # Docker compose
├── Dockerfile          # Docker образ
├── requirements.txt    # Зависимости
└── .env               # Переменные окружения
```

## 🔍 Примеры использования

### Загрузка DICOM файлов

```bash
# Загрузка одного файла
curl -X POST "http://localhost:8000/api/v1/upload/dicom" \
  -H "Authorization: Bearer <token>" \
  -F "files=@example.dcm"

# Загрузка в существующее исследование
curl -X POST "http://localhost:8000/api/v1/upload/dicom" \
  -H "Authorization: Bearer <token>" \
  -F "files=@example.dcm" \
  -F "study_id=1"
```

### Получение исследований

```bash
# Список исследований
curl -X GET "http://localhost:8000/api/v1/studies/" \
  -H "Authorization: Bearer <token>"

# Поиск исследований
curl -X GET "http://localhost:8000/api/v1/studies/search?q=CT" \
  -H "Authorization: Bearer <token>"

# Исследования пациента
curl -X GET "http://localhost:8000/api/v1/studies/patient/12345" \
  -H "Authorization: Bearer <token>"
```

## 🚧 Следующие этапы разработки

### Phase 2 - Расширенный функционал
- [ ] Детальные метаданные DICOM
- [ ] Расширенный поиск и фильтрация  
- [ ] Теги и категории исследований
- [ ] Экспорт данных
- [ ] Аудит и логирование действий

### Phase 3 - Подготовка к ML
- [ ] Очереди задач (Celery)
- [ ] API для ML сервисов
- [ ] Предварительная обработка изображений
- [ ] Кэширование результатов

### Phase 4 - ML интеграция
- [ ] Сегментация изображений
- [ ] Анализ и диагностика
- [ ] Генерация отчетов
- [ ] Визуализация результатов

## 🔒 Безопасность

- JWT токены с истечением времени
- Хеширование паролей с bcrypt
- Валидация DICOM файлов
- Ограничения на размер файлов
- Проверка прав доступа к данным

## 📝 Логирование

Логи доступны в следующих местах:
- Консоль приложения
- Docker контейнер: `docker-compose logs app`
- Файлы (если настроено)

## 🤝 Разработка

### Добавление новых endpoints

1. Создайте новые схемы в `app/schemas/`
2. Добавьте CRUD операции в `app/crud/`
3. Создайте роутер в `app/api/`
4. Подключите в `app/main.py`

### Добавление новых моделей

1. Создайте модель в `app/models/`
2. Добавьте в `app/models/__init__.py`
3. Создайте соответствующие схемы
4. Добавьте CRUD операции

## 📞 Поддержка

При возникновении проблем:

1. Проверьте логи: `docker-compose logs app`
2. Убедитесь в правильности `.env` файла
3. Проверьте подключение к базе данных
4. Проверьте права доступа к папке uploads

## 📄 Лицензия

MIT License