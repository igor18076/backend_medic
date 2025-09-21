# Pydantic схема исследования
from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from datetime import datetime

from ..models.study import StudyStatus


# Базовые схемы
class StudyBase(BaseModel):
    study_instance_uid: str
    patient_id: str
    patient_name: Optional[str] = None
    patient_birth_date: Optional[str] = None
    patient_sex: Optional[str] = None
    study_date: Optional[str] = None
    study_time: Optional[str] = None
    study_description: Optional[str] = None
    modality: Optional[str] = None


class StudyCreate(StudyBase):
    pass


class StudyUpdate(BaseModel):
    patient_name: Optional[str] = None
    patient_birth_date: Optional[str] = None
    patient_sex: Optional[str] = None
    study_date: Optional[str] = None
    study_time: Optional[str] = None
    study_description: Optional[str] = None
    modality: Optional[str] = None
    status: Optional[StudyStatus] = None


# Схема для DICOM файла в ответе
class DicomFileInStudy(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    original_filename: str
    file_size: int
    sop_instance_uid: str
    series_instance_uid: Optional[str] = None
    instance_number: Optional[int] = None
    created_at: datetime


# Схема исследования в базе данных
class StudyInDB(StudyBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    status: StudyStatus
    created_by: int
    created_at: datetime
    updated_at: Optional[datetime] = None


# Схема для ответа API
class Study(StudyInDB):
    dicom_files: List[DicomFileInStudy] = []


# Краткая версия для списков
class StudyList(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    patient_id: str
    patient_name: Optional[str] = None
    study_date: Optional[str] = None
    study_description: Optional[str] = None
    modality: Optional[str] = None
    status: StudyStatus
    created_at: datetime
    files_count: Optional[int] = 0


# Схема для поиска
class StudySearch(BaseModel):
    query: str
    skip: int = 0
    limit: int = 100


# Ответ со списком исследований
class StudyListResponse(BaseModel):
    studies: List[StudyList]
    total: int
    skip: int
    limit: int