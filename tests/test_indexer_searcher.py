"""Pruebas unitarias para indexación y búsqueda."""

import pytest
import tempfile
from pathlib import Path
from src.modules.indexer import DynamicIndexer
from src.modules.searcher import DocumentSearcher

# Directorio temporal para pruebas
TEMP_DIR = tempfile.gettempdir()


class TestDynamicIndexer:
    """Pruebas para DynamicIndexer."""

    def test_init(self):
        """Prueba inicialización del indexador."""
        index_dir = Path(TEMP_DIR) / "test_index"
        indexer = DynamicIndexer(str(index_dir))
        assert indexer.index_dir.exists()

    def test_create_schema(self):
        """Prueba creación de esquema dinámico."""
        index_dir = Path(TEMP_DIR) / "test_index_schema"
        indexer = DynamicIndexer(str(index_dir))
        units = ["titulo", "autor", "resumen"]
        schema = indexer.create_schema(units)
        assert schema is not None

    def test_create_index(self):
        """Prueba creación de índice."""
        index_dir = Path(TEMP_DIR) / "test_index_create"
        indexer = DynamicIndexer(str(index_dir))
        units = ["titulo", "autor", "resumen"]
        result = indexer.create_index(units)
        assert result is True
        assert indexer.index is not None

    def test_index_document(self):
        """Prueba indexación de documento."""
        index_dir = Path(TEMP_DIR) / "test_index_doc"
        indexer = DynamicIndexer(str(index_dir))
        units = ["titulo", "autor"]
        indexer.create_index(units)

        result = indexer.index_document(
            file_id="test_doc_1",
            filepath="/path/to/file.xml",
            filename="test.xml",
            structural_units={"titulo": "Documento de Prueba", "autor": "Test Author"},
            all_text="Contenido del documento de prueba",
            last_modified="2024-01-01",
        )

        assert result is True

    def test_get_document_count(self):
        """Prueba obtención de conteo de documentos."""
        index_dir = Path(TEMP_DIR) / "test_index_count"
        indexer = DynamicIndexer(str(index_dir))
        units = ["titulo", "autor"]
        indexer.create_index(units)

        indexer.index_document(
            file_id="doc1",
            filepath="/path/to/file.xml",
            filename="test.xml",
            structural_units={"titulo": "Test", "autor": "Author"},
            all_text="Content",
            last_modified="2024-01-01",
        )

        count = indexer.get_document_count()
        assert count >= 1


class TestDocumentSearcher:
    """Pruebas para DocumentSearcher."""

    @pytest.fixture
    def search_index(self):
        """Fixture para crear índice de prueba."""
        index_dir = Path(TEMP_DIR) / "test_search_index"
        indexer = DynamicIndexer(str(index_dir))
        units = ["titulo", "autor"]
        indexer.create_index(units)

        # Indexar documentos de prueba
        docs = [
            {
                "file_id": "doc1",
                "filepath": "/path/doc1.xml",
                "filename": "doc1.xml",
                "structural_units": {"titulo": "Python Programming", "autor": "John Doe"},
                "all_text": "Python es un lenguaje de programación",
                "last_modified": "2024-01-01",
            },
            {
                "file_id": "doc2",
                "filepath": "/path/doc2.xml",
                "filename": "doc2.xml",
                "structural_units": {"titulo": "Data Science", "autor": "Jane Smith"},
                "all_text": "Data science utiliza Python para análisis",
                "last_modified": "2024-01-02",
            },
        ]

        indexer.index_multiple_documents(docs)
        return index_dir

    def test_init(self, search_index):
        """Prueba inicialización del buscador."""
        searcher = DocumentSearcher(str(search_index))
        assert searcher.index is not None

    def test_simple_search(self, search_index):
        """Prueba búsqueda simple."""
        searcher = DocumentSearcher(str(search_index))
        results = searcher.simple_search("Python")
        assert len(results) > 0

    def test_get_statistics(self, search_index):
        """Prueba obtención de estadísticas."""
        searcher = DocumentSearcher(str(search_index))
        stats = searcher.get_statistics()
        assert "total_documents" in stats
        assert stats["total_documents"] > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
