# SQLAlchemy модель исследования
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum

from ..database import Base


class StudyStatus(str, enum.Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ERROR = "error"


class Study(Base):
    __tablename__ = "studies"

    id = Column(Integer, primary_key=True, index=True)
    
    # DICOM метаданные
    study_instance_uid = Column(String, unique=True, index=True, nullable=False)
    patient_id = Column(String, index=True, nullable=False)
    patient_name = Column(String, nullable=True)
    patient_birth_date = Column(String, nullable=True)
    patient_sex = Column(String, nullable=True)
    
    # Информация об исследовании
    study_date = Column(String, nullable=True)
    study_time = Column(String, nullable=True)
    study_description = Column(Text, nullable=True)
    modality = Column(String, nullable=True)  # CT, MRI, X-Ray, etc.
    
    # Статус и метаданные системы
    status = Column(Enum(StudyStatus), default=StudyStatus.UPLOADED)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Временные метки
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Связи
    created_by_user = relationship("User", back_populates="studies")
    dicom_files = relationship("DicomFile", back_populates="study", cascade="all, delete-orphan")