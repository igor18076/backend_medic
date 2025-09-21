# CRUD операции DICOM файла
from typing import Optional, List
from sqlalchemy.orm import Session

from ..models.dicom_file import DicomFile
from ..schemas.dicom_file import DicomFileCreate, DicomFileUpdate


class DicomFileCRUD:
    def create(self, db: Session, *, obj_in: DicomFileCreate) -> DicomFile:
        """Создание записи о DICOM файле"""
        db_obj = DicomFile(
            study_id=obj_in.study_id,
            original_filename=obj_in.original_filename,
            stored_filename=obj_in.stored_filename,
            file_path=obj_in.file_path,
            file_size=obj_in.file_size,
            content_type=obj_in.content_type,
            sop_instance_uid=obj_in.sop_instance_uid,
            series_instance_uid=obj_in.series_instance_uid,
            instance_number=obj_in.instance_number,
            series_number=obj_in.series_number,
            image_type=obj_in.image_type,
            slice_thickness=obj_in.slice_thickness,
            pixel_spacing=obj_in.pixel_spacing,
            rows=obj_in.rows,
            columns=obj_in.columns,
        )
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def get(self, db: Session, id: int) -> Optional[DicomFile]:
        """Получение DICOM файла по ID"""
        return db.query(DicomFile).filter(DicomFile.id == id).first()

    def get_by_sop_uid(self, db: Session, *, sop_instance_uid: str) -> Optional[DicomFile]:
        """Получение DICOM файла по SOP Instance UID"""
        return db.query(DicomFile).filter(
            DicomFile.sop_instance_uid == sop_instance_uid
        ).first()

    def get_by_study(self, db: Session, *, study_id: int) -> List[DicomFile]:
        """Получение всех DICOM файлов исследования"""
        return db.query(DicomFile).filter(DicomFile.study_id == study_id).all()

    def get_by_series(
        self, db: Session, *, study_id: int, series_instance_uid: str
    ) -> List[DicomFile]:
        """Получение файлов серии"""
        return db.query(DicomFile).filter(
            DicomFile.study_id == study_id,
            DicomFile.series_instance_uid == series_instance_uid
        ).order_by(DicomFile.instance_number).all()

    def get_series_list(self, db: Session, *, study_id: int) -> List[dict]:
        """Получение списка серий в исследовании"""
        result = db.query(
            DicomFile.series_instance_uid,
            DicomFile.series_number
        ).filter(
            DicomFile.study_id == study_id,
            DicomFile.series_instance_uid.isnot(None)
        ).distinct().all()
        
        return [
            {
                "series_instance_uid": row.series_instance_uid,
                "series_number": row.series_number
            }
            for row in result
        ]

    def update(
        self, db: Session, *, db_obj: DicomFile, obj_in: DicomFileUpdate
    ) -> DicomFile:
        """Обновление DICOM файла"""
        update_data = obj_in.model_dump(exclude_unset=True)
        
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def delete(self, db: Session, *, id: int) -> Optional[DicomFile]:
        """Удаление DICOM файла"""
        obj = db.query(DicomFile).get(id)
        if obj:
            db.delete(obj)
            db.commit()
        return obj

    def delete_by_study(self, db: Session, *, study_id: int) -> int:
        """Удаление всех файлов исследования"""
        count = db.query(DicomFile).filter(DicomFile.study_id == study_id).count()
        db.query(DicomFile).filter(DicomFile.study_id == study_id).delete()
        db.commit()
        return count

    def get_study_statistics(self, db: Session, *, study_id: int) -> dict:
        """Получение статистики по файлам исследования"""
        files = self.get_by_study(db, study_id=study_id)
        
        if not files:
            return {
                "total_files": 0,
                "total_size": 0,
                "series_count": 0,
                "modalities": []
            }
        
        # Подсчет статистики
        total_size = sum(f.file_size for f in files)
        series_count = len(set(f.series_instance_uid for f in files if f.series_instance_uid))
        
        return {
            "total_files": len(files),
            "total_size": total_size,
            "series_count": series_count,
            "files": len(files)
        }


# Создаем экземпляр для использования
dicom_file = DicomFileCRUD()