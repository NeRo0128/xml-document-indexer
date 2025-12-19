"""
Aplicación web Flask para indexación y búsqueda de documentos XML.

Interfaz web moderna y empresarial.
"""

import os
import logging
from pathlib import Path
from datetime import datetime
from flask import Flask, render_template, request, jsonify, session
from werkzeug.utils import secure_filename

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.modules import XMLValidator, XMLExtractor, DynamicIndexer, DocumentSearcher
from src.utils.file_utils import find_xml_files, get_file_info

# Configuración
app = Flask(__name__, 
            template_folder='templates',
            static_folder='static')
app.secret_key = 'xml-indexing-search-secret-key-2024'
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Directorios base
BASE_DIR = Path(__file__).parent.parent.parent
DATA_DIR = BASE_DIR / "data"
INDEX_DIR = BASE_DIR / "index"
UPLOAD_DIR = BASE_DIR / "uploads"

# Crear directorios si no existen
UPLOAD_DIR.mkdir(exist_ok=True)
INDEX_DIR.mkdir(exist_ok=True)

# Variables globales para estado
app_state = {
    'xsd_path': None,
    'xml_directory': None,
    'validator': None,
    'searcher': None,
    'indexed_count': 0,
    'structural_units': []
}


@app.route('/')
def index():
    """Página principal."""
    return render_template('index.html')


@app.route('/api/config', methods=['GET'])
def get_config():
    """Obtiene la configuración actual."""
    return jsonify({
        'xsd_path': app_state['xsd_path'],
        'xml_directory': app_state['xml_directory'],
        'indexed_count': app_state['indexed_count'],
        'structural_units': app_state['structural_units'],
        'has_index': app_state['searcher'] is not None
    })


@app.route('/api/set-xsd', methods=['POST'])
def set_xsd():
    """Establece el archivo XSD."""
    data = request.json
    xsd_path = data.get('path')
    
    if not xsd_path:
        return jsonify({'success': False, 'error': 'Ruta XSD requerida'}), 400
    
    # Permitir ruta relativa desde data/
    if not os.path.isabs(xsd_path):
        xsd_path = str(DATA_DIR / xsd_path)
    
    if not os.path.exists(xsd_path):
        return jsonify({'success': False, 'error': f'Archivo no encontrado: {xsd_path}'}), 404
    
    try:
        app_state['validator'] = XMLValidator(xsd_path)
        app_state['xsd_path'] = xsd_path
        return jsonify({
            'success': True, 
            'message': f'XSD cargado: {Path(xsd_path).name}'
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/set-xml-directory', methods=['POST'])
def set_xml_directory():
    """Establece el directorio de documentos XML."""
    data = request.json
    xml_dir = data.get('path')
    
    if not xml_dir:
        return jsonify({'success': False, 'error': 'Directorio requerido'}), 400
    
    # Permitir ruta relativa desde data/
    if not os.path.isabs(xml_dir):
        xml_dir = str(DATA_DIR / xml_dir) if xml_dir != 'data' else str(DATA_DIR)
    
    if not os.path.exists(xml_dir):
        return jsonify({'success': False, 'error': f'Directorio no encontrado: {xml_dir}'}), 404
    
    xml_files = find_xml_files(xml_dir)
    app_state['xml_directory'] = xml_dir
    
    return jsonify({
        'success': True,
        'message': f'Directorio configurado',
        'xml_count': len(xml_files),
        'files': [Path(f).name for f in xml_files]
    })


@app.route('/api/list-files', methods=['GET'])
def list_files():
    """Lista archivos disponibles en data/."""
    try:
        xsd_files = list(DATA_DIR.glob('*.xsd'))
        xml_files = list(DATA_DIR.glob('*.xml'))
        
        return jsonify({
            'success': True,
            'xsd_files': [f.name for f in xsd_files],
            'xml_files': [f.name for f in xml_files],
            'data_dir': str(DATA_DIR)
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/xsd-structure', methods=['GET'])
def get_xsd_structure():
    """Obtiene la estructura del XSD cargado."""
    if not app_state['xsd_path']:
        return jsonify({'success': False, 'error': 'No hay XSD cargado'}), 400
    
    try:
        from lxml import etree
        tree = etree.parse(app_state['xsd_path'])
        root = tree.getroot()
        
        # Extraer elementos y tipos del XSD
        ns = {'xs': 'http://www.w3.org/2001/XMLSchema'}
        elements = []
        
        for elem in root.iter():
            tag = etree.QName(elem.tag).localname if isinstance(elem.tag, str) else str(elem.tag)
            if tag in ['element', 'complexType', 'simpleType', 'attribute']:
                name = elem.get('name', '')
                elem_type = elem.get('type', '')
                min_occurs = elem.get('minOccurs', '')
                max_occurs = elem.get('maxOccurs', '')
                
                if name:
                    elements.append({
                        'tag': tag,
                        'name': name,
                        'type': elem_type,
                        'minOccurs': min_occurs,
                        'maxOccurs': max_occurs
                    })
        
        return jsonify({
            'success': True,
            'xsd_file': Path(app_state['xsd_path']).name,
            'elements': elements
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/detect-schema', methods=['POST'])
def detect_schema():
    """Detecta automáticamente la estructura de los XMLs sin necesidad de XSD."""
    data = request.json
    xml_dir = data.get('path', 'data')
    
    # Permitir ruta relativa desde data/
    if not os.path.isabs(xml_dir):
        xml_dir = str(DATA_DIR / xml_dir) if xml_dir != 'data' else str(DATA_DIR)
    
    if not os.path.exists(xml_dir):
        return jsonify({'success': False, 'error': f'Directorio no encontrado: {xml_dir}'}), 404
    
    try:
        from lxml import etree
        xml_files = find_xml_files(xml_dir)
        
        if not xml_files:
            return jsonify({'success': False, 'error': 'No se encontraron archivos XML'}), 400
        
        # Analizar todos los XMLs para detectar elementos comunes
        all_elements = {}
        
        for xml_file in xml_files:
            try:
                tree = etree.parse(xml_file)
                root = tree.getroot()
                
                # Extraer todos los elementos únicos
                for elem in root.iter():
                    tag = etree.QName(elem.tag).localname if isinstance(elem.tag, str) else str(elem.tag)
                    if tag not in all_elements:
                        all_elements[tag] = {
                            'count': 0,
                            'has_text': False,
                            'has_children': False,
                            'sample_text': ''
                        }
                    all_elements[tag]['count'] += 1
                    if elem.text and elem.text.strip():
                        all_elements[tag]['has_text'] = True
                        if not all_elements[tag]['sample_text']:
                            all_elements[tag]['sample_text'] = elem.text.strip()[:100]
                    if len(elem) > 0:
                        all_elements[tag]['has_children'] = True
            except Exception:
                continue
        
        # Filtrar elementos que parecen ser UEs (tienen texto y aparecen en múltiples docs)
        structural_units = [
            name for name, info in all_elements.items()
            if info['has_text'] and not info['has_children']
        ]
        
        # Crear un validador dummy que acepta todo
        app_state['validator'] = DummyValidator()
        app_state['xsd_path'] = 'AUTO-DETECTADO'
        app_state['xml_directory'] = xml_dir
        app_state['structural_units'] = structural_units
        
        return jsonify({
            'success': True,
            'message': 'Estructura detectada automáticamente',
            'xml_count': len(xml_files),
            'detected_elements': all_elements,
            'structural_units': structural_units
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/upload-files', methods=['POST'])
def upload_files():
    """Sube archivos XML y detecta su estructura."""
    if 'files' not in request.files:
        return jsonify({'success': False, 'error': 'No se enviaron archivos'}), 400
    
    files = request.files.getlist('files')
    if not files or all(f.filename == '' for f in files):
        return jsonify({'success': False, 'error': 'No se seleccionaron archivos'}), 400
    
    # Verificar si se debe guardar en carpeta data
    save_to_data = request.form.get('save_to_data', 'false').lower() == 'true'
    
    try:
        from lxml import etree
        import shutil
        
        # Limpiar directorio de uploads
        for f in UPLOAD_DIR.glob('*.xml'):
            f.unlink()
        
        uploaded_files = []
        saved_to_data_files = []
        all_elements = {}
        
        for file in files:
            if file.filename and file.filename.endswith('.xml'):
                filename = secure_filename(file.filename)
                filepath = UPLOAD_DIR / filename
                file.save(str(filepath))
                uploaded_files.append(str(filepath))
                
                # Guardar copia en carpeta data si se solicitó
                if save_to_data:
                    data_filepath = DATA_DIR / filename
                    # Si ya existe, agregar sufijo numérico
                    if data_filepath.exists():
                        base = data_filepath.stem
                        ext = data_filepath.suffix
                        counter = 1
                        while data_filepath.exists():
                            data_filepath = DATA_DIR / f"{base}_{counter}{ext}"
                            counter += 1
                    shutil.copy2(str(filepath), str(data_filepath))
                    saved_to_data_files.append(data_filepath.name)
                
                # Analizar estructura
                try:
                    tree = etree.parse(str(filepath))
                    root = tree.getroot()
                    
                    for elem in root.iter():
                        tag = etree.QName(elem.tag).localname if isinstance(elem.tag, str) else str(elem.tag)
                        if tag not in all_elements:
                            all_elements[tag] = {
                                'count': 0,
                                'has_text': False,
                                'has_children': False
                            }
                        all_elements[tag]['count'] += 1
                        if elem.text and elem.text.strip():
                            all_elements[tag]['has_text'] = True
                        if len(elem) > 0:
                            all_elements[tag]['has_children'] = True
                except Exception:
                    continue
        
        if not uploaded_files:
            return jsonify({'success': False, 'error': 'No se pudieron procesar los archivos'}), 400
        
        # Detectar UEs
        structural_units = [
            name for name, info in all_elements.items()
            if info['has_text'] and not info['has_children']
        ]
        
        # Configurar estado
        app_state['validator'] = DummyValidator()
        app_state['xsd_path'] = 'ARCHIVOS-SUBIDOS'
        app_state['xml_directory'] = str(UPLOAD_DIR)
        app_state['structural_units'] = structural_units
        
        return jsonify({
            'success': True,
            'uploaded_count': len(uploaded_files),
            'detected_elements': all_elements,
            'structural_units': structural_units,
            'saved_to_data': save_to_data,
            'saved_files': saved_to_data_files
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/load-from-url', methods=['POST'])
def load_from_url():
    """Descarga un XML desde una URL y detecta su estructura."""
    import urllib.request
    import urllib.error
    from lxml import etree
    
    data = request.json
    url = data.get('url', '').strip()
    
    if not url:
        return jsonify({'success': False, 'error': 'URL requerida'}), 400
    
    try:
        # Descargar archivo
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=30) as response:
            content = response.read()
            
        # Obtener nombre del archivo
        filename = url.split('/')[-1].split('?')[0]
        if not filename.endswith('.xml'):
            filename += '.xml'
        filename = secure_filename(filename)
        
        # Limpiar uploads
        for f in UPLOAD_DIR.glob('*.xml'):
            f.unlink()
        
        # Guardar archivo
        filepath = UPLOAD_DIR / filename
        with open(filepath, 'wb') as f:
            f.write(content)
        
        # Analizar estructura
        all_elements = {}
        try:
            tree = etree.parse(str(filepath))
            root = tree.getroot()
            
            for elem in root.iter():
                tag = etree.QName(elem.tag).localname if isinstance(elem.tag, str) else str(elem.tag)
                if tag not in all_elements:
                    all_elements[tag] = {
                        'count': 0,
                        'has_text': False,
                        'has_children': False
                    }
                all_elements[tag]['count'] += 1
                if elem.text and elem.text.strip():
                    all_elements[tag]['has_text'] = True
                if len(elem) > 0:
                    all_elements[tag]['has_children'] = True
        except etree.XMLSyntaxError as e:
            return jsonify({'success': False, 'error': f'El archivo no es XML válido: {str(e)}'}), 400
        
        # Detectar UEs
        structural_units = [
            name for name, info in all_elements.items()
            if info['has_text'] and not info['has_children']
        ]
        
        # Configurar estado
        app_state['validator'] = DummyValidator()
        app_state['xsd_path'] = 'DESDE-URL'
        app_state['xml_directory'] = str(UPLOAD_DIR)
        app_state['structural_units'] = structural_units
        
        return jsonify({
            'success': True,
            'filename': filename,
            'size': len(content),
            'detected_elements': all_elements,
            'structural_units': structural_units
        })
    except urllib.error.URLError as e:
        return jsonify({'success': False, 'error': f'Error al descargar: {str(e)}'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/suggestions', methods=['POST'])
def get_suggestions():
    """Obtiene sugerencias de palabras basadas en la consulta."""
    if not app_state['searcher']:
        return jsonify({'success': True, 'suggestions': []})
    
    data = request.json
    query = data.get('query', '').strip().lower()
    
    if not query or len(query) < 2:
        return jsonify({'success': True, 'suggestions': []})
    
    try:
        from whoosh.qparser import QueryParser
        from whoosh.query import Prefix
        
        ix = app_state['searcher'].index
        suggestions = set()
        
        with ix.searcher() as searcher:
            # Obtener términos que empiezan con la consulta
            for field in ['all_text'] + [f for f in app_state['searcher'].get_schema_fields() if f.startswith('unit_')]:
                try:
                    reader = searcher.reader()
                    for term in reader.lexicon(field):
                        term_str = term.decode('utf-8') if isinstance(term, bytes) else term
                        if term_str.lower().startswith(query) and len(term_str) > 2:
                            suggestions.add(term_str)
                        if len(suggestions) >= 15:
                            break
                except Exception:
                    continue
        
        # Ordenar por similitud
        sorted_suggestions = sorted(suggestions, key=lambda x: (not x.lower().startswith(query), len(x)))[:10]
        
        return jsonify({
            'success': True,
            'suggestions': sorted_suggestions
        })
    except Exception as e:
        return jsonify({'success': True, 'suggestions': []})


class DummyValidator:
    """Validador dummy que acepta cualquier XML cuando no hay XSD."""
    def validate(self, xml_path):
        try:
            from lxml import etree
            etree.parse(xml_path)
            return True, "XML válido (sin validación XSD)"
        except Exception as e:
            return False, str(e)


@app.route('/api/index', methods=['POST'])
def start_indexing():
    """Inicia el proceso de indexación."""
    if not app_state['validator']:
        return jsonify({'success': False, 'error': 'Primero selecciona un archivo XSD'}), 400
    
    if not app_state['xml_directory']:
        return jsonify({'success': False, 'error': 'Primero selecciona un directorio XML'}), 400
    
    try:
        xml_files = find_xml_files(app_state['xml_directory'])
        
        if not xml_files:
            return jsonify({'success': False, 'error': 'No se encontraron archivos XML'}), 400
        
        results = {
            'total': len(xml_files),
            'valid': 0,
            'invalid': 0,
            'indexed': 0,
            'details': []
        }
        
        # Extraer UE del primer documento válido
        structural_units = []
        for xml_file in xml_files:
            is_valid, _ = app_state['validator'].validate(xml_file)
            if is_valid:
                extractor = XMLExtractor(xml_file)
                units = extractor.extract_structural_units()
                structural_units = list(units.keys())
                break
        
        if not structural_units:
            return jsonify({'success': False, 'error': 'No se pudieron extraer Unidades Estructurales'}), 400
        
        app_state['structural_units'] = structural_units
        
        # Crear índice
        indexer = DynamicIndexer(str(INDEX_DIR))
        indexer.create_index(structural_units)
        
        # Indexar documentos
        for i, xml_file in enumerate(xml_files):
            filename = Path(xml_file).name
            is_valid, message = app_state['validator'].validate(xml_file)
            
            if not is_valid:
                results['invalid'] += 1
                results['details'].append({
                    'file': filename,
                    'status': 'invalid',
                    'message': message[:100]
                })
                continue
            
            results['valid'] += 1
            
            try:
                extractor = XMLExtractor(xml_file)
                units = extractor.extract_structural_units(structural_units)
                all_text = extractor.get_all_text()
                info = get_file_info(xml_file)
                
                indexer.index_document(
                    file_id=f"doc_{i}",
                    filepath=xml_file,
                    filename=filename,
                    structural_units={k: v[0] if isinstance(v, list) and v else str(v) for k, v in units.items()},
                    all_text=all_text,
                    last_modified=info["modified"],
                )
                
                results['indexed'] += 1
                results['details'].append({
                    'file': filename,
                    'status': 'indexed',
                    'message': 'Indexado correctamente'
                })
                
            except Exception as e:
                results['details'].append({
                    'file': filename,
                    'status': 'error',
                    'message': str(e)[:100]
                })
        
        # Abrir buscador
        app_state['searcher'] = DocumentSearcher(str(INDEX_DIR))
        app_state['indexed_count'] = results['indexed']
        
        return jsonify({
            'success': True,
            'results': results,
            'structural_units': structural_units
        })
        
    except Exception as e:
        logger.error(f"Error en indexación: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/search', methods=['POST'])
def search():
    """Realiza una búsqueda."""
    if not app_state['searcher']:
        return jsonify({'success': False, 'error': 'Primero indexa los documentos'}), 400
    
    data = request.json
    query = data.get('query', '').strip()
    search_type = data.get('type', 'simple')
    field = data.get('field', 'all_text')
    limit = data.get('limit', 50)
    
    if not query:
        return jsonify({'success': False, 'error': 'Consulta vacía'}), 400
    
    try:
        if search_type == 'simple':
            results = app_state['searcher'].simple_search(query, limit=limit)
        elif search_type == 'field':
            results = app_state['searcher'].simple_search(query, field=field, limit=limit)
        else:
            fields = app_state['searcher'].get_schema_fields()
            results = app_state['searcher'].multifield_search(query, fields, limit=limit)
        
        # Formatear resultados
        formatted = []
        for r in results:
            formatted.append({
                'file_id': r.get('file_id', ''),
                'filename': r.get('filename', ''),
                'filepath': r.get('filepath', ''),
                'score': round(r.get('score', 0), 3),
                'last_modified': r.get('last_modified', '')
            })
        
        return jsonify({
            'success': True,
            'query': query,
            'count': len(formatted),
            'results': formatted
        })
        
    except Exception as e:
        logger.error(f"Error en búsqueda: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/document/<file_id>', methods=['GET'])
def get_document(file_id):
    """Obtiene detalles de un documento."""
    if not app_state['searcher']:
        return jsonify({'success': False, 'error': 'Índice no disponible'}), 400
    
    try:
        detail = app_state['searcher'].get_document_detail(file_id)
        
        if detail:
            return jsonify({
                'success': True,
                'document': detail
            })
        else:
            return jsonify({'success': False, 'error': 'Documento no encontrado'}), 404
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/statistics', methods=['GET'])
def get_statistics():
    """Obtiene estadísticas del índice."""
    if not app_state['searcher']:
        return jsonify({
            'success': True,
            'stats': {
                'total_documents': 0,
                'schema_fields': 0,
                'fields': []
            }
        })
    
    try:
        stats = app_state['searcher'].get_statistics()
        return jsonify({
            'success': True,
            'stats': stats
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/fields', methods=['GET'])
def get_fields():
    """Obtiene los campos disponibles para búsqueda."""
    if not app_state['searcher']:
        return jsonify({'success': True, 'fields': []})
    
    try:
        fields = app_state['searcher'].get_schema_fields()
        return jsonify({
            'success': True,
            'fields': fields
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


def run_app(debug=True, port=5000):
    """Ejecuta la aplicación."""
    app.run(debug=debug, port=port, host='0.0.0.0')


if __name__ == '__main__':
    run_app()
