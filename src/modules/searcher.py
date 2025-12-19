"""
Módulo para búsqueda en documentos indexados.

Proporciona:
- Búsqueda por consultas
- Búsqueda avanzada en campos específicos
- Resultados con puntuación y resaltado
"""

from typing import Dict, List, Tuple, Optional
from pathlib import Path
import logging
from whoosh.index import open_dir, exists_in
from whoosh.qparser import QueryParser, MultifieldParser
from whoosh.query import And, Or, Term

logger = logging.getLogger(__name__)


class DocumentSearcher:
    """Realiza búsquedas en documentos indexados."""

    def __init__(self, index_dir: str):
        """
        Inicializa el buscador.

        Args:
            index_dir: Directorio con el índice de Whoosh
        """
        self.index_dir = Path(index_dir)
        self.index = None
        self.searcher = None

        if exists_in(str(self.index_dir)):
            try:
                self.index = open_dir(str(self.index_dir))
                logger.info(f"Índice abierto: {index_dir}")
            except Exception as e:
                logger.error(f"Error al abrir índice: {e}")
        else:
            logger.warning(f"Índice no existe en: {index_dir}")

    def simple_search(
        self, query_text: str, field: str = "all_text", limit: int = 50
    ) -> List[Dict]:
        """
        Realiza una búsqueda simple en un campo específico.

        Args:
            query_text: Texto a buscar
            field: Campo a buscar (default: all_text)
            limit: Número máximo de resultados

        Returns:
            Lista de documentos encontrados
        """
        if not self.index:
            logger.error("Índice no inicializado")
            return []

        try:
            results = []
            with self.index.searcher() as searcher:
                query_parser = QueryParser(field, self.index.schema)
                query = query_parser.parse(query_text)

                matches = searcher.search(query, limit=limit)
                for match in matches:
                    results.append(
                        {
                            "file_id": match["file_id"],
                            "filename": match["filename"],
                            "filepath": match["filepath"],
                            "score": match.score,
                            "last_modified": match["last_modified"],
                        }
                    )

            logger.info(f"Búsqueda simple: encontrados {len(results)} resultados")
            return results

        except Exception as e:
            logger.error(f"Error en búsqueda simple: {e}")
            return []

    def multifield_search(
        self, query_text: str, fields: List[str], limit: int = 50
    ) -> List[Dict]:
        """
        Realiza búsqueda en múltiples campos.

        Args:
            query_text: Texto a buscar
            fields: Lista de campos a buscar
            limit: Número máximo de resultados

        Returns:
            Lista de documentos encontrados
        """
        if not self.index:
            logger.error("Índice no inicializado")
            return []

        try:
            results = []
            with self.index.searcher() as searcher:
                # Crear parser multi-campo
                parser = MultifieldParser(fields, self.index.schema)
                query = parser.parse(query_text)

                matches = searcher.search(query, limit=limit)
                for match in matches:
                    result = {
                        "file_id": match["file_id"],
                        "filename": match["filename"],
                        "filepath": match["filepath"],
                        "score": match.score,
                        "last_modified": match["last_modified"],
                    }

                    # Agregar contenido de campos UE
                    for field in fields:
                        if field.startswith("unit_"):
                            try:
                                result[field] = match.get(field, "")
                            except:
                                pass

                    results.append(result)

            logger.info(f"Búsqueda multi-campo: encontrados {len(results)} resultados")
            return results

        except Exception as e:
            logger.error(f"Error en búsqueda multi-campo: {e}")
            return []

    def field_search(
        self, field: str, value: str, limit: int = 50
    ) -> List[Dict]:
        """
        Busca en un campo específico con coincidencia exacta.

        Args:
            field: Nombre del campo
            value: Valor a buscar
            limit: Número máximo de resultados

        Returns:
            Lista de documentos encontrados
        """
        if not self.index:
            logger.error("Índice no inicializado")
            return []

        try:
            results = []
            with self.index.searcher() as searcher:
                # Búsqueda exacta en campo
                query = Term(field, value)
                matches = searcher.search(query, limit=limit)

                for match in matches:
                    results.append(
                        {
                            "file_id": match["file_id"],
                            "filename": match["filename"],
                            "filepath": match["filepath"],
                            "score": match.score,
                            "last_modified": match["last_modified"],
                        }
                    )

            logger.info(f"Búsqueda de campo: encontrados {len(results)} resultados")
            return results

        except Exception as e:
            logger.error(f"Error en búsqueda de campo: {e}")
            return []

    def get_all_documents(self, limit: int = 1000) -> List[Dict]:
        """
        Obtiene todos los documentos indexados.

        Args:
            limit: Número máximo de documentos

        Returns:
            Lista de todos los documentos
        """
        if not self.index:
            logger.error("Índice no inicializado")
            return []

        try:
            results = []
            with self.index.searcher() as searcher:
                for doc_id in range(self.index.doc_count_all()):
                    try:
                        doc = searcher.doc_number(doc_id)
                        results.append(
                            {
                                "file_id": doc["file_id"],
                                "filename": doc["filename"],
                                "filepath": doc["filepath"],
                                "last_modified": doc["last_modified"],
                            }
                        )
                        if len(results) >= limit:
                            break
                    except:
                        continue

            return results

        except Exception as e:
            logger.error(f"Error obteniendo documentos: {e}")
            return []

    def get_document_detail(self, file_id: str) -> Optional[Dict]:
        """
        Obtiene todos los detalles de un documento específico.

        Args:
            file_id: ID del documento

        Returns:
            Diccionario con todos los campos del documento
        """
        if not self.index:
            logger.error("Índice no inicializado")
            return None

        try:
            with self.index.searcher() as searcher:
                query = Term("file_id", file_id)
                results = searcher.search(query)

                if results:
                    doc = results[0]
                    detail = {
                        "file_id": doc["file_id"],
                        "filename": doc["filename"],
                        "filepath": doc["filepath"],
                        "last_modified": doc["last_modified"],
                        "validation_status": doc["validation_status"],
                    }

                    # Incluir todos los campos de UE
                    for field_name in self.index.schema.names():
                        if field_name.startswith("unit_"):
                            try:
                                detail[field_name] = doc.get(field_name, "")
                            except:
                                pass

                    return detail

            logger.info(f"Documento no encontrado: {file_id}")
            return None

        except Exception as e:
            logger.error(f"Error obteniendo detalle: {e}")
            return None

    def get_schema_fields(self) -> List[str]:
        """
        Obtiene todos los campos disponibles en el esquema.

        Returns:
            Lista de nombres de campos
        """
        if self.index:
            return self.index.schema.names()
        return []

    def get_statistics(self) -> Dict:
        """
        Obtiene estadísticas del índice.

        Returns:
            Diccionario con estadísticas
        """
        if not self.index:
            return {}

        return {
            "total_documents": self.index.doc_count_all(),
            "schema_fields": len(self.index.schema.names()),
            "fields": self.index.schema.names(),
        }
