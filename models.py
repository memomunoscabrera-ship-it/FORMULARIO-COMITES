import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os
from config import Config

def get_db_connection():
    """Get database connection"""
    return mysql.connector.connect(
        host=Config.DB_HOST,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        database=Config.DB_NAME,
        autocommit=False
    )

class User:
    @staticmethod
    def authenticate(username, password):
        """Authenticate user with hashed password"""
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM usuarios WHERE usuario=%s", (username,))
            user = cursor.fetchone()
            if user and check_password_hash(user['contrasena'], password):
                return user
            return None
        finally:
            cursor.close()
            conn.close()
    
    @staticmethod
    def create_user(username, password, estado_asignado, role='user'):
        """Create new user with hashed password"""
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            password_hash = generate_password_hash(password)
            cursor.execute(
                "INSERT INTO usuarios (usuario, contrasena, estado_asignado, role) VALUES (%s, %s, %s, %s)",
                (username, password_hash, estado_asignado, role)
            )
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            print(f"Error creating user: {e}")
            return False
        finally:
            cursor.close()
            conn.close()
    
    @staticmethod
    def get_by_id(user_id):
        """Get user by ID"""
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM usuarios WHERE id=%s", (user_id,))
            return cursor.fetchone()
        finally:
            cursor.close()
            conn.close()

class ComiteRecord:
    @staticmethod
    def create_record(tipo_comite, data):
        """Create new committee record"""
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            if tipo_comite == 'CDE':
                query = """
                    INSERT INTO cde (tipo_comite, estado, cargo, nombre, apellido_p, apellido_m, 
                                   clave, celular, correo, calle, numero_ext, colonia, 
                                   municipio_direccion, codigo_postal, facebook, instagram, 
                                   twitter, tiktok, sector, usuario_id, foto, created_at)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """
                values = (
                    tipo_comite, data['estado'], data['cargo'], data['nombre'],
                    data['apellido_p'], data['apellido_m'], data['clave'],
                    data['celular'], data['correo'], data['calle'], data['numero_ext'],
                    data['colonia'], data['municipio_direccion'], data['codigo_postal'],
                    data['facebook'], data['instagram'], data['twitter'], data['tiktok'],
                    data['sector'], data['usuario_id'], data['foto'], datetime.now()
                )
            elif tipo_comite == 'CM':
                query = """
                    INSERT INTO cm (tipo_comite, estado, municipio, cargo, nombre, apellido_p, 
                                  apellido_m, clave, celular, correo, calle, numero_ext, 
                                  colonia, municipio_direccion, codigo_postal, facebook, 
                                  instagram, twitter, tiktok, sector, usuario_id, foto, created_at)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """
                values = (
                    tipo_comite, data['estado'], data['municipio'], data['cargo'],
                    data['nombre'], data['apellido_p'], data['apellido_m'], data['clave'],
                    data['celular'], data['correo'], data['calle'], data['numero_ext'],
                    data['colonia'], data['municipio_direccion'], data['codigo_postal'],
                    data['facebook'], data['instagram'], data['twitter'], data['tiktok'],
                    data['sector'], data['usuario_id'], data['foto'], datetime.now()
                )
            elif tipo_comite == 'CS':
                query = """
                    INSERT INTO cs (tipo_comite, estado, cargo, nombre, apellido_p, apellido_m, 
                                  clave, celular, correo, calle, numero_ext, colonia, 
                                  municipio_direccion, codigo_postal, facebook, instagram, 
                                  twitter, tiktok, seccion, usuario_id, foto, created_at)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """
                values = (
                    tipo_comite, data['estado'], data['cargo'], data['nombre'],
                    data['apellido_p'], data['apellido_m'], data['clave'], data['celular'],
                    data['correo'], data['calle'], data['numero_ext'], data['colonia'],
                    data['municipio_direccion'], data['codigo_postal'], data['facebook'],
                    data['instagram'], data['twitter'], data['tiktok'], data['seccion'],
                    data['usuario_id'], data['foto'], datetime.now()
                )
            
            cursor.execute(query, values)
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            print(f"Error creating record: {e}")
            return False
        finally:
            cursor.close()
            conn.close()
    
    @staticmethod
    def get_user_records(user_id):
        """Get all records for a user"""
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            records = []
            for tipo in ['CDE', 'CM', 'CS']:
                tabla = tipo.lower()
                cursor.execute(f"SELECT *, '{tipo}' as tipo_comite FROM {tabla} WHERE usuario_id=%s ORDER BY created_at DESC", (user_id,))
                records.extend(cursor.fetchall())
            return records
        finally:
            cursor.close()
            conn.close()
    
    @staticmethod
    def search_records(filters):
        """Search records with filters"""
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            records = []
            for tipo in ['CDE', 'CM', 'CS']:
                tabla = tipo.lower()
                query = f"SELECT *, '{tipo}' as tipo_comite FROM {tabla} WHERE 1=1"
                params = []
                
                if filters.get('estado'):
                    query += " AND estado LIKE %s"
                    params.append(f"%{filters['estado']}%")
                
                if filters.get('nombre'):
                    query += " AND (nombre LIKE %s OR apellido_p LIKE %s OR apellido_m LIKE %s)"
                    params.extend([f"%{filters['nombre']}%"] * 3)
                
                if filters.get('cargo'):
                    query += " AND cargo LIKE %s"
                    params.append(f"%{filters['cargo']}%")
                
                if filters.get('municipio') and tipo in ['CM']:
                    query += " AND municipio LIKE %s"
                    params.append(f"%{filters['municipio']}%")
                
                query += " ORDER BY created_at DESC"
                cursor.execute(query, params)
                records.extend(cursor.fetchall())
            
            return records
        finally:
            cursor.close()
            conn.close()
