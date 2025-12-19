"""
Módulo para indexación de documentos XML con Whoosh.

Proporciona:
- Creación de índices con campos dinámicos según UE
- Indexación de documentos XML validados
- Gestión del índice (crear, actualizar, limpiar)
"""

from typing import Dict, List, Optional
from pathlib import Path
import logging
from whoosh.index import create_in, open_dir, exists_in
from whoosh.fields import Schema, TEXT, ID, KEYWORD, STORED
from whoosh.analysis import StemmingAnalyzer, LanguageAnalyzer

logger = logging.getLogger(__name__)


class DynamicIndexer:
    """Maneja la indexación de documentos con campos dinámicos."""

    def __init__(self, index_dir: str, language: str = "spanish"):
        """
        Inicializa el indexador.

        Args:
            index_dir: Directorio para almacenar el índice
            language: Idioma para análisis (spanish, english, etc.)
        """
        self.index_dir = Path(index_dir)
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.language = language
        self.analyzer = LanguageAnalyzer(language)
        self.current_schema = None
        self.index = None
        logger.info(f"Indexador inicializado: {index_dir}")

    def create_schema(self, structural_units: List[str]) -> Schema:
        """
        Crea un esquema dinámico basado en las Unidades Estructurales.

        Args:
            structural_units: Lista de nombres de UE

        Returns:
            Objeto Schema de Whoosh
        """
        fields = {
            "file_id": ID(stored=True, unique=True),
            "filepath": STORED,
            "filename": TEXT(stored=True, analyzer=self.analyzer),
            "all_text": TEXT(stored=False, analyzer=self.analyzer),
        }

        # Agregar campos dinámicos para cada UE
        for unit in structural_units:
            field_name = f"unit_{unit.lower().replace(' ', '_')}"
            fields[field_name] = TEXT(stored=True, analyzer=self.analyzer)

        # Agregar campos para metadatos
        fields["last_modified"] = STORED
        fields["validation_status"] = STORED

        schema = Schema(**fields)
        self.current_schema = schema
        logger.info(f"Esquema creado con {len(fields)} campos")
        return schema

    def create_index(self, structural_units: List[str]) -> bool:
        """
        Crea un nuevo índice.

        Args:
            structural_units: Lista de Unidades Estructurales

        Returns:
            True si el índice se creó exitosamente
        """
        try:
            schema = self.create_schema(structural_units)
            self.index = create_in(str(self.index_dir), schema)
            logger.info("Índice creado exitosamente")
            return True
        except Exception as e:
            logger.error(f"Error al crear índice: {e}")
            return False

    def open_index(self) -> bool:
        """
        Abre un índice existente.

        Returns:
            True si el índice se abrió exitosamente
        """
        try:
            if exists_in(str(self.index_dir)):
                self.index = open_dir(str(self.index_dir))
                logger.info("Índice abierto exitosamente")
                return True
            else:
                logger.warning("No existe índice en el directorio especificado")
                return False
        except Exception as e:
            logger.error(f"Error al abrir índice: {e}")
            return False

    def index_document(
        self,
        file_id: str,
        filepath: str,
        filename: str,
        structural_units: Dict[str, str],
        all_text: str,
        last_modified: str,
    ) -> bool:
        """
        Indexa un documento con sus Unidades Estructurales.

        Args:
            file_id: ID único del documento
            filepath: Ruta completa del archivo
            filename: Nombre del archivo
            structural_units: Dict con nombre_UE -> contenido
            all_text: Todo el texto del documento
            last_modified: Timestamp de última modificación

        Returns:
            True si se indexó exitosamente
        """
        if not self.index:
            logger.error("Índice no inicializado")
            return False

        try:
            writer = self.index.writer()

            # Preparar documento
            doc = {
                "file_id": file_id,
                "filepath": filepath,
                "filename": filename,
                "all_text": all_text,
                "last_modified": last_modified,
                "validation_status": "valid",
            }

            # Agregar campos de Unidades Estructurales
            for unit_name, content in structural_units.items():
                field_name = f"unit_{unit_name.lower().replace(' ', '_')}"
                doc[field_name] = content

            writer.add_document(**doc)
            writer.commit()
            logger.info(f"Documento indexado: {filename}")
            return True

        except Exception as e:
            logger.error(f"Error al indexar documento {filename}: {e}")
            return False

    def index_multiple_documents(
        self, documents: List[Dict]
    ) -> Dict[str, bool]:
        """
        Indexa múltiples documentos.

        Args:
            documents: Lista de diccionarios con información de documentos

        Returns:
            Dict con file_id -> resultado de indexación
        """
        results = {}
        try:
            writer = self.index.writer()

            for doc_info in documents:
                try:
                    doc = {
                        "file_id": doc_info["file_id"],
                        "filepath": doc_info["filepath"],
                        "filename": doc_info["filename"],
                        "all_text": doc_info["all_text"],
                        "last_modified": doc_info["last_modified"],
                        "validation_status": "valid",
                    }

                    for unit_name, content in doc_info.get(
                        "structural_units", {}
                    ).items():
                        field_name = f"unit_{unit_name.lower().replace(' ', '_')}"
                        doc[field_name] = content

                    writer.add_document(**doc)
                    results[doc_info["file_id"]] = True

                except Exception as e:
                    logger.error(f"Error indexando {doc_info.get('filename')}: {e}")
                    results[doc_info["file_id"]] = False

            writer.commit()
            logger.info(f"Indexación múltiple completada: {sum(results.values())}/{len(documents)}")
            return results

        except Exception as e:
            logger.error(f"Error en indexación múltiple: {e}")
            return results

    def clear_index(self) -> bool:
        """
        Limpia el índice (elimina todos los documentos).

        Returns:
            True si se limpió exitosamente
        """
        try:
            if self.index:
                writer = self.index.writer()
                writer.cancel()
                self.index = None
                logger.info("Índice limpiado")
            return True
        except Exception as e:
            logger.error(f"Error al limpiar índice: {e}")
            return False

    def get_document_count(self) -> int:
        """
        Obtiene el número de documentos en el índice.

        Returns:
            Cantidad de documentos
        """
        if self.index:
            return self.index.doc_count_all()
        return 0
