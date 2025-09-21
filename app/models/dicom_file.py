# SQLAlchemy модель DICOM файла
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, BigInteger
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from ..database import Base


class DicomFile(Base):
    __tablename__ = "dicom_files"

    id = Column(Integer, primary_key=True, index=True)
    
    # Связь с исследованием
    study_id = Column(Integer, ForeignKey("studies.id"), nullable=False)
    
    # Информация о файле
    original_filename = Column(String, nullable=False)
    stored_filename = Column(String, nullable=False)  # UUID имя для хранения
    file_path = Column(String, nullable=False)  # Путь к файлу
    file_size = Column(BigInteger, nullable=False)  # Размер в байтах
    content_type = Column(String, default="application/dicom")
    
    # DICOM метаданные
    sop_instance_uid = Column(String, unique=True, index=True, nullable=False)
    series_instance_uid = Column(String, index=True, nullable=True)
    instance_number = Column(Integer, nullable=True)
    series_number = Column(Integer, nullable=True)
    
    # Дополнительные метаданные
    image_type = Column(String, nullable=True)
    slice_thickness = Column(String, nullable=True)
    pixel_spacing = Column(String, nullable=True)
    rows = Column(Integer, nullable=True)
    columns = Column(Integer, nullable=True)
    
    # Временные метки
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Связи
    study = relationship("Study", back_populates="dicom_files")