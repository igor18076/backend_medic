from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime


# Базовая схема
class DicomFileBase(BaseModel):
    original_filename: str
    stored_filename: str
    file_path: str
    file_size: int
    content_type: str = "application/dicom"
    sop_instance_uid: str
    series_instance_uid: Optional[str] = None
    instance_number: Optional[int] = None
    series_number: Optional[int] = None
    image_type: Optional[str] = None
    slice_thickness: Optional[str] = None
    pixel_spacing: Optional[str] = None
    rows: Optional[int] = None
    columns: Optional[int] = None


class DicomFileCreate(DicomFileBase):
    study_id: int


class DicomFileUpdate(BaseModel):
    original_filename: Optional[str] = None
    series_instance_uid: Optional[str] = None
    instance_number: Optional[int] = None
    series_number: Optional[int] = None
    image_type: Optional[str] = None
    slice_thickness: Optional[str] = None
    pixel_spacing: Optional[str] = None
    rows: Optional[int] = None
    columns: Optional[int] = None


class DicomFileInDB(DicomFileBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    study_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None


class DicomFile(DicomFileInDB):
    pass


# Схема для загрузки файла
class DicomFileUpload(BaseModel):
    study_id: int
    filename: str


# Информация о DICOM метаданных для извлечения
class DicomMetadata(BaseModel):
    study_instance_uid: Optional[str] = None
    series_instance_uid: Optional[str] = None
    sop_instance_uid: Optional[str] = None
    patient_id: Optional[str] = None
    patient_name: Optional[str] = None
    patient_birth_date: Optional[str] = None
    patient_sex: Optional[str] = None
    study_date: Optional[str] = None
    study_time: Optional[str] = None
    study_description: Optional[str] = None
    modality: Optional[str] = None
    instance_number: Optional[int] = None
    series_number: Optional[int] = None
    image_type: Optional[str] = None
    slice_thickness: Optional[str] = None
    pixel_spacing: Optional[str] = None
    rows: Optional[int] = None
    columns: Optional[int] = None


# Схема для информации о серии
class SeriesInfo(BaseModel):
    series_instance_uid: str
    series_number: Optional[int] = None
    files_count: int = 0


# Статистика по исследованию
class StudyStatistics(BaseModel):
    total_files: int
    total_size: int
    series_count: int
    files: int