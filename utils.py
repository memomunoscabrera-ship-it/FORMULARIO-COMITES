import os
import re
import unicodedata
import uuid
import csv
import io
from flask import Response
from werkzeug.utils import secure_filename
from config import Config

def normalize_filename(text):
    """Normalize filename to safe format"""
    text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('ascii')
    text = re.sub(r'\s+', '_', text)
    text = re.sub(r'[^a-zA-Z0-9_]', '', text)
    return text.upper()

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS

def save_uploaded_file(file, estado, nombre, cargo):
    """Save uploaded file with secure filename"""
    if file and file.filename != '':
        if not allowed_file(file.filename):
            return None, "Solo se permiten imágenes (png, jpg, jpeg, gif)"
        
        # Get file extension
        ext = file.filename.rsplit('.', 1)[1].lower()
        
        # Create secure filename
        nombre_seguro = normalize_filename(f"{estado}_{nombre}_{cargo}")
        filename = f"{uuid.uuid4().hex[:8]}_{nombre_seguro}.{ext}"
        
        # Ensure upload directory exists
        os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
        filepath = os.path.join(Config.UPLOAD_FOLDER, filename)
        
        try:
            file.save(filepath)
            return filename, None
        except Exception as e:
            return None, f"Error al guardar la foto: {str(e)}"
    
    return None, None

def export_to_csv(records):
    """Export records to CSV format"""
    output = io.StringIO()
    fieldnames = ['tipo_comite', 'estado', 'municipio', 'seccion', 'cargo', 'nombre', 
                  'apellido_p', 'apellido_m', 'clave', 'celular', 'correo', 'sector',
                  'facebook', 'instagram', 'twitter', 'tiktok', 'created_at']
    
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    
    for record in records:
        # Create a clean record for CSV
        csv_record = {field: record.get(field, '') for field in fieldnames}
        writer.writerow(csv_record)
    
    output.seek(0)
    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={"Content-disposition": "attachment; filename=registros_comites.csv"}
    )

def validate_committee_data(data, tipo_comite):
    """Validate committee data based on type"""
    errors = []
    
    # Required fields validation
    required_fields = ['nombre', 'apellido_p', 'apellido_m', 'celular', 'correo', 'cargo']
    for field in required_fields:
        if not data.get(field):
            errors.append(f"El campo {field} es requerido")
    
    # Type-specific validation
    if tipo_comite == 'CM' and not data.get('municipio'):
        errors.append("El municipio es requerido para comités municipales")
    
    if tipo_comite == 'CS' and not data.get('seccion'):
        errors.append("La sección es requerida para comités seccionales")
    
    # Phone validation
    if data.get('celular') and not re.match(r'^[0-9]{10}$', data['celular']):
        errors.append("El teléfono debe tener exactamente 10 dígitos")
    
    # Email validation (basic)
    if data.get('correo') and not re.match(r'^[^@]+@[^@]+\.[^@]+$', data['correo']):
        errors.append("El formato del correo electrónico no es válido")
    
    return errors

def get_cargos_por_comite():
    """Get available positions by committee type"""
    return {
        "CDE": [
            "PRESIDENTA(E)", "SECRETARÍA(O) GENERAL", "SECRETARÍA(O) DE ORGANIZACIÓN",
            "SECRETARÍA(O) DE OPERACIÓN POLÍTICA", "SECRETARÍA(O) DE ACCIÓN ELECTORAL",
            "SECRETARÍA(O) DE FINANZAS Y ADMINISTRACIÓN", "SECRETARÍA(O) JURÍDICA Y DE TRANSPARENCIA",
            "COORDINADORA(OR) DE REGISTRO PARTIDARIO", "DELEGADA(O) GENERAL DEL CEN", "OTROS"
        ],
        "CM": [
            "PRESIDENTA(E)", "SECRETARÍA(O) GENERAL", "SECRETARÍA(O) DE ORGANIZACIÓN",
            "SECRETARÍA(O) DE OPERACIÓN POLÍTICA", "SECRETARÍA(O) DE ACCIÓN ELECTORAL",
            "SECRETARÍA(O) DE FINANZAS Y ADMINISTRACIÓN", "SECRETARÍA(O) JURÍDICA Y DE TRANSPARENCIA", "OTROS"
        ],
        "CS": [
            "PRESIDENTA(E)", "SECRETARÍA(O) DE ORGANIZACIÓN",
            "SECRETARÍA(O) DE ACCIÓN ELECTORAL", "SECRETARÍA(O) DE FINANZAS Y ADMINISTRACIÓN", "OTROS"
        ]
    }

def calculate_statistics(estado=None):
    """Calculate committee statistics"""
    from models import get_db_connection
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        stats = {}
        
        # Base where clause
        where_clause = ""
        params = []
        if estado:
            where_clause = "WHERE estado = %s"
            params = [estado]
        
        # Count registrations by type
        for tipo in ['CDE', 'CM', 'CS']:
            tabla = tipo.lower()
            query = f"SELECT COUNT(*) as total FROM {tabla} {where_clause}"
            cursor.execute(query, params)
            result = cursor.fetchone()
            stats[f'total_{tabla}'] = result['total']
        
        # Calculate maximums (this would depend on your business rules)
        # For now, using arbitrary maximums
        stats['max_cde'] = 32  # One per state
        stats['max_cm'] = 2000  # Approximate number of municipalities
        stats['max_cs'] = 50000  # Approximate number of sections
        
        return stats
        
    finally:
        cursor.close()
        conn.close()
