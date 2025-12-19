"""Pruebas unitarias para validación XML y extracción de UE."""

import pytest
from pathlib import Path
from src.modules.xml_validator import XMLValidator, XMLExtractor

# Rutas de prueba
DATA_DIR = Path(__file__).parent.parent / "data"
XSD_FILE = DATA_DIR / "documento.xsd"
XML_FILE = DATA_DIR / "ejemplo1.xml"


class TestXMLValidator:
    """Pruebas para XMLValidator."""

    def test_init_valid_xsd(self):
        """Prueba inicialización con XSD válido."""
        validator = XMLValidator(str(XSD_FILE))
        assert validator.schema is not None

    def test_init_invalid_xsd(self):
        """Prueba inicialización con XSD inválido."""
        with pytest.raises(FileNotFoundError):
            XMLValidator("/ruta/inexistente/schema.xsd")

    def test_validate_valid_xml(self):
        """Prueba validación de XML válido."""
        validator = XMLValidator(str(XSD_FILE))
        is_valid, message = validator.validate(str(XML_FILE))
        assert is_valid is True

    def test_validate_nonexistent_xml(self):
        """Prueba validación de XML inexistente."""
        validator = XMLValidator(str(XSD_FILE))
        is_valid, message = validator.validate("/ruta/inexistente/archivo.xml")
        assert is_valid is False


class TestXMLExtractor:
    """Pruebas para XMLExtractor."""

    def test_init_valid_xml(self):
        """Prueba inicialización con XML válido."""
        extractor = XMLExtractor(str(XML_FILE))
        assert extractor.root is not None

    def test_init_nonexistent_xml(self):
        """Prueba inicialización con XML inexistente."""
        with pytest.raises(FileNotFoundError):
            XMLExtractor("/ruta/inexistente/archivo.xml")

    def test_extract_structural_units(self):
        """Prueba extracción de UE."""
        extractor = XMLExtractor(str(XML_FILE))
        units = extractor.extract_structural_units(
            ["titulo", "autor", "resumen", "cuerpo"]
        )
        assert "titulo" in units
        assert "autor" in units
        assert len(units) > 0

    def test_extract_attributes(self):
        """Prueba extracción de atributos."""
        extractor = XMLExtractor(str(XML_FILE))
        attrs = extractor.extract_attributes()
        assert "id" in attrs

    def test_get_all_text(self):
        """Prueba obtención de todo el texto."""
        extractor = XMLExtractor(str(XML_FILE))
        text = extractor.get_all_text()
        assert len(text) > 0
        assert "Python" in text

    def test_get_element_text(self):
        """Prueba obtención de texto de elemento específico."""
        extractor = XMLExtractor(str(XML_FILE))
        text = extractor.get_element_text("//titulo")
        assert "Python" in text


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
