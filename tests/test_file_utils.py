"""Pruebas unitarias para utilidades."""

import pytest
from pathlib import Path
from src.utils.file_utils import (
    get_file_hash,
    get_file_id,
    find_xml_files,
    find_xsd_files,
    truncate_text,
    clean_text,
)

DATA_DIR = Path(__file__).parent.parent / "data"


class TestFileUtils:
    """Pruebas para file_utils."""

    def test_get_file_hash(self):
        """Prueba cálculo de hash."""
        xml_file = DATA_DIR / "ejemplo1.xml"
        if xml_file.exists():
            hash_value = get_file_hash(str(xml_file))
            assert len(hash_value) == 64  # SHA256 produce 64 caracteres hexadecimales
            assert isinstance(hash_value, str)

    def test_get_file_id(self):
        """Prueba generación de ID único."""
        xml_file = DATA_DIR / "ejemplo1.xml"
        if xml_file.exists():
            file_id = get_file_id(str(xml_file))
            assert "ejemplo1" in file_id
            assert "_" in file_id

    def test_find_xml_files(self):
        """Prueba búsqueda de archivos XML."""
        if DATA_DIR.exists():
            xml_files = find_xml_files(str(DATA_DIR), recursive=False)
            assert len(xml_files) > 0
            assert all(f.endswith(".xml") for f in xml_files)

    def test_find_xsd_files(self):
        """Prueba búsqueda de archivos XSD."""
        if DATA_DIR.exists():
            xsd_files = find_xsd_files(str(DATA_DIR))
            assert len(xsd_files) > 0
            assert all(f.endswith(".xsd") for f in xsd_files)

    def test_truncate_text(self):
        """Prueba truncado de texto."""
        text = "Este es un texto muy largo que debe ser truncado"
        truncated = truncate_text(text, max_length=20)
        assert len(truncated) <= 23  # 20 + "..."
        assert truncated.endswith("...")

    def test_truncate_text_short(self):
        """Prueba truncado de texto corto."""
        text = "Corto"
        truncated = truncate_text(text, max_length=100)
        assert truncated == text

    def test_clean_text(self):
        """Prueba limpieza de texto."""
        text = "Texto   con   espacios\n\nmúltiples"
        cleaned = clean_text(text)
        assert "   " not in cleaned
        assert "\n" not in cleaned
        assert cleaned.strip() == cleaned


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
