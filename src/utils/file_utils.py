"""Funciones auxiliares para procesamiento de archivos y documentos."""

import os
import hashlib
from pathlib import Path
from typing import List, Tuple
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


def get_file_hash(filepath: str) -> str:
    """
    Calcula el hash SHA256 de un archivo.

    Args:
        filepath: Ruta del archivo

    Returns:
        Hash hexadecimal
    """
    sha256_hash = hashlib.sha256()
    with open(filepath, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


def get_file_id(filepath: str) -> str:
    """
    Genera un ID único para un archivo basado en ruta y hash.

    Args:
        filepath: Ruta del archivo

    Returns:
        ID único
    """
    path = Path(filepath)
    file_hash = get_file_hash(filepath)
    return f"{path.stem}_{file_hash[:8]}"


def get_file_info(filepath: str) -> dict:
    """
    Obtiene información del archivo.

    Args:
        filepath: Ruta del archivo

    Returns:
        Diccionario con información
    """
    path = Path(filepath)
    stat = path.stat()

    return {
        "filepath": str(path.absolute()),
        "filename": path.name,
        "size": stat.st_size,
        "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
        "extension": path.suffix,
    }


def find_xml_files(directory: str, recursive: bool = True) -> List[str]:
    """
    Encuentra todos los archivos XML en un directorio.

    Args:
        directory: Ruta del directorio
        recursive: Si busca recursivamente

    Returns:
        Lista de rutas a archivos XML
    """
    xml_files = []
    path = Path(directory)

    if not path.exists():
        logger.warning(f"Directorio no existe: {directory}")
        return xml_files

    pattern = "**/*.xml" if recursive else "*.xml"

    for xml_path in path.glob(pattern):
        if xml_path.is_file():
            xml_files.append(str(xml_path))

    logger.info(f"Encontrados {len(xml_files)} archivos XML")
    return xml_files


def find_xsd_files(directory: str) -> List[str]:
    """
    Encuentra todos los archivos XSD en un directorio.

    Args:
        directory: Ruta del directorio

    Returns:
        Lista de rutas a archivos XSD
    """
    xsd_files = []
    path = Path(directory)

    if not path.exists():
        logger.warning(f"Directorio no existe: {directory}")
        return xsd_files

    for xsd_path in path.glob("**/*.xsd"):
        if xsd_path.is_file():
            xsd_files.append(str(xsd_path))

    logger.info(f"Encontrados {len(xsd_files)} archivos XSD")
    return xsd_files


def format_timestamp(iso_string: str) -> str:
    """
    Formatea un timestamp ISO a formato legible.

    Args:
        iso_string: Cadena en formato ISO

    Returns:
        Cadena formateada
    """
    try:
        dt = datetime.fromisoformat(iso_string)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except:
        return iso_string


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    Trunca un texto a una longitud máxima.

    Args:
        text: Texto a truncar
        max_length: Longitud máxima
        suffix: Sufijo para texto truncado

    Returns:
        Texto truncado
    """
    if len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)] + suffix


def clean_text(text: str) -> str:
    """
    Limpia y normaliza texto.

    Args:
        text: Texto a limpiar

    Returns:
        Texto limpio
    """
    # Reemplazar múltiples espacios y saltos de línea
    import re

    text = re.sub(r"\s+", " ", text)
    text = text.strip()
    return text
