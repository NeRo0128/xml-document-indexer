"""
Sistema de Indexación y Búsqueda de Documentos XML

Este paquete proporciona herramientas para:
- Validar documentos XML contra esquemas XSD
- Extraer Unidades Estructurales de documentos XML
- Indexar documentos utilizando Whoosh
- Realizar búsquedas en documentos indexados

Uso:
    python -m src.main
"""

from src.modules import XMLValidator, XMLExtractor, DynamicIndexer, DocumentSearcher

__version__ = "1.0.0"
__author__ = "Joel Alexander Jiménez Jiménez, Rodolfo Gilberto Castillo Vega, José Ramón Gascón Enriquez"

__all__ = ["XMLValidator", "XMLExtractor", "DynamicIndexer", "DocumentSearcher"]
