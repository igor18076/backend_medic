# API роутер для загрузки файлов
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
import tempfile
import os

from ..database import get_db
from ..schemas.user import User
from ..schemas.study import StudyCreate
from ..schemas.dicom_file import DicomFile, DicomFileCreate
from ..core.security import get_current_active_user
from ..core.dicom_utils import (
    validate_dicom_file, 
    extract_dicom_metadata, 
    is_dicom_file_valid_for_processing
)
from ..core.storage import storage
from ..crud.study import study as study_crud
from ..crud.dicom_file import dicom_file as dicom_file_crud
from ..config import settings

router = APIRouter()


@router.post("/dicom", response_model=List[DicomFile])
async def upload_dicom_files(
    files: List[UploadFile] = File(...),
    study_id: int = Form(None),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Загрузка DICOM файлов"""
    
    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No files provided"
        )
    
    uploaded_files = []
    created_study = None
    
    try:
        for file in files:
            # Проверяем размер файла
            if file.size > settings.MAX_UPLOAD_SIZE:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"File {file.filename} is too large. Max size: {settings.MAX_UPLOAD_SIZE} bytes"
                )
            
            # Проверяем тип файла
            if not file.content_type.startswith('application/') and not file.filename.lower().endswith('.dcm'):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"File {file.filename} is not a valid DICOM file"
                )
            
            # Создаем временный файл для проверки
            with tempfile.NamedTemporaryFile(delete=False, suffix='.dcm') as temp_file:
                content = await file.read()
                temp_file.write(content)
                temp_file_path = temp_file.name
            
            try:
                # Валидируем DICOM файл
                if not validate_dicom_file(temp_file_path):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"File {file.filename} is not a valid DICOM file"
                    )
                
                if not is_dicom_file_valid_for_processing(temp_file_path):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"File {file.filename} is missing required DICOM tags"
                    )
                
                # Извлекаем метаданные
                metadata = extract_dicom_metadata(temp_file_path)
                if not metadata:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Unable to extract metadata from {file.filename}"
                    )
                
                # Проверяем, не существует ли уже файл с таким SOP Instance UID
                existing_file = dicom_file_crud.get_by_sop_uid(
                    db, sop_instance_uid=metadata.sop_instance_uid
                )
                if existing_file:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"File with SOP Instance UID {metadata.sop_instance_uid} already exists"
                    )
                
                # Если study_id не указан, создаем новое исследование или ищем существующее
                if not study_id:
                    existing_study = study_crud.get_by_study_uid(
                        db, study_instance_uid=metadata.study_instance_uid
                    )
                    
                    if existing_study:
                        # Проверяем права доступа к существующему исследованию
                        if not study_crud.can_modify(existing_study, current_user):
                            raise HTTPException(
                                status_code=status.HTTP_403_FORBIDDEN,
                                detail="No permission to add files to this study"
                            )
                        study_id = existing_study.id
                    else:
                        # Создаем новое исследование
                        study_data = StudyCreate(
                            study_instance_uid=metadata.study_instance_uid,
                            patient_id=metadata.patient_id or "UNKNOWN",
                            patient_name=metadata.patient_name,
                            patient_birth_date=metadata.patient_birth_date,
                            patient_sex=metadata.patient_sex,
                            study_date=metadata.study_date,
                            study_time=metadata.study_time,
                            study_description=metadata.study_description,
                            modality=metadata.modality
                        )
                        created_study = study_crud.create(
                            db, obj_in=study_data, created_by=current_user.id
                        )
                        study_id = created_study.id
                else:
                    # Проверяем существование указанного исследования
                    study = study_crud.get(db, id=study_id)
                    if not study:
                        raise HTTPException(
                            status_code=status.HTTP_404_NOT_FOUND,
                            detail="Study not found"
                        )
                    
                    # Проверяем права доступа
                    if not study_crud.can_modify(study, current_user):
                        raise HTTPException(
                            status_code=status.HTTP_403_FORBIDDEN,
                            detail="No permission to add files to this study"
                        )
                
                # Генерируем уникальное имя файла
                stored_filename = storage.generate_filename(file.filename)
                
                # Сохраняем файл в хранилище
                file.file.seek(0)  # Возвращаемся в начало файла
                file_path = storage.save_file(
                    file.file, 
                    stored_filename, 
                    subfolder=f"studies/{study_id}"
                )
                
                # Создаем запись в базе данных
                dicom_file_data = DicomFileCreate(
                    study_id=study_id,
                    original_filename=file.filename,
                    stored_filename=stored_filename,
                    file_path=file_path,
                    file_size=file.size,
                    content_type=file.content_type or "application/dicom",
                    sop_instance_uid=metadata.sop_instance_uid,
                    series_instance_uid=metadata.series_instance_uid,
                    instance_number=metadata.instance_number,
                    series_number=metadata.series_number,
                    image_type=metadata.image_type,
                    slice_thickness=metadata.slice_thickness,
                    pixel_spacing=metadata.pixel_spacing,
                    rows=metadata.rows,
                    columns=metadata.columns
                )
                
                db_file = dicom_file_crud.create(db, obj_in=dicom_file_data)
                uploaded_files.append(db_file)
                
            finally:
                # Удаляем временный файл
                if os.path.exists(temp_file_path):
                    os.unlink(temp_file_path)
        
        return uploaded_files
        
    except HTTPException:
        # Если произошла ошибка, удаляем уже загруженные файлы
        for uploaded_file in uploaded_files:
            try:
                storage.delete_file(uploaded_file.file_path)
                dicom_file_crud.delete(db, id=uploaded_file.id)
            except Exception:
                pass
        
        # Удаляем созданное исследование, если оно было создано
        if created_study and not uploaded_files:
            try:
                study_crud.delete(db, id=created_study.id)
            except Exception:
                pass
        
        raise


@router.get("/studies/{study_id}/files", response_model=List[DicomFile])
async def get_study_files(
    study_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Получение списка файлов исследования"""
    
    study = study_crud.get(db, id=study_id)
    if not study:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Study not found"
        )
    
    # Проверяем права доступа
    if not study_crud.can_access(study, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    files = dicom_file_crud.get_by_study(db, study_id=study_id)
    return files


@router.delete("/files/{file_id}")
async def delete_dicom_file(
    file_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Удаление DICOM файла"""
    
    file = dicom_file_crud.get(db, id=file_id)
    if not file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    # Проверяем права доступа к исследованию
    study = study_crud.get(db, id=file.study_id)
    if not study or not study_crud.can_modify(study, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    # Удаляем файл из хранилища
    if not storage.delete_file(file.file_path):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete file from storage"
        )
    
    # Удаляем запись из базы данных
    dicom_file_crud.delete(db, id=file_id)
    
    return {"message": "File deleted successfully"}