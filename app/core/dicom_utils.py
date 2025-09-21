# DICOM обработка
import pydicom
from pydicom.errors import InvalidDicomError
from typing import Optional, Dict, Any
import logging

from ..schemas.dicom_file import DicomMetadata

logger = logging.getLogger(__name__)


def validate_dicom_file(file_path: str) -> bool:
    """Проверка, является ли файл валидным DICOM"""
    try:
        pydicom.dcmread(file_path, force=True)
        return True
    except InvalidDicomError:
        return False
    except Exception as e:
        logger.error(f"Error validating DICOM file {file_path}: {e}")
        return False


def extract_dicom_metadata(file_path: str) -> Optional[DicomMetadata]:
    """Извлечение метаданных из DICOM файла"""
    try:
        ds = pydicom.dcmread(file_path, force=True)
        
        # Безопасное извлечение значений с обработкой отсутствующих тегов
        def safe_get(tag, default=None):
            try:
                value = getattr(ds, tag, default)
                if value is None:
                    return default
                # Преобразуем в строку, если это не примитивный тип
                if hasattr(value, 'value'):
                    return str(value.value) if value.value is not None else default
                return str(value) if value != '' else default
            except Exception:
                return default
        
        def safe_get_int(tag, default=None):
            try:
                value = getattr(ds, tag, default)
                return int(value) if value is not None else default
            except (ValueError, TypeError):
                return default
        
        # Извлекаем основные метаданные
        metadata = DicomMetadata(
            # Основные UID'ы
            study_instance_uid=safe_get('StudyInstanceUID'),
            series_instance_uid=safe_get('SeriesInstanceUID'),
            sop_instance_uid=safe_get('SOPInstanceUID'),
            
            # Информация о пациенте
            patient_id=safe_get('PatientID'),
            patient_name=safe_get('PatientName'),
            patient_birth_date=safe_get('PatientBirthDate'),
            patient_sex=safe_get('PatientSex'),
            
            # Информация об исследовании
            study_date=safe_get('StudyDate'),
            study_time=safe_get('StudyTime'),
            study_description=safe_get('StudyDescription'),
            modality=safe_get('Modality'),
            
            # Информация об изображении
            instance_number=safe_get_int('InstanceNumber'),
            series_number=safe_get_int('SeriesNumber'),
            image_type=safe_get('ImageType'),
            slice_thickness=safe_get('SliceThickness'),
            pixel_spacing=safe_get('PixelSpacing'),
            rows=safe_get_int('Rows'),
            columns=safe_get_int('Columns')
        )
        
        return metadata
        
    except Exception as e:
        logger.error(f"Error extracting metadata from {file_path}: {e}")
        return None


def get_dicom_image_info(file_path: str) -> Optional[Dict[str, Any]]:
    """Получение информации об изображении из DICOM файла"""
    try:
        ds = pydicom.dcmread(file_path, force=True)
        
        # Проверяем, содержит ли файл изображение
        if not hasattr(ds, 'pixel_array'):
            return None
        
        info = {
            'has_image': True,
            'rows': getattr(ds, 'Rows', None),
            'columns': getattr(ds, 'Columns', None),
            'bits_allocated': getattr(ds, 'BitsAllocated', None),
            'bits_stored': getattr(ds, 'BitsStored', None),
            'photometric_interpretation': getattr(ds, 'PhotometricInterpretation', None),
            'samples_per_pixel': getattr(ds, 'SamplesPerPixel', None),
            'pixel_representation': getattr(ds, 'PixelRepresentation', None)
        }
        
        # Дополнительные параметры изображения
        if hasattr(ds, 'WindowCenter'):
            info['window_center'] = ds.WindowCenter
        if hasattr(ds, 'WindowWidth'):
            info['window_width'] = ds.WindowWidth
            
        return info
        
    except Exception as e:
        logger.error(f"Error getting image info from {file_path}: {e}")
        return None


def is_dicom_file_valid_for_processing(file_path: str) -> bool:
    """Проверка, подходит ли DICOM файл для обработки"""
    try:
        ds = pydicom.dcmread(file_path, force=True)
        
        # Проверяем обязательные теги
        required_tags = ['SOPInstanceUID', 'StudyInstanceUID']
        for tag in required_tags:
            if not hasattr(ds, tag):
                logger.warning(f"Missing required tag {tag} in {file_path}")
                return False
        
        # Проверяем, что значения не пустые
        if not ds.SOPInstanceUID or not ds.StudyInstanceUID:
            logger.warning(f"Empty required UID values in {file_path}")
            return False
        
        return True
        
    except Exception as e:
        logger.error(f"Error validating DICOM file for processing {file_path}: {e}")
        return False


def sanitize_dicom_string(value: str) -> str:
    """Очистка строковых значений из DICOM"""
    if not value:
        return ""
    
    # Удаляем управляющие символы и лишние пробелы
    sanitized = str(value).strip()
    
    # Удаляем null байты и другие проблемные символы
    sanitized = sanitized.replace('\x00', '').replace('\r', '').replace('\n', ' ')
    
    # Ограничиваем длину
    if len(sanitized) > 255:
        sanitized = sanitized[:255]
    
    return sanitized


def format_dicom_date(dicom_date: str) -> Optional[str]:
    """Форматирование даты из DICOM в стандартный формат"""
    if not dicom_date:
        return None
    
    try:
        # DICOM даты в формате YYYYMMDD
        if len(dicom_date) == 8:
            year = dicom_date[:4]
            month = dicom_date[4:6]
            day = dicom_date[6:8]
            return f"{year}-{month}-{day}"
    except Exception:
        pass
    
    return dicom_date


def format_dicom_time(dicom_time: str) -> Optional[str]:
    """Форматирование времени из DICOM в стандартный формат"""
    if not dicom_time:
        return None
    
    try:
        # DICOM время в формате HHMMSS.FFFFFF
        if len(dicom_time) >= 6:
            hour = dicom_time[:2]
            minute = dicom_time[2:4]
            second = dicom_time[4:6]
            
            time_str = f"{hour}:{minute}:{second}"
            
            # Добавляем миллисекунды если есть
            if len(dicom_time) > 6 and '.' in dicom_time:
                microseconds = dicom_time[7:]
                time_str += f".{microseconds}"
            
            return time_str
    except Exception:
        pass
    
    return dicom_time