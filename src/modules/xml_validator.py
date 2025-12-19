"""
Módulo para validación de documentos XML contra XSD y extracción de Unidades Estructurales.

Este módulo proporciona funciones para:
- Validar documentos XML contra esquemas XSD
- Extraer metadatos del documento (UE)
- Parsear documentos XML de forma segura
"""

from typing import Dict, List, Tuple, Optional
from lxml import etree
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class XMLValidator:
    """Valida documentos XML contra esquemas XSD."""

    def __init__(self, xsd_path: str):
        """
        Inicializa el validador con un esquema XSD.

        Args:
            xsd_path: Ruta al archivo XSD

        Raises:
            FileNotFoundError: Si el archivo XSD no existe
            etree.XMLSchemaParseError: Si el XSD es inválido
        """
        xsd_file = Path(xsd_path)
        if not xsd_file.exists():
            raise FileNotFoundError(f"Archivo XSD no encontrado: {xsd_path}")

        try:
            xsd_doc = etree.parse(str(xsd_file))
            self.schema = etree.XMLSchema(xsd_doc)
            self.xsd_path = xsd_path
            logger.info(f"Esquema XSD cargado exitosamente: {xsd_path}")
        except etree.XMLSchemaParseError as e:
            logger.error(f"Error al parsear XSD: {e}")
            raise

    def validate(self, xml_path: str) -> Tuple[bool, str]:
        """
        Valida un documento XML contra el esquema XSD.

        Args:
            xml_path: Ruta al documento XML

        Returns:
            Tupla (es_válido, mensaje)
        """
        try:
            xml_file = Path(xml_path)
            if not xml_file.exists():
                return False, f"Archivo XML no encontrado: {xml_path}"

            xml_doc = etree.parse(str(xml_file))

            if self.schema.validate(xml_doc):
                return True, "Documento válido contra el esquema XSD"
            else:
                error_log = self.schema.error_log
                errors = "\n".join(
                    [f"Línea {err.line}: {err.message}" for err in error_log]
                )
                return False, f"Errores de validación:\n{errors}"

        except etree.XMLSyntaxError as e:
            return False, f"Error de sintaxis XML: {e}"
        except Exception as e:
            return False, f"Error inesperado: {e}"


class XMLExtractor:
    """Extrae Unidades Estructurales y datos de documentos XML."""

    def __init__(self, xml_path: str):
        """
        Inicializa el extractor con un documento XML.

        Args:
            xml_path: Ruta al documento XML

        Raises:
            FileNotFoundError: Si el archivo XML no existe
            etree.XMLSyntaxError: Si el XML es inválido
        """
        xml_file = Path(xml_path)
        if not xml_file.exists():
            raise FileNotFoundError(f"Archivo XML no encontrado: {xml_path}")

        try:
            self.tree = etree.parse(str(xml_file))
            self.root = self.tree.getroot()
            self.xml_path = xml_path
            logger.info(f"Documento XML cargado: {xml_path}")
        except etree.XMLSyntaxError as e:
            logger.error(f"Error de sintaxis XML: {e}")
            raise

    def get_namespaces(self) -> Dict[str, str]:
        """
        Obtiene los espacios de nombres del documento.

        Returns:
            Diccionario de prefijo -> URI
        """
        nsmap = self.root.nsmap
        return {k: v for k, v in nsmap.items() if k}

    def extract_structural_units(
        self, unit_element_names: Optional[List[str]] = None
    ) -> Dict[str, List[str]]:
        """
        Extrae Unidades Estructurales (UE) del documento.

        Las UE se definen por los nombres de elementos especificados.
        Si no se especifican, se intenta detectar automáticamente.

        Args:
            unit_element_names: Lista de nombres de elementos que representan UE

        Returns:
            Diccionario con nombre de UE -> lista de contenidos
        """
        units = {}

        if unit_element_names is None:
            # Detección automática: usar elementos directos del root
            unit_element_names = list(set([child.tag for child in self.root]))

        nsmap = self.get_namespaces()

        for unit_name in unit_element_names:
            # Buscar elemento con o sin namespace
            elements = self.root.findall(f".//{unit_name}", nsmap)
            if not elements:
                elements = self.root.findall(f".//{{{list(nsmap.values())[0]}}}{unit_name}")

            texts = []
            for elem in elements:
                text = elem.text_content() if hasattr(elem, "text_content") else "".join(
                    elem.itertext()
                )
                if text.strip():
                    texts.append(text.strip())

            if texts:
                units[unit_name] = texts

        logger.info(f"Unidades Estructurales extraídas: {list(units.keys())}")
        return units

    def extract_attributes(self) -> Dict[str, str]:
        """
        Extrae atributos del elemento raíz.

        Returns:
            Diccionario de atributos
        """
        return dict(self.root.attrib)

    def get_element_text(self, xpath: str, namespaces: Optional[Dict] = None) -> str:
        """
        Obtiene el texto de un elemento específico.

        Args:
            xpath: Expresión XPath
            namespaces: Espacios de nombres para la consulta

        Returns:
            Texto del elemento o cadena vacía
        """
        try:
            if namespaces is None:
                namespaces = self.get_namespaces()

            elements = self.root.xpath(xpath, namespaces=namespaces)
            if elements:
                elem = elements[0]
                return "".join(elem.itertext()).strip()
            return ""
        except Exception as e:
            logger.warning(f"Error en XPath {xpath}: {e}")
            return ""

    def get_all_text(self) -> str:
        """
        Obtiene todo el contenido de texto del documento.

        Returns:
            Texto concatenado del documento
        """
        return " ".join(self.root.itertext()).strip()
