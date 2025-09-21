# API роутер для исследований
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..schemas.study import (
    Study, StudyCreate, StudyUpdate, StudyList, 
    StudyListResponse, StudySearch
)
from ..schemas.user import User
from ..schemas.dicom_file import StudyStatistics
from ..core.security import get_current_active_user
from ..crud.study import study as study_crud
from ..crud.dicom_file import dicom_file as dicom_file_crud

router = APIRouter()


@router.post("/", response_model=Study, status_code=status.HTTP_201_CREATED)
async def create_study(
    study_data: StudyCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Создание нового исследования"""
    
    # Проверяем, не существует ли уже исследование с таким Study Instance UID
    existing_study = study_crud.get_by_study_uid(
        db, study_instance_uid=study_data.study_instance_uid
    )
    if existing_study:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Study with this Study Instance UID already exists"
        )
    
    study = study_crud.create(db, obj_in=study_data, created_by=current_user.id)
    return study


@router.get("/", response_model=StudyListResponse)
async def read_studies(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Получение списка исследований"""
    
    studies = study_crud.get_multi(db, skip=skip, limit=limit, current_user=current_user)
    
    # Добавляем количество файлов для каждого исследования
    studies_with_count = []
    for study in studies:
        files_count = len(dicom_file_crud.get_by_study(db, study_id=study.id))
        study_dict = study.__dict__.copy()
        study_dict['files_count'] = files_count
        studies_with_count.append(StudyList(**study_dict))
    
    # Подсчитываем общее количество (упрощенная версия)
    total = len(studies)  # В реальной системе нужна отдельная функция подсчета
    
    return StudyListResponse(
        studies=studies_with_count,
        total=total,
        skip=skip,
        limit=limit
    )


@router.get("/search", response_model=StudyListResponse)
async def search_studies(
    q: str = Query(..., min_length=1),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Поиск исследований"""
    
    studies = study_crud.search(
        db, query=q, current_user=current_user, skip=skip, limit=limit
    )
    
    # Добавляем количество файлов
    studies_with_count = []
    for study in studies:
        files_count = len(dicom_file_crud.get_by_study(db, study_id=study.id))
        study_dict = study.__dict__.copy()
        study_dict['files_count'] = files_count
        studies_with_count.append(StudyList(**study_dict))
    
    total = len(studies)
    
    return StudyListResponse(
        studies=studies_with_count,
        total=total,
        skip=skip,
        limit=limit
    )


@router.get("/{study_id}", response_model=Study)
async def read_study(
    study_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Получение исследования по ID"""
    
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
    
    return study


@router.put("/{study_id}", response_model=Study)
async def update_study(
    study_id: int,
    study_update: StudyUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Обновление исследования"""
    
    study = study_crud.get(db, id=study_id)
    if not study:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Study not found"
        )
    
    # Проверяем права на изменение
    if not study_crud.can_modify(study, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    study = study_crud.update(db, db_obj=study, obj_in=study_update)
    return study


@router.delete("/{study_id}")
async def delete_study(
    study_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Удаление исследования"""
    
    study = study_crud.get(db, id=study_id)
    if not study:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Study not found"
        )
    
    # Проверяем права на удаление
    if not study_crud.can_modify(study, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    # Удаляем все связанные файлы
    dicom_file_crud.delete_by_study(db, study_id=study_id)
    
    # Удаляем исследование
    study_crud.delete(db, id=study_id)
    
    return {"message": "Study deleted successfully"}


@router.get("/{study_id}/statistics", response_model=StudyStatistics)
async def get_study_statistics(
    study_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Получение статистики по исследованию"""
    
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
    
    statistics = dicom_file_crud.get_study_statistics(db, study_id=study_id)
    return StudyStatistics(**statistics)


@router.get("/patient/{patient_id}", response_model=List[StudyList])
async def get_studies_by_patient(
    patient_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Получение всех исследований пациента"""
    
    studies = study_crud.get_by_patient_id(
        db, patient_id=patient_id, current_user=current_user
    )
    
    # Добавляем количество файлов
    studies_with_count = []
    for study in studies:
        files_count = len(dicom_file_crud.get_by_study(db, study_id=study.id))
        study_dict = study.__dict__.copy()
        study_dict['files_count'] = files_count
        studies_with_count.append(StudyList(**study_dict))
    
    return studies_with_count