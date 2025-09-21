# CRUD операции исследования
from typing import Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from ..models.study import Study, StudyStatus
from ..models.user import User, UserRole
from ..schemas.study import StudyCreate, StudyUpdate


class StudyCRUD:
    def create(self, db: Session, *, obj_in: StudyCreate, created_by: int) -> Study:
        """Создание нового исследования"""
        db_obj = Study(
            study_instance_uid=obj_in.study_instance_uid,
            patient_id=obj_in.patient_id,
            patient_name=obj_in.patient_name,
            patient_birth_date=obj_in.patient_birth_date,
            patient_sex=obj_in.patient_sex,
            study_date=obj_in.study_date,
            study_time=obj_in.study_time,
            study_description=obj_in.study_description,
            modality=obj_in.modality,
            created_by=created_by,
            status=StudyStatus.UPLOADED
        )
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def get(self, db: Session, id: int) -> Optional[Study]:
        """Получение исследования по ID"""
        return db.query(Study).filter(Study.id == id).first()

    def get_by_study_uid(self, db: Session, *, study_instance_uid: str) -> Optional[Study]:
        """Получение исследования по Study Instance UID"""
        return db.query(Study).filter(
            Study.study_instance_uid == study_instance_uid
        ).first()

    def get_multi(
        self, 
        db: Session, 
        *, 
        skip: int = 0, 
        limit: int = 100,
        current_user: User
    ) -> List[Study]:
        """Получение списка исследований с учетом прав доступа"""
        query = db.query(Study)
        
        # Если пользователь не админ, показываем только его исследования
        if current_user.role != UserRole.ADMIN:
            query = query.filter(Study.created_by == current_user.id)
        
        return query.offset(skip).limit(limit).all()

    def get_by_patient_id(
        self, 
        db: Session, 
        *, 
        patient_id: str, 
        current_user: User
    ) -> List[Study]:
        """Получение исследований по ID пациента"""
        query = db.query(Study).filter(Study.patient_id == patient_id)
        
        # Проверка прав доступа
        if current_user.role != UserRole.ADMIN:
            query = query.filter(Study.created_by == current_user.id)
        
        return query.all()

    def search(
        self,
        db: Session,
        *,
        query: str,
        current_user: User,
        skip: int = 0,
        limit: int = 100
    ) -> List[Study]:
        """Поиск исследований по различным полям"""
        search_query = db.query(Study).filter(
            or_(
                Study.patient_id.ilike(f"%{query}%"),
                Study.patient_name.ilike(f"%{query}%"),
                Study.study_description.ilike(f"%{query}%"),
                Study.modality.ilike(f"%{query}%")
            )
        )
        
        # Проверка прав доступа
        if current_user.role != UserRole.ADMIN:
            search_query = search_query.filter(Study.created_by == current_user.id)
        
        return search_query.offset(skip).limit(limit).all()

    def update(
        self, db: Session, *, db_obj: Study, obj_in: StudyUpdate
    ) -> Study:
        """Обновление исследования"""
        update_data = obj_in.model_dump(exclude_unset=True)
        
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def update_status(
        self, db: Session, *, db_obj: Study, status: StudyStatus
    ) -> Study:
        """Обновление статуса исследования"""
        db_obj.status = status
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def delete(self, db: Session, *, id: int) -> Optional[Study]:
        """Удаление исследования"""
        obj = db.query(Study).get(id)
        if obj:
            db.delete(obj)
            db.commit()
        return obj

    def can_access(self, study: Study, user: User) -> bool:
        """Проверка, может ли пользователь получить доступ к исследованию"""
        # Администраторы могут получить доступ ко всем исследованиям
        if user.role == UserRole.ADMIN:
            return True
        
        # Пользователи могут получить доступ только к своим исследованиям
        return study.created_by == user.id

    def can_modify(self, study: Study, user: User) -> bool:
        """Проверка, может ли пользователь изменить исследование"""
        # Пока что такие же права, как и для доступа
        return self.can_access(study, user)


# Создаем экземпляр для использования
study = StudyCRUD()