"""Módulos de funcionalidad principal."""

from .xml_validator import XMLValidator, XMLExtractor
from .indexer import DynamicIndexer
from .searcher import DocumentSearcher

__all__ = ["XMLValidator", "XMLExtractor", "DynamicIndexer", "DocumentSearcher"]
