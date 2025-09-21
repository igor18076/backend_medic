# CRUD операции пользователя
from typing import Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import or_

from ..models.user import User, UserRole
from ..schemas.user import UserCreate, UserUpdate
from ..core.security import get_password_hash


class UserCRUD:
    def create(self, db: Session, *, obj_in: UserCreate) -> User:
        """Создание нового пользователя"""
        db_obj = User(
            email=obj_in.email,
            username=obj_in.username,
            full_name=obj_in.full_name,
            hashed_password=get_password_hash(obj_in.password),
            role=obj_in.role,
            is_active=obj_in.is_active,
        )
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def get(self, db: Session, id: int) -> Optional[User]:
        """Получение пользователя по ID"""
        return db.query(User).filter(User.id == id).first()

    def get_by_email(self, db: Session, *, email: str) -> Optional[User]:
        """Получение пользователя по email"""
        return db.query(User).filter(User.email == email).first()

    def get_by_username(self, db: Session, *, username: str) -> Optional[User]:
        """Получение пользователя по username"""
        return db.query(User).filter(User.username == username).first()

    def get_by_email_or_username(self, db: Session, *, identifier: str) -> Optional[User]:
        """Получение пользователя по email или username"""
        return db.query(User).filter(
            or_(User.email == identifier, User.username == identifier)
        ).first()

    def get_multi(
        self, db: Session, *, skip: int = 0, limit: int = 100
    ) -> List[User]:
        """Получение списка пользователей"""
        return db.query(User).offset(skip).limit(limit).all()

    def update(
        self, db: Session, *, db_obj: User, obj_in: UserUpdate
    ) -> User:
        """Обновление пользователя"""
        update_data = obj_in.model_dump(exclude_unset=True)
        
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def update_password(self, db: Session, *, db_obj: User, new_password: str) -> User:
        """Обновление пароля пользователя"""
        db_obj.hashed_password = get_password_hash(new_password)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def deactivate(self, db: Session, *, id: int) -> Optional[User]:
        """Деактивация пользователя"""
        db_obj = self.get(db, id=id)
        if db_obj:
            db_obj.is_active = False
            db.add(db_obj)
            db.commit()
            db.refresh(db_obj)
        return db_obj

    def activate(self, db: Session, *, id: int) -> Optional[User]:
        """Активация пользователя"""
        db_obj = self.get(db, id=id)
        if db_obj:
            db_obj.is_active = True
            db.add(db_obj)
            db.commit()
            db.refresh(db_obj)
        return db_obj

    def is_admin(self, user: User) -> bool:
        """Проверка, является ли пользователь администратором"""
        return user.role == UserRole.ADMIN

    def is_doctor_or_above(self, user: User) -> bool:
        """Проверка, является ли пользователь врачом или выше"""
        return user.role in [UserRole.ADMIN, UserRole.DOCTOR, UserRole.RADIOLOGIST]


# Создаем экземпляр для использования
user = UserCRUD()