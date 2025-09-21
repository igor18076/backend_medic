# app/__init__.py
"""Medical Web Service - Backend для медицинского веб-сервиса"""

# app/models/__init__.py
from .user import User, UserRole
from .study import Study, StudyStatus
from .dicom_file import DicomFile

__all__ = ["User", "UserRole", "Study", "StudyStatus", "DicomFile"]

# app/schemas/__init__.py
from .user import User, UserCreate, UserUpdate, UserProfile
from .auth import Token, LoginRequest, RegisterRequest
from .study import Study, StudyCreate, StudyUpdate, StudyList
from .dicom_file import DicomFile, DicomFileCreate, DicomMetadata

__all__ = [
    "User", "UserCreate", "UserUpdate", "UserProfile",
    "Token", "LoginRequest", "RegisterRequest", 
    "Study", "StudyCreate", "StudyUpdate", "StudyList",
    "DicomFile", "DicomFileCreate", "DicomMetadata"
]

# app/crud/__init__.py
from .user import user
from .study import study
from .dicom_file import dicom_file

__all__ = ["user", "study", "dicom_file"]

# app/api/__init__.py
from . import auth, users, studies, upload

__all__ = ["auth", "users", "studies", "upload"]

# app/core/__init__.py
from . import security, dicom_utils, storage

__all__ = ["security", "dicom_utils", "storage"]